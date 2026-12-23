extends SceneTree
## Pacific Fury : l'arène est réservée aux catégories 4x4 et Buggy du catalogue, et se joue à heure et météo fixes
## (pendant web : cote_regles_web.js).
## Menu réel, en Low : un pilote en Voiture arrive sur l'étape Véhicule ; elle explique le refus et propose un 4x4,
## rien n'est remplacé d'office, le menu n'est jamais bloqué. Puis lancement direct refusé, démonstration, bots et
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
	for kv in [["arena", 9], ["vehicle", "ht"], ["mode", "classic"], ["night", true], ["weather", "rain"], ["mpbots", 5]]:
		save.data["prefs"][kv[0]] = kv[1]
	var ids: Array = shop.allowed_ids(9)
	_check("catalogue : seuls les 4x4 sont admis aujourd'hui (aucun buggy intégré)", ids == shop.CATS[3][2] and shop.CATS[3][0] == "x4"
		and not shop.allowed(9, "ht") and not shop.allowed(9, "dt") and not shop.allowed(9, "tw") and not shop.allowed(9, "g1") and not shop.allowed(9, "u4") and shop.allowed(9, "rm"))
	_check("autres arènes : tout le catalogue admis", shop.allowed(0, "ht") and shop.allowed(8, "tw") and not shop.arena_restricted(8))

	# 1. Étape Véhicule avec une Voiture : refus expliqué, proposition, rien de remplacé.
	menu_s.start_screen = "veh"
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	var m: Node = await _menu_ready()
	var menu: Node = m.menu
	_check("étape Véhicule affichée", menu.screen == "veh")
	_check("véhicule du joueur inchangé (ht)", save.pref("vehicle") == "ht")
	_check("message de refus affiché", _label(menu, "Pacific Fury : 4x4 et buggys seulement") and _label(menu, "%s n'y est pas admis" % types["ht"]["name"]))
	var pick_b := _button(menu, "Prendre ")
	var pick := ""
	for id: String in ids:
		if pick_b and pick_b.text == "Prendre " + str(types[id]["name"]):
			pick = id
	_check("proposition d'un véhicule admis", pick != "", pick_b.text if pick_b else "bouton absent")
	var nx := _button(menu, "Suivant")
	_check("« Suivant » inactif tant que le véhicule est refusé", nx != null and nx.disabled)
	_check("« Changer d'arène » proposé", _button(menu, "Changer d'arène") != null)
	var closed: Array = []
	for c in _texts(menu, []):
		if c is Button and (c as Button).toggle_mode and (c as Button).modulate.a < 0.9:
			closed.append((c as Button).text)
	var refused: Array = []                # toutes les catégories du catalogue, sauf les 4x4 (et les buggys à venir)
	for c: Array in shop.CATS:
		if not shop.cat_allowed(9, c[0]):
			refused.append(c[1])
	_check("onglets fermés : toutes les catégories sauf 4x4", closed == refused and not refused.has("4x4") and refused.has("Utilitaires"), str(closed))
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
	_check("garage : aucun onglet fermé, aucun message de réserve", menu.screen == "pick" and dim == 0 and _button(menu, "Changer d'arène") == null)
	menu.go("veh")
	for i in 4:
		await process_frame
	_check("retour à l'étape Véhicule : la réserve s'applique de nouveau", _button(menu, "Changer d'arène") != null)
	menu.go("ready")
	_check("étape Départ refusée : retour à l'étape Véhicule", menu.screen == "veh")
	menu.start.emit()
	for i in 6:
		await process_frame
	_check("lancement refusé : pas de match, menu ouvert", current_scene == m and m.state == 0 and not main_s.skip_menu and menu.screen == "veh" and save.pref("vehicle") == "ht")

	# 2. Lancement direct (rejouer, ligne de commande) avec un véhicule refusé : retour au menu, sans remplacement.
	main_s.skip_menu = true
	reload_current_scene()
	await scene_changed
	m = await _menu_ready()
	menu = m.menu
	_check("lancement direct refusé : étape Véhicule, véhicule gardé", m.state == 0 and menu.screen == "veh" and not main_s.skip_menu and save.pref("vehicle") == "ht"
		and _label(menu, "Pacific Fury : 4x4 et buggys seulement"))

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
	_check("heure et météo fixes : ni nuit ni pluie malgré les réglages", wx.fixed_sky(9) and not wx.fixed_sky(0) and not wx.night
		and m.weather.kind == "clear" and m.weather.r == 0.0, "nuit %s temps %s" % [wx.night, m.weather.kind])
	m.weather.hq = false
	m.weather.start()
	_check("étape Départ : mention fixe, pas de choix Jour / Nuit ni Météo", _label(menu, "Fin d'après-midi, grand soleil")
		and _button(menu, "☾ Nuit") == null and _button(menu, "Pluie") == null)
	menu._stab = "game"
	menu.go("set")
	for i in 3:
		await process_frame
	_check("paramètres, onglet Jeu : même mention, aucun réglage d'heure ni de météo", _label(menu, "Pacific Fury : fin d'après-midi, grand soleil")
		and _button(menu, "☾ Nuit") == null and _button(menu, "Pluie") == null)
	menu._stab = "gfx"
	_check("réglages du joueur gardés pour les autres arènes", bool(save.pref("night")) and save.pref("weather") == "rain")
	menu.go("veh")
	_button(menu, "Voitures").pressed.emit()
	for i in 3:
		await process_frame
	_check("onglet fermé avec un 4x4 : véhicule gardé, retour proposé", save.pref("vehicle") == pick and _label(menu, "Cette catégorie n'y roule pas") and _button(menu, "Revenir à ") != null)
	_button(menu, "Changer d'arène").pressed.emit()
	for i in 3:
		await process_frame
	_check("« Changer d'arène » ramène au choix de l'arène", menu.screen == "play")
	_check("carte de l'arène : mention des catégories", _label(menu, "4x4 et buggys seulement") or _label(menu, "4X4 ET BUGGYS SEULEMENT"))
	# Hors des écrans du véhicule, le fond du menu est un match d'IA : lui aussi ne prend que des véhicules admis.
	for i in 30:
		await process_frame
	var demo_ok: bool = m.cars.size() > 1
	for c in m.cars:
		demo_ok = demo_ok and ids.has(c.type_id)
	_check("démonstration : seulement des véhicules admis", demo_ok, "%d véhicules" % m.cars.size())

	# 4. Salon multijoueur : un invité en Voiture bloque le départ ; les bots sont tirés parmi les véhicules admis.
	var net: Node = root.get_node("Net")
	net.host()
	if not net.online():
		print("NON EXECUTE salon multijoueur : hôte local impossible ici (%s)" % net.status)
	else:
		net.players[2] = net._clean_info({"n": "Invité", "ty": "ht"})
		net.send_info()
		_check("salon : invité en Voiture signalé", net.not_allowed() == ["Invité"], str(net.not_allowed()))
		menu.go("mp")
		for i in 3:
			await process_frame
		var go_b := _button(menu, "Lancer la partie")
		_check("salon : message et départ bloqué", go_b != null and go_b.disabled and _label(menu, "À changer de véhicule avant le départ : Invité"))
		net.start_game()
		_check("salon : lancement refusé par l'hôte", net.game == null)
		net.players[2] = net._clean_info({"n": "Invité", "ty": "rm"})
		_check("salon : plus personne de refusé en 4x4", net.not_allowed().is_empty())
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
