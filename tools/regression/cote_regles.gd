extends SceneTree
## Pacific Fury : l'arène est réservée à la catégorie 4x4 du catalogue et aux transmissions intégrales de toutes les
## catégories, et se joue à heure et météo fixes (pendant web : cote_regles_web.js).
## Menu réel, en Low : un pilote en traction arrive sur l'étape Véhicule ; elle explique le refus et propose un
## véhicule admis, rien n'est remplacé d'office, le menu n'est jamais bloqué. Puis lancement direct refusé, démonstration, bots et
## salon multijoueur (hôte local sur cette machine, un invité simulé).
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/cote_regles.gd [-- capture_du_refus.png]
## Sortie : une ligne OK ou ECHEC par vérification, puis REGLES réussies/total ; code de retour 1 au moindre échec.
## La sauvegarde du joueur (user://sauvegarde.json) est relue au début et remise telle quelle à la fin.

var _ok := 0
var _n := 0


func _initialize() -> void:
	run.call_deferred()


func _check(what: String, cond: bool, detail := "") -> void:
	_n += 1
	if cond:
		_ok += 1
	print(("OK    " if cond else "ECHEC ") + what + ("" if detail == "" else " : " + detail))


## Textes des libellés et des boutons visibles sous un nœud.
func _texts(n: Node, out: Array) -> Array:
	if n is Control and not (n as Control).is_visible_in_tree():
		return out
	if n is Label or n is Button:
		out.append(n)
	for c in n.get_children():
		_texts(c, out)
	return out


func _label(menu: Node, part: String) -> bool:
	for c in _texts(menu, []):
		if c is Label and (c as Label).text.contains(part):
			return true
	return false


## Cartes de véhicule estompées (refusées dans l'arène) : contrôles visibles à l'opacité 0,45, hors onglets.
func _dim_cards(n: Node) -> int:
	if n is Control and not (n as Control).is_visible_in_tree():
		return 0
	var k := 1 if n is Control and not n is Button and absf((n as Control).modulate.a - 0.45) < 0.01 else 0
	for c in n.get_children():
		k += _dim_cards(c)
	return k


## Carte du véhicule nommé name (un contrôle cliquable qui n'est pas un bouton).
func _card(n: Node, name: String) -> Control:
	if n is Control and not n is Button and n.has_signal("pressed") and (n as Control).is_visible_in_tree():
		for c in _texts(n, []):
			if c is Label and (c as Label).text == name:
				return n
	for c in n.get_children():
		var r := _card(c, name)
		if r:
			return r
	return null


func _button(menu: Node, start: String) -> Button:
	for c in _texts(menu, []):
		if c is Button and (c as Button).text.begins_with(start):
			return c
	return null


## Attend que le menu soit construit et le préchauffage fini.
func _menu_ready() -> Node:
	var m: Node = current_scene
	var waited := 0
	while (m == null or m.menu == null or m._warming) and waited < 7200:
		await process_frame
		m = current_scene
		waited += 1
	for i in 4:
		await process_frame
	return m


func run() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(1280, 720)
	var save := load("res://scripts/core/save_game.gd")
	var shop := load("res://scripts/data/shop.gd")
	var types: Dictionary = load("res://scripts/data/vehicle_types.gd").TYPES
	var main_s := load("res://scripts/main.gd")
	var menu_s := load("res://scripts/ui/main_menu.gd")
	var path: String = save.PATH
	var had := FileAccess.file_exists(path)
	var before := FileAccess.get_file_as_string(path) if had else ""
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(0)
	save.data["profile"]["name"] = "Essai"
	for kv in [["arena", 10], ["vehicle", "cp"], ["mode", "classic"], ["night", true], ["weather", "rain"], ["mpbots", 5]]:
		save.data["prefs"][kv[0]] = kv[1]
	var ids: Array = shop.allowed_ids(10)
	# La règle, recalculée ici : catégorie 4x4 du catalogue, ou transmission intégrale (awd) quelle que soit la catégorie.
	var want: Array = []
	var x4_ok := true
	for c: Array in shop.CATS:
		for id: String in c[2]:
			if c[0] == "x4" or types[id]["drive"] == "awd":
				want.append(id)
			if c[0] == "x4":
				x4_ok = x4_ok and shop.allowed(10, id)
	_check("catalogue : les 4x4 et toutes les transmissions intégrales, rien d'autre", ids == want and x4_ok and ids.size() == 20, "%d admis" % ids.size())
	_check("admis : 4x4 (rm), SUV intégraux (dt, x3), Voitures intégrales (gt, ht), Classic intégrale (ec)", shop.allowed(10, "rm") and shop.allowed(10, "dt")
		and shop.allowed(10, "x3") and shop.allowed(10, "gt") and shop.allowed(10, "ht") and shop.allowed(10, "ec"))
	_check("refusés : traction (cp, tg, g1), propulsion (sp, tw), 6x4 (dp), utilitaires (u4, u5)", not shop.allowed(10, "cp") and not shop.allowed(10, "tg")
		and not shop.allowed(10, "g1") and not shop.allowed(10, "sp") and not shop.allowed(10, "tw") and not shop.allowed(10, "dp") and not shop.allowed(10, "u4")
		and not shop.allowed(10, "u5"))
	_check("plus de catégorie Buggy", not shop.get_script_constant_map().has("CAT_BUGGY") and not shop.CAT_PLURAL.has("buggy")
		and shop.arena_cats_text(10) == "4x4 et transmissions intégrales")
	_check("proposition : même catégorie d'abord (cp → ht), sinon un 4x4 (u4 → ji, tw → ji)", shop.eligible(10, "cp") == "ht" and shop.eligible(10, "u4") == "ji"
		and shop.eligible(10, "tw") == "ji" and shop.eligible(10, "rm") == "rm")
	_check("autres arènes : tout le catalogue admis", shop.allowed(0, "cp") and shop.allowed(8, "tw") and not shop.arena_restricted(8))

	# 1. Étape Véhicule avec une Voiture en traction : refus expliqué, proposition, rien de remplacé.
	menu_s.start_screen = "veh"
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	var m: Node = await _menu_ready()
	var menu: Node = m.menu
	_check("étape Véhicule affichée", menu.screen == "veh")
	_check("véhicule du joueur inchangé (cp)", save.pref("vehicle") == "cp")
	_check("message de refus affiché", _label(menu, "Pacific Fury : 4x4 et transmissions intégrales seulement") and _label(menu, "%s (traction) n'y est pas admis" % types["cp"]["name"]))
	var pick_b := _button(menu, "Prendre ")
	var pick := ""
	for id: String in ids:
		if pick_b and pick_b.text == "Prendre " + str(types[id]["name"]):
			pick = id
	_check("proposition d'un véhicule admis de la même catégorie", pick == "ht", pick_b.text if pick_b else "bouton absent")
	var nx := _button(menu, "Suivant")
	_check("« Suivant » inactif tant que le véhicule est refusé", nx != null and nx.disabled)
	_check("« Changer d'arène » proposé", _button(menu, "Changer d'arène") != null)
	var closed: Array = []
	for c in _texts(menu, []):
		if c is Button and (c as Button).toggle_mode and (c as Button).modulate.a < 0.9:
			closed.append((c as Button).text)
	var refused: Array = []                # catégories du catalogue sans aucun véhicule admis
	for c: Array in shop.CATS:
		if not shop.cat_allowed(10, c[0]):
			refused.append(c[1])
	_check("onglets fermés : seulement les catégories sans véhicule admis (Old School, Utilitaires, Camions)", closed == refused and refused == ["Old School", "Utilitaires", "Camions"], str(closed))
	_check("onglet Voitures ouvert : liste affichée, cinq véhicules refusés estompés", _card(menu, types["cp"]["name"]) != null and _dim_cards(menu) == 5, "%d estompés" % _dim_cards(menu))
	if args.size() > 0:
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[0])
	# Garage (« pick ») : même liste, mais la réserve de l'arène n'y vaut pas.
	menu.go("pick")
	for i in 4:
		await process_frame
	var dim := 0
	for c in _texts(menu, []):
		if c is Button and (c as Button).toggle_mode and (c as Button).modulate.a < 0.9:
			dim += 1
	_check("garage : aucun onglet fermé, aucune carte estompée, aucun message de réserve", menu.screen == "pick" and dim == 0 and _dim_cards(menu) == 0 and _button(menu, "Changer d'arène") == null)
	menu.go("veh")
	for i in 4:
		await process_frame
	_check("retour à l'étape Véhicule : la réserve s'applique de nouveau", _button(menu, "Changer d'arène") != null)
	menu.go("ready")
	_check("étape Départ refusée : retour à l'étape Véhicule", menu.screen == "veh")
	menu.start.emit()
	for i in 6:
		await process_frame
	_check("lancement refusé : pas de match, menu ouvert", current_scene == m and m.state == 0 and not main_s.skip_menu and menu.screen == "veh" and save.pref("vehicle") == "cp")

	# 2. Lancement direct (rejouer, ligne de commande) avec un véhicule refusé : retour au menu, sans remplacement.
	main_s.skip_menu = true
	reload_current_scene()
	await scene_changed
	m = await _menu_ready()
	menu = m.menu
	_check("lancement direct refusé : étape Véhicule, véhicule gardé", m.state == 0 and menu.screen == "veh" and not main_s.skip_menu and save.pref("vehicle") == "cp"
		and _label(menu, "Pacific Fury : 4x4 et transmissions intégrales seulement"))

	# 3. Le joueur prend le véhicule proposé : la suite du parcours s'ouvre.
	_button(menu, "Prendre ").pressed.emit()
	for i in 3:
		await process_frame
	_check("véhicule proposé pris à la demande", save.pref("vehicle") == pick)
	nx = _button(menu, "Suivant")
	_check("« Suivant » actif", nx != null and not nx.disabled)
	menu.go("ready")
	_check("étape Départ ouverte", menu.screen == "ready")
	# Heure et météo fixes : le joueur a réglé « Nuit » et « Pluie », l'arène reste en fin d'après-midi, au soleil.
	for i in 3:
		await process_frame
	var wx: Script = load("res://scripts/arena/weather.gd")
	# En Low la météo ne joue nulle part : on relance le choix du temps comme en High.
	m.weather.hq = true
	m.weather.start()
	_check("heure et météo fixes : ni nuit ni pluie malgré les réglages", wx.SOLE.has(10) and not wx.SOLE.has(0) and not wx.night
		and m.weather.kind == "clear" and m.weather.r == 0.0, "nuit %s temps %s" % [wx.night, m.weather.kind])
	m.weather.hq = false
	m.weather.start()
	_check("étape Départ : mention fixe, pas de choix Jour / Nuit ni Météo", _label(menu, "Fin d'après-midi, grand soleil")
		and _button(menu, "☾ Nuit") == null and _button(menu, "Pluie") == null)
	menu._stab = "game"
	menu.go("set")
	for i in 3:
		await process_frame
	_check("paramètres, onglet Jeu : même mention, aucun réglage d'heure ni de météo", _label(menu, "Fin d'après-midi, grand soleil")
		and _button(menu, "☾ Nuit") == null and _button(menu, "Pluie") == null)
	menu._stab = "gfx"
	_check("réglages du joueur gardés pour les autres arènes", bool(save.pref("night")) and save.pref("weather") == "rain")
	menu.go("veh")
	# Onglet ouvert d'une autre catégorie : il prend son premier véhicule admis (Classics : La Tornade, pas La Gouaille).
	_button(menu, "Classics").pressed.emit()
	for i in 3:
		await process_frame
	nx = _button(menu, "Suivant")
	_check("onglet Classics : premier véhicule admis pris (ec), « Suivant » actif", save.pref("vehicle") == "ec" and nx != null and not nx.disabled and _button(menu, "Changer d'arène") == null)
	# Le joueur touche un véhicule refusé de la liste : il est choisi, jamais remplacé, et le message revient.
	var tw_card := _card(menu, types["g1"]["name"])
	var had_card := tw_card != null          # la carte est libérée par le rendu qui suit l'appui
	if had_card:
		tw_card.emit_signal("pressed")
	for i in 3:
		await process_frame
	nx = _button(menu, "Suivant")
	var back_b := _button(menu, "Prendre ")
	_check("véhicule refusé touché dans la liste : gardé, expliqué, « Suivant » inactif", had_card and save.pref("vehicle") == "g1" and nx != null and nx.disabled
		and _label(menu, "%s (traction) n'y est pas admis" % types["g1"]["name"]) and back_b != null and back_b.text == "Prendre " + str(types["ec"]["name"]),
		"carte %s, véhicule %s, bouton %s" % [had_card, save.pref("vehicle"), back_b.text if back_b else "absent"])
	if back_b:
		back_b.pressed.emit()
	for i in 3:
		await process_frame
	_check("proposition prise : retour à un véhicule admis", save.pref("vehicle") == "ec")
	_button(menu, "Utilitaires").pressed.emit()
	for i in 3:
		await process_frame
	_check("onglet fermé avec un véhicule admis : véhicule gardé, retour proposé", save.pref("vehicle") == "ec" and _label(menu, "Cette catégorie n'y roule pas") and _button(menu, "Revenir à ") != null)
	_button(menu, "Changer d'arène").pressed.emit()
	for i in 3:
		await process_frame
	_check("« Changer d'arène » ramène au choix de l'arène", menu.screen == "play")
	_check("carte de l'arène : mention de la réserve", _label(menu, "4x4 et transmissions intégrales seulement") or _label(menu, "4X4 ET TRANSMISSIONS INTÉGRALES SEULEMENT"))
	# Hors des écrans du véhicule, le fond du menu est un match d'IA : lui aussi ne prend que des véhicules admis.
	for i in 30:
		await process_frame
	var demo_ok: bool = m.cars.size() > 1
	for c in m.cars:
		demo_ok = demo_ok and ids.has(c.type_id)
	_check("démonstration : seulement des véhicules admis", demo_ok, "%d véhicules" % m.cars.size())

	# 4. Salon multijoueur : un invité en traction bloque le départ ; les bots sont tirés parmi les véhicules admis.
	var net: Node = root.get_node("Net")
	net.host()
	if not net.online():
		print("NON EXECUTE salon multijoueur : hôte local impossible ici (%s)" % net.status)
	else:
		net.players[2] = net._clean_info({"n": "Invité", "ty": "cp"})
		net.send_info()
		_check("salon : invité en traction signalé", net.not_allowed() == ["Invité"], str(net.not_allowed()))
		menu.go("mp")
		for i in 3:
			await process_frame
		var go_b := _button(menu, "Lancer la partie")
		_check("salon : message et départ bloqué", go_b != null and go_b.disabled and _label(menu, "À changer de véhicule avant le départ : Invité"))
		net.start_game()
		_check("salon : lancement refusé par l'hôte", net.game == null)
		net.players[2] = net._clean_info({"n": "Invité", "ty": "dt"})
		_check("salon : plus personne de refusé avec un SUV à transmission intégrale", net.not_allowed().is_empty())
		var g: Dictionary = net._make_game()
		var bots_ok: bool = (g["bt"] as Array).size() == 5
		for b: Dictionary in g["bt"]:
			bots_ok = bots_ok and ids.has(b["t"])
		_check("salon : 5 bots, tous admis", bots_ok, str((g["bt"] as Array).map(func(b: Dictionary) -> String: return b["t"])))
		net.leave()
	print("REGLES %d/%d" % [_ok, _n])
	if had:
		var f := FileAccess.open(path, FileAccess.WRITE)
		f.store_string(before)
		f.close()
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	quit(0 if _ok == _n else 1)
