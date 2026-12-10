class_name MainMenu
extends Control
## Menus du jeu (étape 6), repris du jeu web : accueil, Jouer, Garage (peinture, décorations,
## équipements, skins et boutique), Pilote, Paramètres. Le véhicule du joueur est présenté
## à droite de l'écran, dans l'arène (main.gd s'en charge, voir showroom_changed).
## Tous les choix sont enregistrés (SaveGame). Raccourci : Entrée = Jouer / lancer le match.

signal start
signal showroom_changed       # le véhicule présenté doit être reconstruit
signal quit_game
signal quality_changed        # résolution, ombres, reflets ou éclairages modifiés (étape 7)
signal weather_changed        # météo choisie dans les paramètres
signal night_changed          # jour / nuit : l'arène est rechargée

const MODES := [["classic", "Classique", "Véhicules d'origine, bandes de course"],
	["fury", "Fury", "Pointes, béliers et lance-flammes"],
	["nawak", "Nawak", "Bonus : flammes, grenades, huile, TNT"]]
const DIFFS := [["easy", "Facile"], ["medium", "Moyen"], ["hard", "Difficile"]]

## Écran affiché à l'ouverture (« garage » depuis l'écran de résultats).
static var start_screen := "home"

var screen := "home"
var _content: VBoxContainer
var _scroll: ScrollContainer
var _prof_btn: Button
var _cat := ""
var _pending := {}          # achat en attente : id, nom, prix, action
var _pilot_col := 0
var _pilot_edit: LineEdit
var _pilot_msg: Label
var _q_preset_btns: Array[Button] = []
var _q_sliders := {}
var _q_values := {}
var _q_note: Label


func _init() -> void:
	theme = UiTheme.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Dégradé sombre à gauche, derrière le panneau.
	var shade := TextureRect.new()
	var g := GradientTexture2D.new()
	var gr := Gradient.new()
	gr.set_color(0, Color(0.05, 0.035, 0.025, 0.85))
	gr.set_color(1, Color(0.05, 0.035, 0.025, 0.0))
	g.gradient = gr
	g.fill_to = Vector2(1, 0)
	shade.texture = g
	shade.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	shade.offset_right = 900
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)

	var root := VBoxContainer.new()
	root.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	root.offset_left = 24
	root.offset_top = 16
	root.offset_bottom = -16
	root.offset_right = 24 + 600
	root.add_theme_constant_override("separation", 10)
	add_child(root)

	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 16)
	var t := UiTheme.title("DESTRUCTION FURY !", 44)
	head.add_child(t)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(sp)
	_prof_btn = UiTheme.button("", func() -> void: go("pilot"), 18)
	head.add_child(_prof_btn)
	root.add_child(head)

	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(_scroll)
	_content = VBoxContainer.new()
	_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.add_theme_constant_override("separation", 12)
	_scroll.add_child(_content)


func _ready() -> void:
	SaveGame.load_game()
	_cat = VehicleTypes.TYPES[SaveGame.pref("vehicle")]["cat"]
	Net.lobby_changed.connect(func() -> void:
		if screen == "mp":
			render())
	var sc := start_screen
	start_screen = "home"
	go(sc)


func mode() -> String:
	return SaveGame.pref("mode")


func vehicle() -> String:
	return SaveGame.pref("vehicle")


## Change d'écran (et redessine).
func go(sc: String) -> void:
	if SaveGame.profile()["name"] == "":
		sc = "pilot"           # premier lancement : créer son pilote d'abord
	var was_garage := screen == "garage"
	screen = sc
	_pending = {}
	if sc == "mp":
		Net.send_info()          # véhicule ou garage peut-être changé depuis
	render()
	_scroll.scroll_vertical = 0
	if was_garage != (sc == "garage"):
		showroom_changed.emit()


func render() -> void:
	var keep := _scroll.scroll_vertical
	for c in _content.get_children():
		_content.remove_child(c)
		c.queue_free()
	_update_profile()
	match screen:
		"home": _home()
		"play": _play()
		"garage": _garage()
		"pilot": _pilot()
		"set": _settings()
		"mp": _mp()
	_restore_scroll.call_deferred(keep)


func _restore_scroll(v: int) -> void:
	_scroll.scroll_vertical = v


func _update_profile() -> void:
	var p := SaveGame.profile()
	_prof_btn.text = "⛑ %s   ★ %d" % [p["name"] if p["name"] != "" else "Crée ton pilote", int(p["pts"])]
	_prof_btn.add_theme_color_override("font_color", Shop.color(int(p["helmet"])).lightened(0.15))


func _bar(title: String) -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	if SaveGame.profile()["name"] != "":
		h.add_child(UiTheme.button("‹ Menu", func() -> void: go("home"), 18, 40))
	h.add_child(UiTheme.title(title, 32))
	_content.add_child(h)


# ---------------------------------------------------------------- accueil

func _home() -> void:
	_content.add_child(UiTheme.label("Destruction derby · le dernier véhicule encore capable de rouler gagne", 18, UiTheme.SOFT))
	var play := UiTheme.cta("JOUER", func() -> void: go("play"), 34, 76)
	_content.add_child(play)
	play.grab_focus.call_deferred()
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	for e in [["Garage", "Peinture, kits et boutique", "garage"], ["Pilote", "Ton personnage et tes points", "pilot"],
			["Multijoueur", "En réseau, avec ou sans bots", "mp"], ["Paramètres", "Difficulté et commandes", "set"]]:
		var target: String = e[2]
		var b := UiTheme.button("%s\n%s" % [e[0], e[1]], func() -> void: go(target), 17, 74)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.disabled = target == ""
		grid.add_child(b)
	_content.add_child(grid)
	if OS.get_name() != "Android" and OS.get_name() != "iOS":
		_content.add_child(UiTheme.button("Quitter le jeu", func() -> void: quit_game.emit(), 18, 42))


# ---------------------------------------------------------------- jouer

func _set_pref(k: String, v: Variant, rebuild := false) -> void:
	SaveGame.set_pref(k, v)
	render()
	if rebuild:
		showroom_changed.emit()


func _play() -> void:
	_bar("Jouer")
	var modes := HBoxContainer.new()
	modes.add_theme_constant_override("separation", 8)
	for md in MODES:
		var id: String = md[0]
		var b := UiTheme.button("%s\n%s" % [md[1], md[2]], func() -> void: _set_pref("mode", id, true), 15, 70)
		b.toggle_mode = true
		b.button_pressed = id == mode()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		modes.add_child(b)
	_content.add_child(modes)

	var ar := HBoxContainer.new()
	ar.add_theme_constant_override("separation", 6)
	for i in Arena.TITLES.size():
		var k := i
		var b := UiTheme.button(Arena.TITLES[i], func() -> void:
			SaveGame.set_pref("opponents", mini(int(SaveGame.pref("opponents")), 19 if k == Arena.STADE_XL else 11))
			_set_pref("arena", k), 17, 40)
		b.toggle_mode = true
		b.button_pressed = i == int(SaveGame.pref("arena"))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		ar.add_child(b)
	UiTheme.row(_content, "Arène", ar)

	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 6)
	for c in Shop.CATS:
		var cid: String = c[0]
		var b := UiTheme.button(c[1], func() -> void:
			_cat = cid
			var list: Array = Shop.CATS.filter(func(x: Array) -> bool: return x[0] == cid)[0][2]
			if not list.has(vehicle()):
				_set_pref("vehicle", list[0], true)
			else:
				render(), 18, 40)
		b.toggle_mode = true
		b.button_pressed = cid == _cat
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tabs.add_child(b)
	_content.add_child(tabs)

	var cards := GridContainer.new()
	cards.columns = 2
	cards.add_theme_constant_override("h_separation", 8)
	cards.add_theme_constant_override("v_separation", 8)
	for c in Shop.CATS:
		if c[0] != _cat:
			continue
		for id in c[2]:
			cards.add_child(_card(id))
	_content.add_child(cards)

	var bottom := HBoxContainer.new()
	bottom.add_theme_constant_override("separation", 10)
	var maxo := 19 if int(SaveGame.pref("arena")) == Arena.STADE_XL else 11
	bottom.add_child(_stepper("Adversaires", int(SaveGame.pref("opponents")), 1, maxo, func(v: int) -> void: _set_pref("opponents", v)))
	var go_b := UiTheme.cta("LANCER", func() -> void: start.emit(), 30, 60)
	go_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(go_b)
	_content.add_child(bottom)
	go_b.grab_focus.call_deferred()


func _card(id: String) -> Button:
	var t: Dictionary = VehicleTypes.TYPES[id]
	var b := Button.new()
	b.toggle_mode = true
	b.button_pressed = id == vehicle()
	b.custom_minimum_size = Vector2(0, 168)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.pressed.connect(func() -> void: _set_pref("vehicle", id, true))
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 12
	v.offset_top = 8
	v.offset_right = -12
	v.offset_bottom = -8
	v.add_theme_constant_override("separation", 2)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var on := id == vehicle()
	var ink := Color("1a0f05") if on else UiTheme.INK
	var n := UiTheme.label(t["name"], 22, ink)
	n.add_theme_font_override("font", UiTheme.title_font())
	v.add_child(n)
	var drv: String = "6x6" if t["drive"] == "awd" and t.get("tandem", false) else VehicleTypes.DRV[t["drive"]]["n"]
	v.add_child(UiTheme.label("%s\n%s · %s" % [t["desc"], drv, Shop.DRIVE_HINT[t["drive"]]], 13, Color(ink, 0.85)))
	for k in Shop.STATS[id]:
		var h := HBoxContainer.new()
		var l := UiTheme.label(k, 12, Color(ink, 0.8))
		l.custom_minimum_size = Vector2(64, 0)
		h.add_child(l)
		var pb := ProgressBar.new()
		pb.show_percentage = false
		pb.max_value = 1.0
		pb.value = Shop.STATS[id][k]
		pb.custom_minimum_size = Vector2(0, 7)
		pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var fill := StyleBoxFlat.new()
		fill.bg_color = Color("1a0f05") if on else UiTheme.ORG
		var bgs := StyleBoxFlat.new()
		bgs.bg_color = Color(0, 0, 0, 0.3)
		pb.add_theme_stylebox_override("fill", fill)
		pb.add_theme_stylebox_override("background", bgs)
		h.add_child(pb)
		v.add_child(h)
	for c in v.find_children("*", "Control", true, false):
		(c as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(v)
	return b


func _stepper(text: String, val: int, lo: int, hi: int, cb: Callable) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	h.add_child(UiTheme.label(text, 18, UiTheme.SOFT))
	var m := UiTheme.button("−", func() -> void: cb.call(hi if val <= lo else val - 1), 22, 44)
	m.custom_minimum_size.x = 44
	h.add_child(m)
	var l := UiTheme.label(str(val), 24)
	l.custom_minimum_size = Vector2(36, 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h.add_child(l)
	var p := UiTheme.button("+", func() -> void: cb.call(lo if val >= hi else val + 1), 22, 44)
	p.custom_minimum_size.x = 44
	h.add_child(p)
	return h


# ---------------------------------------------------------------- multijoueur (étape 8)

var _ip_edit: LineEdit


func _mp() -> void:
	_bar("Multijoueur")
	if not Net.online() and not Net.connecting():
		_content.add_child(_wrap(UiTheme.label("Jouez à plusieurs sur le même réseau (box, wifi). Un joueur héberge, "
			+ "les autres entrent son adresse IP. Chacun choisit son véhicule dans Jouer et son look au Garage.", 17, UiTheme.SOFT)))
		var h := UiTheme.cta("HÉBERGER UNE PARTIE", func() -> void: Net.host(), 26, 60)
		_content.add_child(h)
		h.grab_focus.call_deferred()
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		_ip_edit = LineEdit.new()
		_ip_edit.placeholder_text = "Adresse IP de l'hôte (ex. 192.168.1.20)"
		_ip_edit.text = str(SaveGame.pref("mpip"))
		_ip_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_ip_edit.custom_minimum_size = Vector2(0, 46)
		_ip_edit.add_theme_font_size_override("font_size", 20)
		var do_join := func(_t := "") -> void:
			SaveGame.set_pref("mpip", _ip_edit.text.strip_edges())
			Net.join(_ip_edit.text)
		_ip_edit.text_submitted.connect(do_join)
		row.add_child(_ip_edit)
		row.add_child(UiTheme.button("Rejoindre", do_join, 20, 46))
		_content.add_child(row)
		if Net.status != "":
			_content.add_child(_wrap(UiTheme.label(Net.status, 17, UiTheme.ORG)))
		_content.add_child(_wrap(UiTheme.label("Si ça ne se connecte pas : autorise « Destruction Fury » (ou Godot) dans le pare-feu "
			+ "de l'ordinateur qui héberge, Windows ou macOS (port UDP %d). Par Internet, l'hôte doit ouvrir ce port sur sa box." % Net.PORT, 14, UiTheme.SOFT)))
		return
	if Net.connecting():
		_content.add_child(UiTheme.label(Net.status, 20))
		_content.add_child(UiTheme.button("Annuler", func() -> void: Net.leave(), 18, 44))
		return
	var host := Net.is_host()
	if host:
		var ips := Net.local_ips()
		_content.add_child(_wrap(UiTheme.label("Ton adresse IP à donner aux autres : %s" % (", ".join(ips) if not ips.is_empty() else "introuvable"), 20, UiTheme.ORG)))
	elif Net.status != "":
		_content.add_child(_wrap(UiTheme.label(Net.status, 17, UiTheme.SOFT)))
	var c: Dictionary = Net.cfg
	var mdn := {"classic": "Classique", "fury": "Fury", "nawak": "Nawak"}
	if not c.is_empty():
		_content.add_child(UiTheme.label("Arène %s · mode %s · %d bots%s" % [Arena.TITLES[int(c["ar"])], mdn.get(c["md"], "?"),
			int(c["bots"]), "" if host else " (choisis par l'hôte)"], 18))
	# Joueurs du salon.
	var ids: Array = Net.players.keys()
	ids.sort()
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 4)
	for id in ids:
		var p: Dictionary = Net.players[id]
		var r := HBoxContainer.new()
		r.add_theme_constant_override("separation", 10)
		var dot := ColorRect.new()
		dot.color = Shop.color(int(p.get("hc", 0xff6a13)))
		dot.custom_minimum_size = Vector2(16, 16)
		dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(dot)
		var ty: String = p.get("ty", "x4")
		var tn: String = VehicleTypes.TYPES[ty]["name"] if VehicleTypes.TYPES.has(ty) else "?"
		var tag := (" (toi)" if int(id) == Net.my_id() else "") + (" · hôte" if int(id) == 1 else "")
		r.add_child(UiTheme.label("%s%s — %s" % [p.get("n", "Pilote"), tag, tn], 19))
		list.add_child(r)
	_content.add_child(list)
	_content.add_child(UiTheme.label("Ton véhicule et ton look se changent dans Jouer et Garage.", 14, UiTheme.SOFT))
	if host:
		var md := HBoxContainer.new()
		md.add_theme_constant_override("separation", 6)
		for m in MODES:
			var id: String = m[0]
			var b := UiTheme.button(m[1], func() -> void:
				SaveGame.set_pref("mode", id)
				Net.send_info(), 17, 40)
			b.toggle_mode = true
			b.button_pressed = id == mode()
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			md.add_child(b)
		UiTheme.row(_content, "Mode", md)
		var ar := HBoxContainer.new()
		ar.add_theme_constant_override("separation", 6)
		for i in Arena.TITLES.size():
			var k := i
			var b := UiTheme.button(Arena.TITLES[i], func() -> void:
				SaveGame.set_pref("arena", k)
				Net.send_info(), 16, 40)
			b.toggle_mode = true
			b.button_pressed = i == int(SaveGame.pref("arena"))
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			ar.add_child(b)
		UiTheme.row(_content, "Arène", ar)
		var bottom := HBoxContainer.new()
		bottom.add_theme_constant_override("separation", 10)
		var maxb := Net.max_cars(int(SaveGame.pref("arena"))) - 1
		bottom.add_child(_stepper("Bots", clampi(int(SaveGame.pref("mpbots")), 0, maxb), 0, maxb, func(v: int) -> void:
			SaveGame.set_pref("mpbots", v)
			Net.send_info()))
		var go_b := UiTheme.cta("LANCER LA PARTIE", func() -> void: Net.start_game(), 26, 60)
		go_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bottom.add_child(go_b)
		_content.add_child(bottom)
		go_b.grab_focus.call_deferred()
	else:
		_content.add_child(UiTheme.label("En attente du lancement par l'hôte…", 20, UiTheme.ORG))
	_content.add_child(UiTheme.button("Quitter le salon", func() -> void: Net.leave(), 18, 44))


static func _wrap(l: Label) -> Label:
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


# ---------------------------------------------------------------- garage

func _cust(k: String, v: Variant) -> void:
	SaveGame.set_cust(mode(), k, v)
	_pending = {}
	render()
	showroom_changed.emit()


func _ask_buy(id: String, n: String, price: int, apply: Callable) -> void:
	_pending = {"id": id, "n": n, "p": price, "apply": apply}
	render()


func _garage() -> void:
	_bar("Garage")
	var md := mode()
	var fury := md == "fury"
	var c := SaveGame.cust(md)
	_content.add_child(UiTheme.label("★ %d points · on en gagne en remportant des matchs" % SaveGame.points(), 18, UiTheme.ORG))

	var seg := HBoxContainer.new()
	seg.add_theme_constant_override("separation", 6)
	for m in MODES:
		var id: String = m[0]
		var b := UiTheme.button(m[1], func() -> void: _set_pref("mode", id, true), 18, 40)
		b.toggle_mode = true
		b.button_pressed = id == md
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		seg.add_child(b)
	UiTheme.row(_content, "Mode", seg)

	var vf := UiTheme.flow()
	for id in VehicleTypes.TYPES:
		var vid: String = id
		var b := UiTheme.button(VehicleTypes.TYPES[id]["name"], func() -> void:
			_cat = VehicleTypes.TYPES[vid]["cat"]
			_set_pref("vehicle", vid, true), 16, 36)
		b.toggle_mode = true
		b.button_pressed = id == vehicle()
		vf.add_child(b)
	UiTheme.row(_content, "Véhicule", vf)

	# Carrosserie : couleurs gratuites puis peintures premium.
	var body := UiTheme.flow()
	for col in Shop.BODY[md]:
		var cv: int = col
		body.add_child(UiTheme.swatch(Shop.color(cv), cv == c["base"], false, func() -> void: _cust("base", cv)))
	for p in Shop.PREMIUM[md]:
		var cv: int = p[0]
		var pn: String = p[1]
		var owned := SaveGame.owns("col:%d" % cv)
		var s := UiTheme.swatch(Shop.color(cv), cv == c["base"], not owned, func() -> void:
			if owned:
				_cust("base", cv)
			else:
				_ask_buy("col:%d" % cv, "Peinture " + pn, Shop.PREMIUM_PRICE, func() -> void: _cust("base", cv)))
		s.tooltip_text = pn + ("" if owned else " · %d points" % Shop.PREMIUM_PRICE)
		body.add_child(s)
	UiTheme.row(_content, "Carrosserie", body)

	var lv := UiTheme.flow()
	var key := "w" if fury else "t"
	for l in Shop.LIVERIES[md]:
		var v: int = l[0]
		var b := UiTheme.button(l[1], func() -> void: _cust(key, v), 16, 36)
		b.toggle_mode = true
		b.button_pressed = v == int(c[key])
		lv.add_child(b)
	UiTheme.row(_content, "Peinture de guerre" if fury else "Décoration", lv)

	var c2 := UiTheme.flow()
	for col in Shop.DECO:
		var cv: int = col
		c2.add_child(UiTheme.swatch(Shop.color(cv), cv == c["c2"], false, func() -> void: _cust("c2", cv)))
	UiTheme.row(_content, "Couleur déco", c2)
	if not fury:
		var c3 := UiTheme.flow()
		for col in Shop.DECO:
			var cv: int = col
			c3.add_child(UiTheme.swatch(Shop.color(cv), cv == c["c3"], false, func() -> void: _cust("c3", cv)))
		UiTheme.row(_content, "Liseré", c3)
		var n: int = c["num"]
		UiTheme.row(_content, "Numéro", _stepper("", n, 1, 99, func(v: int) -> void: _cust("num", v)))

	var kits := UiTheme.flow()
	var kit: Array = c["kit"]
	for it in Shop.ITEMS["fury" if fury else "classic"]:
		var id: String = it["id"]
		var owned := SaveGame.owns(id)
		var on := owned and kit.has(id)
		var b := UiTheme.button(("" if owned else "🔒 ") + it["n"] + ("" if owned else " · %d" % int(it["p"])), func() -> void:
			if not owned:
				_ask_buy(id, it["n"], it["p"], func() -> void: _toggle_kit(id, true))
			else:
				_toggle_kit(id, false), 16, 36)
		b.toggle_mode = true
		b.button_pressed = on
		kits.add_child(b)
	UiTheme.row(_content, "Équipements", kits)

	if not fury:
		var sk := UiTheme.flow()
		var cur: String = c.get("sk", "")
		var none := UiTheme.button("Aucun", func() -> void: _cust("sk", ""), 16, 36)
		none.toggle_mode = true
		none.button_pressed = cur == ""
		sk.add_child(none)
		var vcat: String = VehicleTypes.TYPES[vehicle()]["cat"]
		for s in Shop.SKINS:
			if s.has("cat") and s["cat"] != vcat:
				continue
			var id: String = s["id"]
			var owned := SaveGame.owns("sk:" + id)
			var b := UiTheme.button(("" if owned else "🔒 ") + s["n"] + ("" if owned else " · %d" % int(s["p"])), func() -> void:
				if owned:
					_cust("sk", id)
				else:
					_ask_buy("sk:" + id, "Skin " + s["n"], s["p"], func() -> void: _cust("sk", id)), 16, 36)
			b.toggle_mode = true
			b.button_pressed = cur == id and owned
			sk.add_child(b)
		UiTheme.row(_content, "Skins", sk)

	if not _pending.is_empty():
		var pan := PanelContainer.new()
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 12)
		var price: int = _pending["p"]
		var ok := SaveGame.points() >= price
		var l := UiTheme.label("%s · %d points%s" % [_pending["n"], price, "" if ok else "\n(il t'en manque %d)" % (price - SaveGame.points())], 18)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		var buy := UiTheme.cta("Acheter", func() -> void:
			var p := _pending
			if SaveGame.buy(p["id"], p["p"]):
				_pending = {}
				(p["apply"] as Callable).call(), 22, 50)
		buy.disabled = not ok
		h.add_child(buy)
		h.add_child(UiTheme.button("✕", func() -> void:
			_pending = {}
			render(), 18, 50))
		pan.add_child(h)
		_content.add_child(pan)
		_scroll_to_end.call_deferred()


func _scroll_to_end() -> void:
	_scroll.scroll_vertical = int(_scroll.get_v_scroll_bar().max_value)


func _toggle_kit(id: String, force: bool) -> void:
	var kit: Array = (SaveGame.cust(mode())["kit"] as Array).duplicate()
	if force or not kit.has(id):
		if not kit.has(id):
			kit.append(id)
	else:
		kit.erase(id)
	_cust("kit", kit)


# ---------------------------------------------------------------- pilote

func _pilot() -> void:
	var p := SaveGame.profile()
	var first: bool = p["name"] == ""
	_bar("Crée ton pilote" if first else "Pilote")
	_pilot_col = int(p["helmet"])
	_pilot_edit = LineEdit.new()
	_pilot_edit.max_length = 14
	_pilot_edit.placeholder_text = "Ton nom de pilote"
	_pilot_edit.text = p["name"]
	_pilot_edit.text_submitted.connect(func(_t: String) -> void: _save_pilot())
	UiTheme.row(_content, "Pseudo", _pilot_edit)
	_pilot_edit.grab_focus.call_deferred()
	var hel := UiTheme.flow()
	for col in Shop.HELMETS:
		var cv: int = col
		hel.add_child(UiTheme.swatch(Shop.color(cv), cv == _pilot_col, false, func() -> void:
			_pilot_col = cv
			# Redessine seulement les pastilles (garde le pseudo en cours de saisie).
			var i := 0
			for b in hel.get_children():
				var on: bool = Shop.HELMETS[i] == cv
				var sb := (b as Button).get_theme_stylebox("normal").duplicate() as StyleBoxFlat
				sb.border_color = Color.WHITE if on else Color(0, 0, 0, 0.5)
				sb.set_border_width_all(3 if on else 2)
				(b as Button).add_theme_stylebox_override("normal", sb)
				(b as Button).add_theme_stylebox_override("pressed", sb)
				i += 1))
	UiTheme.row(_content, "Casque", hel)

	var objs := 0
	for id in p["owned"]:
		if not String(id).begins_with("col:"):
			objs += 1
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 8)
	for e in [["Points", str(int(p["pts"]))], ["Victoires", str(SaveGame.wins())], ["Objets", str(objs)]]:
		var pan := PanelContainer.new()
		pan.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var v := VBoxContainer.new()
		v.add_child(UiTheme.label(e[0], 15, UiTheme.SOFT))
		var b := UiTheme.title(e[1], 28)
		b.add_theme_constant_override("shadow_offset_x", 0)
		b.add_theme_constant_override("shadow_offset_y", 0)
		v.add_child(b)
		pan.add_child(v)
		grid.add_child(pan)
	_content.add_child(grid)
	_pilot_msg = UiTheme.label("", 18, UiTheme.ORG)
	_content.add_child(_pilot_msg)
	_content.add_child(UiTheme.cta("Enregistrer", _save_pilot, 26, 56))


func _save_pilot() -> void:
	var n := " ".join(_pilot_edit.text.strip_edges().split(" ", false)).left(14)
	if n == "":
		_pilot_msg.text = "Choisis un pseudo pour ton pilote."
		_pilot_edit.grab_focus()
		return
	var p := SaveGame.profile()
	p["name"] = n
	p["helmet"] = _pilot_col
	SaveGame.save()
	go("home")


# ---------------------------------------------------------------- paramètres

func _settings() -> void:
	_bar("Paramètres")
	var seg := HBoxContainer.new()
	seg.add_theme_constant_override("separation", 6)
	for d in DIFFS:
		var id: String = d[0]
		var b := UiTheme.button(d[1], func() -> void: _set_pref("difficulty", id), 18, 42)
		b.toggle_mode = true
		b.button_pressed = id == SaveGame.pref("difficulty")
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		seg.add_child(b)
	UiTheme.row(_content, "Difficulté", seg)
	_content.add_child(UiTheme.label("Victoire : +150 points en Facile, +300 en Moyen, +500 en Difficile, et +50 par voiture détruite.", 16, UiTheme.SOFT))
	# Étape 7 : jour / nuit, météo, sons et qualité graphique.
	UiTheme.row(_content, "Moment", _seg([[false, "Jour"], [true, "Nuit"]], SaveGame.pref("night"), func(v: Variant) -> void:
		SaveGame.set_pref("night", v)
		night_changed.emit()))
	UiTheme.row(_content, "Météo", _seg(Weather.CHOICES, SaveGame.pref("weather"), func(v: Variant) -> void:
		SaveGame.set_pref("weather", v)
		weather_changed.emit()
		render()))
	var wl := UiTheme.label("Auto : le temps change pendant le match. La pluie mouille la piste : ça glisse. Pas de pluie dans le Dôme.", 16, UiTheme.SOFT)
	wl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	wl.custom_minimum_size = Vector2(560, 0)
	_content.add_child(wl)
	UiTheme.row(_content, "Sons", _seg([[true, "Oui"], [false, "Non"]], SaveGame.pref("sounds"), func(v: Variant) -> void:
		SaveGame.set_pref("sounds", v)
		Sound.set_sounds(v)
		render()))
	UiTheme.row(_content, "Musique", _seg([[true, "Oui"], [false, "Non"]], SaveGame.pref("music"), func(v: Variant) -> void:
		SaveGame.set_pref("music", v)
		Sound.set_music(v)
		render()))

	_content.add_child(UiTheme.title("Qualité graphique", 28))
	var qs := HBoxContainer.new()
	qs.add_theme_constant_override("separation", 6)
	_q_preset_btns.clear()
	for i in Quality.NAMES.size():
		var b := UiTheme.button(Quality.NAMES[i], func() -> void:
			Quality.use_preset(i)
			_q_sync()
			quality_changed.emit(), 18, 42)
		b.toggle_mode = true
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		qs.add_child(b)
		_q_preset_btns.append(b)
	UiTheme.row(_content, "Préréglage", qs)
	_q_sliders.clear()
	_q_values.clear()
	for sd in Quality.SLIDERS:
		var k: String = sd[0]
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		var sl := HSlider.new()
		sl.min_value = sd[2]
		sl.max_value = sd[3]
		sl.step = sd[4]
		sl.value = Quality.value(k)
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sl.custom_minimum_size = Vector2(0, 30)
		var val := UiTheme.label("", 17)
		val.custom_minimum_size = Vector2(110, 0)
		h.add_child(sl)
		h.add_child(val)
		sl.value_changed.connect(func(v: float) -> void:
			if int(v) == Quality.value(k):
				return
			Quality.set_value(k, int(v))
			_q_sync()
			quality_changed.emit())
		UiTheme.row(_content, sd[1], h)
		_q_sliders[k] = sl
		_q_values[k] = val
	_q_note = UiTheme.label("", 16, UiTheme.SOFT)
	_q_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_q_note.custom_minimum_size = Vector2(560, 0)
	_content.add_child(_q_note)
	_q_sync()
	var tip := UiTheme.label("Clavier : flèches ou ZQSD pour conduire, Espace frein à main, C change de vue, E objet (Nawak), R remet sur les roues, Échap pause, Entrée lance le match.\nUn contact avec un adversaire est obligatoire toutes les 60 s. Propulsion : l'arrière décroche et les chocs arrière coupent la puissance. Traction : sous-vire et craint les chocs avant. 4x4 : meilleure motricité, pertes réparties.", 16, UiTheme.SOFT)
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tip.custom_minimum_size = Vector2(560, 0)
	_content.add_child(tip)


## Boutons à choix unique : options = [[valeur, texte], ...] ; cb reçoit la valeur choisie.
func _seg(options: Array, current: Variant, cb: Callable) -> HFlowContainer:
	var f := UiTheme.flow()
	for o in options:
		var val: Variant = o[0]
		var b := UiTheme.button(o[1], func() -> void: cb.call(val), 17, 40)
		b.toggle_mode = true
		b.button_pressed = val == current
		b.custom_minimum_size.x = 90
		f.add_child(b)
	return f


## Met à jour les curseurs et le préréglage affiché après un changement de qualité.
func _q_sync() -> void:
	var pi := Quality.preset_index()
	for i in _q_preset_btns.size():
		_q_preset_btns[i].set_pressed_no_signal(i == pi)
	for k in _q_sliders:
		var v := Quality.value(k)
		(_q_sliders[k] as HSlider).set_value_no_signal(v)
		(_q_values[k] as Label).text = Quality.text(k, v)
	if _q_note:
		_q_note.text = ("Réglages perso" if pi < 0 else "Préréglage " + Quality.NAMES[pi]) \
			+ ". * = appliqué au prochain match. Les images par seconde s'affichent en haut à gauche pendant le match."


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.is_pressed() and not event.is_echo():
		var k := (event as InputEventKey).physical_keycode
		if k == KEY_ENTER or k == KEY_KP_ENTER:
			if screen == "play":
				start.emit()
			elif screen == "home":
				go("play")
			else:
				return
			get_viewport().set_input_as_handled()
		elif k == KEY_ESCAPE and screen != "home" and SaveGame.profile()["name"] != "":
			go("home")
			get_viewport().set_input_as_handled()
