extends SceneTree
## Application iPhone (préréglage d'export « iOS ») jouée sur ordinateur : échelle de l'écran, encoche et barre d'accueil simulées (Phone.sim).
## godot --headless --path . --script tools/regression/iphone.gd [-- <menus|match|tout> <dossier|-> <largeur> <hauteur> <pixels par point> <gauche> <haut> <droite> <bas> <qualité>]
## Sans argument : tout, iPhone 16 (2556 x 1179, 3 pixels par point, encoche 59, barre d'accueil 21), Standard. Captures : avec affichage
## (xvfb-run, --rendering-driver opengl3) au lieu de --headless.
## Contrôles : rien de touchable hors de la zone sûre sur les huit écrans des menus, la fiche, le HUD, la pause et les résultats ; champ de
## saisie visible au-dessus du clavier ; pédales et volant au doigt ; pause quand l'application passe en arrière-plan ;
## résolution 3D (avec affichage). Captures dans <dossier> (« - » : aucune).

const SCREENS := ["home", "play", "veh", "ready", "garage", "pilot", "set", "mp"]

var m: Node             # scène Main ; scripts du jeu non nommés ici : ils ne se chargent qu'une fois les autoloads prêts
var pad: Node           # autoload Controls
var phone: GDScript
var out := ""
var safe := Rect2()
var bad := 0


func _initialize() -> void:
	run.call_deferred()


func check(what: String, ok: bool, v: Variant = "") -> void:
	print("IPHONE ", "OK " if ok else "ECHEC ", what, " ", v)
	if not ok:
		bad += 1


func frames(n: int) -> void:
	for i in n:
		await process_frame


func shot(n: String) -> void:
	if out == "":
		return
	var sc := root.scaling_3d_scale
	var aa := root.msaa_3d
	root.scaling_3d_scale = minf(sc, 0.3)             # rendu logiciel lent : seules les captures sont dessinées, 3D allégée
	root.msaa_3d = Viewport.MSAA_DISABLED
	RenderingServer.render_loop_enabled = true
	await frames(2)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/iphone_%s.png" % [out, n])
	RenderingServer.render_loop_enabled = false
	root.scaling_3d_scale = sc
	root.msaa_3d = aa


## Boutons, cartes, champs et curseurs visibles hors de la zone sûre. Dans un cadre qui défile, ce qui dépasse est coupé par le cadre.
func inside(what: String, from: Node) -> void:
	var out_of := PackedStringArray()
	var n := 0
	for c: Control in from.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree() or c.mouse_filter != Control.MOUSE_FILTER_STOP or c is ColorRect or c == from:
			continue
		if not (c is BaseButton or c is LineEdit or c is Range or c.has_signal("pressed")):
			continue
		var r := c.get_global_rect()
		var p := c.get_parent()
		while p is Control:
			if p is ScrollContainer or (p as Control).clip_contents:
				r = r.intersection((p as Control).get_global_rect())
			p = p.get_parent()
		if r.size.x < 1.0 or r.size.y < 1.0:
			continue
		n += 1
		if not safe.grow(1.0).encloses(r):
			out_of.append("%s %s" % [c.get("text") if c.get("text") else c.name, r])
	check(what, out_of.is_empty() and n > 0, "%d touchables%s" % [n, "" if out_of.is_empty() else " · hors zone : " + ", ".join(out_of)])


func touch(i: int, p: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = i
	e.pressed = down
	e.position = root.get_final_transform() * p
	Input.parse_input_event(e)


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var part := a[0] if a.size() > 0 else "tout"
	out = a[1] if a.size() > 1 and a[1] != "-" else ""
	var size := Vector2i(int(a[2]), int(a[3])) if a.size() > 3 else Vector2i(2556, 1179)
	var k := float(a[4]) if a.size() > 4 else 3.0
	var mg := PackedFloat32Array([59, 0, 59, 21])
	if a.size() > 8:
		mg = PackedFloat32Array([float(a[5]), float(a[6]), float(a[7]), float(a[8])])
	var q := int(a[9]) if a.size() > 9 else 1
	phone = load("res://scripts/core/phone.gd")
	phone.sim = PackedFloat32Array([k]) + mg
	safe = Rect2(mg[0], mg[1], size.x / k - mg[0] - mg[2], size.y / k - mg[1] - mg[3])
	DisplayServer.window_set_size(size)
	root.size = size
	pad = root.get_node("Controls")
	pad.kb = false
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	var quality := load("res://scripts/core/quality.gd")
	save.data["quality"] = quality.preset(q)
	var main := load("res://scripts/main.gd")
	main.no_save = true
	RenderingServer.render_loop_enabled = false
	if part != "match":
		await menus(size, k)
	if part != "menus":
		await game(size, k)
	print("IPHONE ", "TOUT OK" if bad == 0 else "%d ECHEC(S)" % bad)
	quit(1 if bad else 0)


func menus(size: Vector2i, k: float) -> void:
	load("res://scripts/main.gd").skip_menu = false
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	m = current_scene
	var t0 := Time.get_ticks_msec()
	while m.menu == null or not m.menu.is_inside_tree():
		await process_frame
		if Time.get_ticks_msec() - t0 > 300000:
			check("menu ouvert", false)
			return
	await frames(40)
	check("interface à l'échelle du téléphone", root.get_visible_rect().size.distance_to(Vector2(size) / k) < 1.0, root.get_visible_rect().size)
	# --- menus
	for s: String in SCREENS:
		m.menu.go(s)
		await frames(6)
		inside("écran " + s, m.menu)
		await shot(s)
	m.menu.go("veh")
	await frames(4)
	m.menu._open_sheet("x4")
	await frames(4)
	inside("fiche d'un véhicule", m.menu._sheet)
	await shot("fiche")
	m.menu._close_sheet()
	# --- clavier : le champ reste visible, puis la page redescend
	for f: Array in [["pilot", "_pilot_edit"], ["mp", "_ip_edit"]]:
		m.menu.go(f[0])
		await frames(6)
		var e: LineEdit = m.menu.get(f[1])
		for sc: ScrollContainer in m.menu._scrolls:      # petit écran : on fait défiler jusqu'au champ avant de le toucher
			if sc.is_ancestor_of(e):
				sc.ensure_control_visible(e)
		await frames(2)
		e.grab_focus()
		phone.sim_kb = 210.0
		await frames(4)
		var r := e.get_global_rect()
		check("champ au-dessus du clavier (%s)" % f[0], r.end.y <= size.y / k - 210.0 and r.position.y >= 0.0, r)
		await shot("clavier_" + f[0])
		phone.sim_kb = 0.0
		await frames(3)
		check("page revenue (%s)" % f[0], m.menu.position == Vector2.ZERO)
		e.release_focus()


func game(size: Vector2i, k: float) -> void:
	var main := load("res://scripts/main.gd")
	main.skip_menu = true
	main.game_mode = "nawak"
	main.arena_kind = 1
	main.player_car = "x4"
	main.opponents = 5
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	m = current_scene
	var t0 := Time.get_ticks_msec()
	while m.state != 2 and Time.get_ticks_msec() - t0 < 600000:
		await physics_frame
	await frames(5)
	var hud: Control = m.hud
	inside("HUD", hud)
	var pd: Dictionary = hud.touch._pedals
	for id: String in pd:
		check("pédale " + id, safe.encloses((pd[id] as Control).get_global_rect()), (pd[id] as Control).get_global_rect())
	check("compteur", safe.encloses(hud._spd.get_global_rect()), hud._spd.get_global_rect())
	check("schéma des dégâts", safe.encloses(hud._dmg.get_global_rect()), hud._dmg.get_global_rect())
	touch(0, (pd["gas"] as Control).get_global_rect().get_center(), true)
	touch(1, Vector2(30, 250), true)                 # pouce gauche posé sous l'encoche
	await frames(2)
	var d := InputEventScreenDrag.new()
	d.index = 1
	d.position = root.get_final_transform() * Vector2(100, 250)
	Input.parse_input_event(d)
	await frames(2)
	check("gaz au doigt", pad.touch_throttle)
	check("volant au doigt, sous l'encoche", pad.touch_steer > 0.95, pad.touch_steer)
	await shot("match")
	touch(0, Vector2.ZERO, false)
	touch(1, Vector2.ZERO, false)
	await frames(2)
	check("commandes relâchées", not pad.touch_throttle and pad.touch_steer == 0.0)
	if DisplayServer.get_name() != "headless":        # sans affichage, Quality ne lit pas l'échelle de l'écran
		check("résolution 3D", is_equal_approx(root.scaling_3d_scale, minf(1.0, 2.0 / k)), "%.3f, soit %d × %d" % [root.scaling_3d_scale, size.x * root.scaling_3d_scale, size.y * root.scaling_3d_scale])
	# --- arrière-plan : iOS envoie NOTIFICATION_APPLICATION_FOCUS_OUT
	root.propagate_notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await frames(3)
	check("pause en arrière-plan", paused and m.pause_panel.visible)
	inside("pause", m.pause_panel)
	await shot("pause")
	m._toggle_pause()
	m._show_results("out")
	await frames(4)
	inside("résultats", m.res_panel)
	await shot("resultats")
	# Victoire : le panneau le plus haut (points gagnés, victoires avec ce véhicule). no_save levé : simple lecture de la sauvegarde.
	main.no_save = false
	m.gain = 350
	m._show_results("win")
	main.no_save = true
	await frames(4)
	inside("victoire", m.res_panel)
	var pr: Rect2 = (m.res_panel.get_child(0).get_child(0) as Control).get_global_rect()
	check("panneau de victoire entier", safe.grow(1.0).encloses(pr), pr)
	await shot("victoire")
