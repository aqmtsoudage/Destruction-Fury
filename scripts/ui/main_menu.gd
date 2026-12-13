class_name MainMenu
extends Control
## Menus du jeu, repris du jeu web (#menu) : accueil, Jouer, Garage (peinture, décorations,
## équipements, skins et boutique), Pilote, Multijoueur, Paramètres. Colonne de 780 px à
## gauche sur un dégradé sombre ; derrière, l'arène montre un match d'IA (ou le véhicule
## du joueur au garage), voir main.gd. Tous les choix sont enregistrés (SaveGame).
## Raccourci : Entrée = Jouer / lancer le match (si aucun bouton n'a le focus).

signal start
signal showroom_changed       # mode ou véhicule du garage changé : le décor du menu est refait
signal quit_game
signal quality_changed        # réglage graphique appliqué tout de suite
signal weather_changed        # météo choisie dans les paramètres
signal night_changed          # jour / nuit : l'arène est rechargée
signal reload_with(title: String, sub: String)   # rechargement avec écran de chargement (arène, matériaux)

const MODES := [["classic", "Classique", "Véhicules d'origine, bandes de course"],
	["fury", "Fury", "Pointes, béliers et lance-flammes"],
	["nawak", "Nawak", "Bonus : foudre, bouclier, missiles, TNT…"]]
const DIFFS := [["easy", "Easy"], ["medium", "Medium"], ["hard", "Hard"]]
## Onglets et cartes de l'écran Jouer (CATS du jeu web, dans son ordre).
const CATS := [["x4", "4x4", ["x4", "jp", "pk", "rd", "ml", "mk"]], ["car", "Voitures", ["rc", "sd", "ht", "wg", "mv", "sp"]],
	["suv", "SUV", ["cy", "rv", "tg", "x3", "rr", "dt"]], ["truck", "Camions", ["tr", "dp", "bs", "tw", "ct", "mx"]]]
## Choix de météo des paramètres (#wxSel du jeu web).
## Véhicules du garage, dans l'ordre de TYPES du jeu web.
const GARAGE := ["x4", "jp", "rd", "pk", "rc", "sd", "ht", "wg", "tr", "dp", "tw", "bs", "mv", "ml", "ct", "sp", "mk", "mx", "cy", "rv", "tg", "x3", "rr", "dt"]
const WX := [["auto", "Évolutive"], ["clear", "Soleil"], ["rain", "Pluie"], ["storm", "Orage"], ["fog", "Brouillard"]]
const TIP := "Bottes de paille et plots de chantier se percutent. Gauche : glisse le pouce pour braquer. " \
	+ "Droite : gaz, frein (maintenu à l'arrêt = marche arrière), frein à main. Un contact obligatoire toutes les 60 s. " \
	+ "Les zones goudronnées accrochent mieux, les bosses font décoller. Propulsion : l'arrière décroche et les chocs " \
	+ "arrière coupent la puissance. Traction : sous-vire et craint les chocs avant. 4x4 : meilleure motricité, pertes " \
	+ "réparties. Clavier : flèches ou ZQSD, Espace frein à main, C vue (dont l'intérieur), Échap pause, Entrée pour " \
	+ "lancer. Paysage conseillé."

## Écran affiché à l'ouverture (« garage » depuis l'écran de résultats, « set » après un rechargement…).
static var start_screen := "home"

var screen := "home"
var _ql := 0                # niveau de matériaux chargé (QL du jeu web) : « Appliquer ↻ » s'il change
var _scroll: ScrollContainer
var _col: VBoxContainer     # .mw : colonne de 780 px au plus
var _content: VBoxContainer
var _h1: Shout
var _prof_name: Label
var _prof_pts: Label
var _helmet: Helmet
var _cat := ""
var _pending := {}          # achat en attente : id, nom, prix, action
var _pilot_col := 0
var _pilot_edit: LineEdit
var _hel: HFlowContainer
var _pilot_msg: Label
var _q_preset_btns: Array[Button] = []
var _q_sliders := {}
var _q_values := {}
var _q_note: Label
var _q_apply: Button


func _init() -> void:
	theme = UiTheme.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ql = Quality.level()
	# Fond : linear-gradient(90deg, rgba(18,13,9,.95), rgba(18,13,9,.8) 55%, rgba(18,13,9,.42)).
	var shade := TextureRect.new()
	var g := GradientTexture2D.new()
	var gr := Gradient.new()
	var c0 := Color8(18, 13, 9)
	gr.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
	gr.colors = PackedColorArray([Color(c0, 0.95), Color(c0, 0.8), Color(c0, 0.42)])
	g.gradient = gr
	g.width = 256
	g.height = 4
	g.fill_to = Vector2(1, 0)
	shade.texture = g
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)

	_scroll = ScrollContainer.new()
	_scroll.set_anchors_preset(Control.PRESET_FULL_RECT)
	_scroll.offset_left = 16
	_scroll.offset_right = -16
	_scroll.offset_top = 14
	_scroll.offset_bottom = -14
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_scroll)
	# min-height:100% + justify-content:center : la colonne est centrée en hauteur.
	var outer := VBoxContainer.new()
	outer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	outer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	outer.alignment = BoxContainer.ALIGNMENT_CENTER
	_scroll.add_child(outer)
	_col = VBoxContainer.new()
	_col.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_col.add_theme_constant_override("separation", 12)
	outer.add_child(_col)

	# En-tête : titre et bouton du pilote.
	# (flex-wrap : le bouton du pilote passe sous le titre sur un écran étroit)
	var head := HFlowContainer.new()
	head.add_theme_constant_override("h_separation", 14)
	head.add_theme_constant_override("v_separation", 8)
	_h1 = Shout.make("", 52, UiTheme.INK, [[Vector2(3, 3), UiTheme.ORG], [Vector2(6, 6), Color(0, 0, 0, 0.6)]], UiTheme.anton_lh(52))
	_h1.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	head.add_child(_h1)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(sp)
	var prof := _tap(Color(0, 0, 0, 0.53), Color(0, 0, 0, 0.53), UiTheme.LINE, 1.5, 23, Vector4(8, 4, 16, 4))
	prof.custom_minimum_size = Vector2(0, 46)
	prof.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	prof.pressed.connect(func() -> void: go("pilot"))
	var ph := HBoxContainer.new()
	ph.add_theme_constant_override("separation", 8)
	_helmet = Helmet.new()
	ph.add_child(_helmet)
	_prof_name = UiTheme.label("", 17, UiTheme.INK, UiTheme.barlow_bold())
	ph.add_child(_prof_name)
	_prof_pts = UiTheme.label("", 17, UiTheme.ORG, UiTheme.barlow_bold())
	ph.add_child(_prof_pts)
	for c in ph.get_children():
		(c as Control).size_flags_vertical = Control.SIZE_SHRINK_CENTER
	prof.add_child(_ignore(ph))
	head.add_child(prof)
	_col.add_child(head)

	_content = VBoxContainer.new()
	_content.add_theme_constant_override("separation", 12)
	_col.add_child(_content)
	resized.connect(_fit)


func _ready() -> void:
	SaveGame.load_game()
	_cat = VehicleTypes.TYPES[vehicle()]["cat"]
	Net.lobby_changed.connect(func() -> void:
		if screen == "mp":
			render())
	Controls.music_toggled.connect(func() -> void:
		if screen == "set":
			render())
	_fit()
	var sc := start_screen
	start_screen = "home"
	go(sc)


## Largeur de l'écran en pixels « CSS » (celle des requêtes @media du jeu web).
func _vw() -> float:
	return size.x if size.x > 0.0 else get_viewport_rect().size.x


## Largeur de la colonne : 780 px au plus (.mw).
func _fit() -> void:
	var w := size.x if size.x > 0.0 else get_viewport_rect().size.x
	var nr := w < 400.0
	if nr != UiTheme.narrow:
		UiTheme.narrow = nr
		if _content.get_child_count() > 0:
			render.call_deferred()
	# h1 : font clamp(34px, 6vw, 52px)
	var fs := clampi(int(w * 0.06), 34, 52)
	if _h1.font_size != fs:
		_h1.font_size = fs
		_h1.font = UiTheme.anton_lh(fs)
		_h1.update_minimum_size()
		_h1.queue_redraw()
	var cw := minf(780.0, maxf(w - 32.0, 280.0))
	if absf(cw - _col.custom_minimum_size.x) < 1.0:
		return
	_col.custom_minimum_size.x = cw
	if _content.get_child_count() > 0:
		render.call_deferred()


func mode() -> String:
	return SaveGame.pref("mode")


func vehicle() -> String:
	var v: String = SaveGame.pref("vehicle")
	return v if VehicleTypes.TYPES.has(v) else "x4"


static func mode_color(m: String) -> Color:
	return UiTheme.FURY if m == "fury" else (UiTheme.NAWAK if m == "nawak" else UiTheme.ORG)


static func max_opponents() -> int:
	return 19 if int(SaveGame.pref("arena")) == Arena.STADE_XL else 11


## Change d'écran (et redessine).
func go(sc: String) -> void:
	if SaveGame.profile()["name"] == "":
		sc = "pilot"           # premier lancement : créer son pilote d'abord
	var was_garage := screen == "garage"
	screen = sc
	_pending = {}
	if sc == "mp":
		Net.send_info()          # véhicule ou garage peut-être changé depuis
	_scroll.scroll_vertical = 0       # nouvel écran : en haut (avant render(), qui garde le défilement en cours)
	_td_pos = 0.0
	_fling = 0.0
	render()
	if was_garage != (sc == "garage"):
		showroom_changed.emit()


func render() -> void:
	var keep := _scroll.scroll_vertical
	for c in _content.get_children():
		_content.remove_child(c)
		c.queue_free()
	_update_head()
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


## Titre (FURY à la couleur du mode) et bouton du pilote.
func _update_head() -> void:
	var mc := mode_color(mode())
	var sh: Array = [[Vector2(3, 3), UiTheme.ORG], [Vector2(6, 6), Color(0, 0, 0, 0.6)]]
	_h1.parts = [["DESTRUCTION ", UiTheme.INK, sh], ["FURY", mc, [[Vector2(3, 3), Color.BLACK]]], [" !", UiTheme.INK, sh]]
	_h1.text = "DESTRUCTION FURY !"
	_h1.queue_redraw()
	var p := SaveGame.profile()
	_prof_name.text = p["name"] if p["name"] != "" else "Crée ton pilote"
	_prof_pts.text = "★ %d" % int(p["pts"])
	_helmet.color = Shop.color(int(p["helmet"]))
	_helmet.queue_redraw()


## Barre de titre d'un écran : « ‹ Menu », titre, et à droite un texte (points au garage).
func _bar(title: String, right := "") -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	if SaveGame.profile()["name"] != "":
		h.add_child(UiTheme.back("‹ Menu", func() -> void: go("home")))
	var t := UiTheme.label(title, 30, UiTheme.INK, UiTheme.anton_lh(30))
	t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(t)
	if right != "":
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(sp)
		var r := UiTheme.label(right, 19, UiTheme.ORG, UiTheme.barlow_bold())
		r.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(r)
	_content.add_child(h)


# ---------------------------------------------------------------- éléments

## Bouton à fond dégradé (cartes, boutons de l'accueil, modes) : boîte cliquable.
func _tap(top: Color, bot: Color, border: Color, bw: float, r: float, pad: Vector4) -> Tap:
	var t := Tap.new()
	t.top = top
	t.bottom = bot
	t.border = border
	t.border_w = bw
	t.radius = r
	t.set_pad(pad)
	return t


## Rend un contrôle et ses enfants transparents aux clics (contenu d'un bouton).
static func _ignore(c: Control) -> Control:
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for x in c.find_children("*", "Control", true, false):
		(x as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


static func _wrap(l: Label) -> Label:
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


## Groupe à choix unique avec son libellé (.seg du jeu web) ; options = [[valeur, texte], ...].
func _seg(text: String, options: Array, current: Variant, cb: Callable) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.33), UiTheme.LINE, 1, 12, Vector4(12, 4, 6, 4)))
	p.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	if text != "":
		var l := UiTheme.label(text, 16)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(l)
		var gap := Control.new()
		gap.custom_minimum_size = Vector2(4, 0)
		h.add_child(gap)
	for o in options:
		var val: Variant = o[0]
		h.add_child(UiTheme.seg_button(o[1], func() -> void: cb.call(val), val == current))
	# Écran étroit (téléphone) : #arena du jeu web a flex-wrap:wrap ; ici tous les groupes passent à la ligne.
	if UiTheme.narrow or h.get_combined_minimum_size().x + 18.0 > _col.custom_minimum_size.x:
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", 6)
		f.add_theme_constant_override("v_separation", 6)
		for c in h.get_children():
			h.remove_child(c)
			f.add_child(c)
		h.free()
		p.size_flags_horizontal = Control.SIZE_FILL
		p.add_child(f)
		return p
	p.add_child(h)
	return p


## Compteur − / + (.step du jeu web). wrap : passe de la borne haute à la basse (numéro).
func _stepper(text: String, val: int, lo: int, hi: int, cb: Callable, wrap := false) -> PanelContainer:
	var p := PanelContainer.new()
	if text != "":
		p.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.33), UiTheme.LINE, 1, 12, Vector4(12, 4, 6, 4)))
	else:
		p.add_theme_stylebox_override("panel", StyleBoxEmpty.new())      # .cust .step : sans cadre
	p.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	if text != "":
		h.add_child(UiTheme.label(text, 16))
	var mk := func(s: String, nv: int) -> Button:
		var b := UiTheme.button(s, func() -> void: cb.call(nv), 24, 44)
		b.custom_minimum_size.x = 44
		b.add_theme_font_override("font", UiTheme.barlow())
		return b
	h.add_child(mk.call("−", (hi if val <= lo else val - 1) if wrap else maxi(lo, val - 1)))
	var l := UiTheme.label(str(val), 24, UiTheme.INK, UiTheme.anton())
	l.custom_minimum_size = Vector2(30, 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h.add_child(l)
	h.add_child(mk.call("+", (lo if val >= hi else val + 1) if wrap else mini(hi, val + 1)))
	for c in h.get_children():
		(c as Control).size_flags_vertical = Control.SIZE_SHRINK_CENTER
	p.add_child(h)
	return p


## Boîte des réglages du garage et du pilote (.cust du jeu web).
func _cust_box() -> VBoxContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.47), UiTheme.LINE, 1, 14, Vector4(14, 12, 14, 12)))
	p.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	p.custom_minimum_size.x = minf(540.0, _col.custom_minimum_size.x)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 9)
	p.add_child(v)
	_content.add_child(p)
	return v


# ---------------------------------------------------------------- accueil

func _home() -> void:
	_content.add_child(_wrap(UiTheme.label("Destruction derby · le dernier véhicule encore capable de rouler gagne", 18, UiTheme.SOFT)))
	var nav := VBoxContainer.new()
	nav.add_theme_constant_override("separation", 10)
	nav.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	nav.custom_minimum_size.x = minf(660.0, _col.custom_minimum_size.x)
	nav.add_child(UiTheme.cta("Jouer", func() -> void: go("play"), 36, 76))
	var grid := GridContainer.new()
	grid.columns = 1 if _vw() <= 560.0 else 2   # @media (max-width:560px){.home{grid-template-columns:1fr}}
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	for e in [["Garage", "Peinture, kits et boutique", "garage"], ["Pilote", "Ton personnage et tes points", "pilot"],
			["Multijoueur", "Téléphones et PC ensemble, avec ou sans bots", "mp"], ["Paramètres", "Difficulté, jour / nuit, sons", "set"]]:
		var target: String = e[2]
		var b := _tap(Color("2e2318"), Color("1d1610"), UiTheme.LINE, 2, 12, Vector4(14, 12, 14, 12))
		b.custom_minimum_size = Vector2(0, 76)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void: go(target))
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 3)
		v.add_child(UiTheme.label(e[0], 25, UiTheme.INK, UiTheme.anton_lh(25)))
		v.add_child(_wrap(UiTheme.label(e[1], 14, UiTheme.DIM)))
		b.add_child(_ignore(v))
		grid.add_child(b)
	nav.add_child(grid)
	_content.add_child(nav)
	if OS.get_name() != "Android" and OS.get_name() != "iOS" and not OS.has_feature("web"):
		# Pas de bouton Quitter dans le jeu web (onglet du navigateur) : ajouté pour l'ordinateur.
		var q := UiTheme.back("Quitter le jeu", func() -> void: quit_game.emit())
		q.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		_content.add_child(q)


# ---------------------------------------------------------------- jouer

func _set_pref(k: String, v: Variant, rebuild := false) -> void:
	SaveGame.set_pref(k, v)
	render()
	if rebuild:
		showroom_changed.emit()


func _play() -> void:
	_bar("Jouer")
	var md := mode()
	var modes := HBoxContainer.new()
	modes.add_theme_constant_override("separation", 8)
	for m in MODES:
		var id: String = m[0]
		var on := id == md
		var top := Color(0, 0, 0, 0.33)
		var bot := top
		var bc := UiTheme.LINE
		if on:
			bc = mode_color(id)
			top = {"fury": Color("5a1a0e"), "nawak": Color("5a0e3a")}.get(id, Color("3a2410"))
			bot = {"fury": Color("2a0d06"), "nawak": Color("2a0620")}.get(id, Color("3a2410"))
		var b := _tap(top, bot, bc, 2, 10, Vector4(10, 4, 10, 4))
		b.custom_minimum_size = Vector2(0, 46)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void:
			if id != mode():
				_set_pref("mode", id, true))
		var col := UiTheme.INK if on else UiTheme.DIM
		var v := VBoxContainer.new()
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.add_theme_constant_override("separation", 0)
		v.add_child(UiTheme.label(m[1], 20, col, UiTheme.anton_lh(20)))
		v.add_child(_wrap(UiTheme.label(m[2], 13, col)))
		b.add_child(_ignore(v))
		modes.add_child(b)
	_content.add_child(modes)

	var cur_ar := int(SaveGame.pref("arena"))
	var ars: Array = []
	for i in Arena.TITLES.size():
		ars.append([i, Arena.TITLES[i]])
	_content.add_child(_seg("Arène", ars, cur_ar, func(k: Variant) -> void:
		if int(k) == cur_ar:
			return
		SaveGame.set_pref("arena", int(k))
		SaveGame.set_pref("opponents", clampi(int(SaveGame.pref("opponents")), 3, max_opponents()))
		reload_with.emit("Changement d'arène", Arena.TITLES[int(k)])))

	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 8)
	for c in CATS:
		var cid: String = c[0]
		var list: Array = c[2]
		var b := UiTheme.button(c[1], func() -> void:
			_cat = cid
			if not list.has(vehicle()):
				SaveGame.set_pref("vehicle", list[0])
			render(), 19, 46)
		b.toggle_mode = true
		b.button_pressed = cid == _cat
		b.add_theme_font_override("font", UiTheme.anton_lh(19))
		UiTheme.style_toggle(b, UiTheme.box(Color(0, 0, 0, 0.33), UiTheme.LINE, 2, 10),
			UiTheme.box(Color("3a2410"), UiTheme.ORG, 2, 10), UiTheme.DIM, UiTheme.INK)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tabs.add_child(b)
	_content.add_child(tabs)

	var cards := GridContainer.new()
	cards.columns = 4 if _col.custom_minimum_size.x > 700.0 else 2
	cards.add_theme_constant_override("h_separation", 10)
	cards.add_theme_constant_override("v_separation", 10)
	for c in CATS:
		if c[0] != _cat:
			continue
		for id in c[2]:
			cards.add_child(_card(id))
	_content.add_child(cards)

	var bottom := HFlowContainer.new()
	bottom.add_theme_constant_override("h_separation", 10)
	bottom.add_theme_constant_override("v_separation", 10)
	var opp := clampi(int(SaveGame.pref("opponents")), 3, max_opponents())
	bottom.add_child(_stepper("Adversaires", opp, 3, max_opponents(), func(v: int) -> void: _set_pref("opponents", v)))
	var go_b := UiTheme.cta("Entrer dans l'arène", func() -> void: start.emit(), 24, 54)
	go_b.custom_minimum_size.x = 200
	go_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(go_b)
	_content.add_child(bottom)


## Carte d'un véhicule (.card du jeu web) : silhouette, nom, description, transmission, notes.
func _card(id: String) -> Tap:
	var t: Dictionary = VehicleTypes.TYPES[id]
	var on := id == vehicle()
	var b := _tap(Color("2e2318"), Color("1d1610"), UiTheme.ORG if on else UiTheme.LINE, 2, 12, Vector4(11, 10, 11, 12))
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if on:
		b.ring = Color("ff6a1338")
		b.shadow_dy = 8.0
		b.shadow_blur = 20.0
		b.shadow_col = Color(0, 0, 0, 0.6)
	b.pressed.connect(func() -> void:
		if id != vehicle():
			_set_pref("vehicle", id))
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	var sil := SilView.new()
	sil.id = id
	sil.color = UiTheme.ORG if on else Color("8f7a5c")
	sil.custom_minimum_size = Vector2(0, 40)
	v.add_child(sil)
	_vgap(v, 4)
	var n := UiTheme.label(t["name"], 22, UiTheme.INK, UiTheme.anton_lh(22, 1.05))
	v.add_child(n)
	v.add_child(_wrap(UiTheme.label(t["desc"], 14, UiTheme.DIM)))
	_vgap(v, 6)
	var drv := PanelContainer.new()
	drv.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.4), Color("6b5636"), 1, 10, Vector4(8, 2, 8, 2)))
	var rt := RichTextLabel.new()
	rt.bbcode_enabled = true
	rt.fit_content = true
	rt.scroll_active = false
	rt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	rt.add_theme_font_override("normal_font", UiTheme.barlow_bold())
	rt.add_theme_font_override("bold_font", UiTheme.barlow_bold())
	rt.add_theme_font_size_override("normal_font_size", 13)
	rt.add_theme_font_size_override("bold_font_size", 13)
	rt.add_theme_color_override("default_color", Color("e8d6b2"))
	var dn: String = "6x6" if t["drive"] == "awd" and t.get("tandem", false) else VehicleTypes.DRV[t["drive"]]["n"]
	# .drv b hérite de .card b : Anton 22 orange, en capitales.
	rt.text = "[font=res://assets/fonts/Anton-Regular.ttf][font_size=22][color=#ff6a13]%s[/color][/font_size][/font] · %s" % [dn.to_upper(), Shop.DRIVE_HINT[t["drive"]]]
	drv.add_child(rt)
	v.add_child(drv)
	_vgap(v, 7)
	var st := GridContainer.new()
	st.columns = 2
	st.add_theme_constant_override("h_separation", 8)
	st.add_theme_constant_override("v_separation", 3)
	for k in Shop.STATS[id]:
		var l := UiTheme.label(k, 13, Color("cdbd9f"))
		l.add_theme_constant_override("line_spacing", -3)
		st.add_child(l)
		var bar := StatBar.new()
		bar.value = Shop.STATS[id][k]
		st.add_child(bar)
	v.add_child(st)
	b.add_child(_ignore(v))
	return b


static func _vgap(v: Control, h: float) -> void:
	var g := Control.new()
	g.custom_minimum_size = Vector2(0, h)
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(g)


# ---------------------------------------------------------------- multijoueur

var _ip_edit: LineEdit


func _mp() -> void:
	_bar("Multijoueur")
	if not Net.online() and not Net.connecting():
		_content.add_child(_wrap(UiTheme.label("Jouez à plusieurs sur le même réseau (box, wifi). Un joueur héberge, "
			+ "les autres entrent son adresse IP. Chacun choisit son véhicule dans Jouer et son look au Garage.", 18, UiTheme.SOFT)))
		var h := UiTheme.cta("Héberger une partie", func() -> void: Net.host(), 24, 54)
		h.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		h.custom_minimum_size.x = 300
		_content.add_child(h)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		_ip_edit = LineEdit.new()
		_ip_edit.placeholder_text = "Adresse IP de l'hôte (ex. 192.168.1.20)"
		_ip_edit.text = str(SaveGame.pref("mpip"))
		_ip_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_ip_edit.custom_minimum_size = Vector2(0, 46)
		WebText.attach(_ip_edit)
		var do_join := func(_t := "") -> void:
			SaveGame.set_pref("mpip", _ip_edit.text.strip_edges())
			Net.join(_ip_edit.text)
		_ip_edit.text_submitted.connect(do_join)
		row.add_child(_ip_edit)
		row.add_child(UiTheme.sec("Rejoindre", do_join))
		_content.add_child(row)
		if Net.status != "":
			_content.add_child(_wrap(UiTheme.label(Net.status, 17, Color("ffb27a"))))
		_content.add_child(_wrap(UiTheme.label("Si ça ne se connecte pas : autorise « Destruction Fury » (ou Godot) dans le pare-feu "
			+ "de l'ordinateur qui héberge, Windows ou macOS (port UDP %d). Par Internet, l'hôte doit ouvrir ce port sur sa box." % Net.PORT, 15, UiTheme.DIM)))
		return
	if Net.connecting():
		_content.add_child(UiTheme.label(Net.status, 18, UiTheme.SOFT))
		var cb := UiTheme.back("Annuler", func() -> void: Net.leave())
		cb.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		_content.add_child(cb)
		return
	var host := Net.is_host()
	var c: Dictionary = Net.cfg
	var mdn := {"classic": "Classique", "fury": "Fury", "nawak": "Nawak"}
	var n := Net.players.size()
	var st := "En attente d'autres joueurs… (tu peux aussi jouer seul contre les bots)" if n <= 1 else \
		"%d joueurs connectés · arène %s · mode %s" % [n, Arena.TITLES[int(c.get("ar", 0))], mdn.get(c.get("md", ""), "?")]
	_content.add_child(_wrap(UiTheme.label(st, 18, UiTheme.SOFT)))
	if host:
		var ips := Net.local_ips()
		_content.add_child(_wrap(UiTheme.label("Ton adresse IP à donner aux autres : %s" % (", ".join(ips) if not ips.is_empty() else "introuvable"), 18, UiTheme.ORG)))
	elif Net.status != "":
		_content.add_child(_wrap(UiTheme.label(Net.status, 17, UiTheme.SOFT)))
	# Joueurs du salon (.mplist du jeu web).
	var ids: Array = Net.players.keys()
	ids.sort()
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 6)
	list.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	list.custom_minimum_size.x = minf(620.0, _col.custom_minimum_size.x)
	for id in ids:
		var p: Dictionary = Net.players[id]
		var me := int(id) == Net.my_id()
		var pan := PanelContainer.new()
		pan.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.47), UiTheme.ORG if me else UiTheme.LINE, 1, 10, Vector4(12, 8, 12, 8)))
		var r := HBoxContainer.new()
		r.add_theme_constant_override("separation", 10)
		var dot := Dot.new()
		dot.color = Shop.color(int(p.get("hc", 0xff6a13)))
		r.add_child(dot)
		var nm := UiTheme.label(str(p.get("n", "Pilote")).left(14) + (" (toi)" if me else ""), 20, UiTheme.INK, UiTheme.anton_lh(20))
		r.add_child(nm)
		var ty: String = p.get("ty", "x4")
		var tn: String = VehicleTypes.TYPES[ty]["name"] if VehicleTypes.TYPES.has(ty) else "?"
		r.add_child(UiTheme.label("%s · %s" % [tn, Arena.TITLES[int(c.get("ar", SaveGame.pref("arena")))]], 15, UiTheme.DIM))
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		r.add_child(sp)
		# État (.mpr em du jeu web) : « Prêt » en vert, sinon « En attente ».
		var rd := bool(p.get("rd", false))
		r.add_child(UiTheme.label(("Prêt" if rd else "En attente") + (" · hôte" if int(id) == 1 else ""), 16,
			Color("8fd16a") if rd else UiTheme.DIM, UiTheme.barlow_bold()))
		for x in r.get_children():
			(x as Control).size_flags_vertical = Control.SIZE_SHRINK_CENTER
		pan.add_child(r)
		list.add_child(pan)
	_content.add_child(list)
	if host:
		var md := []
		for m in MODES:
			md.append([m[0], m[1]])
		_content.add_child(_seg("Mode", md, mode(), func(v: Variant) -> void:
			SaveGame.set_pref("mode", v)
			Net.send_info()
			render()))
		var ars: Array = []
		for i in Arena.TITLES.size():
			ars.append([i, Arena.TITLES[i]])
		_content.add_child(_seg("Arène", ars, int(SaveGame.pref("arena")), func(v: Variant) -> void:
			SaveGame.set_pref("arena", int(v))
			Net.send_info()
			render()))
	var bottom := HFlowContainer.new()
	bottom.add_theme_constant_override("h_separation", 10)
	bottom.add_theme_constant_override("v_separation", 10)
	if host:
		var maxb := Net.max_cars(int(SaveGame.pref("arena"))) - 1
		bottom.add_child(_stepper("Bots", clampi(int(SaveGame.pref("mpbots")), 0, maxb), 0, maxb, func(v: int) -> void:
			SaveGame.set_pref("mpbots", v)
			Net.send_info()
			render()))
	bottom.add_child(UiTheme.sec("Prêt ✓" if Net.lobby_ready else "Prêt", func() -> void: Net.toggle_ready()))
	if host:
		var go_b := UiTheme.cta("Lancer la partie", func() -> void: Net.start_game(), 24, 54)
		go_b.custom_minimum_size.x = 200
		go_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bottom.add_child(go_b)
	else:
		bottom.add_child(UiTheme.label("En attente du lancement par l'hôte…", 18, Color("ffb27a")))
	bottom.add_child(UiTheme.sec("Quitter le salon", func() -> void: Net.leave()))
	_content.add_child(bottom)
	var tip := _wrap(UiTheme.label("Chacun choisit son véhicule dans Jouer et son look au Garage. Celui qui héberge impose le mode, "
		+ "l'arène et le nombre de bots. Jusqu'à %d véhicules au total." % Net.max_cars(int(SaveGame.pref("arena"))), 15, UiTheme.DIM))
	tip.custom_minimum_size.x = minf(560.0, _col.custom_minimum_size.x)
	tip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_content.add_child(tip)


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
	_bar("Garage", "★ %d points" % SaveGame.points())
	var md := mode()
	var fury := md == "fury"
	var c := SaveGame.cust(md)
	var ms: Array = []
	for m in MODES:
		ms.append([m[0], m[1]])
	_content.add_child(_seg("Mode", ms, md, func(v: Variant) -> void:
		if v != mode():
			_set_pref("mode", v, true)))

	var vf := UiTheme.flow()
	for id in GARAGE:
		var vid: String = id
		vf.add_child(UiTheme.chip(VehicleTypes.TYPES[id]["name"], func() -> void:
			_cat = VehicleTypes.TYPES[vid]["cat"]
			_pending = {}
			_set_pref("vehicle", vid, true), id == vehicle(), false, 36))
	_content.add_child(vf)

	var box := _cust_box()
	# Carrosserie : couleurs gratuites puis peintures premium.
	var body := UiTheme.flow(7)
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
	UiTheme.row(box, "Carrosserie", body)

	var lv := UiTheme.flow()
	var key := "w" if fury else "t"
	for l in Shop.LIVERIES[md]:
		var v: int = l[0]
		lv.add_child(UiTheme.chip(l[1], func() -> void: _cust(key, v), v == int(c[key]), false, 36))
	UiTheme.row(box, "Peinture de guerre" if fury else "Décoration", lv)

	var c2 := UiTheme.flow(7)
	for col in Shop.DECO:
		var cv: int = col
		c2.add_child(UiTheme.swatch(Shop.color(cv), cv == c["c2"], false, func() -> void: _cust("c2", cv)))
	UiTheme.row(box, "Couleur déco", c2)
	if not fury:
		var c3 := UiTheme.flow(7)
		for col in Shop.DECO:
			var cv: int = col
			c3.add_child(UiTheme.swatch(Shop.color(cv), cv == c["c3"], false, func() -> void: _cust("c3", cv)))
		UiTheme.row(box, "Liseré", c3)
	var num := _stepper("", int(c["num"]), 1, 99, func(v: int) -> void: _cust("num", v), true)
	UiTheme.row(box, "Numéro", num)
	num.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN

	var kits := UiTheme.flow()
	var kit: Array = c["kit"]
	for it in Shop.ITEMS["fury" if fury else "classic"]:
		var id: String = it["id"]
		var owned := SaveGame.owns(id)
		kits.add_child(UiTheme.chip(("" if owned else "🔒 ") + it["n"] + ("" if owned else " · %d" % int(it["p"])), func() -> void:
			if not owned:
				_ask_buy(id, it["n"], it["p"], func() -> void: _toggle_kit(id, true))
			else:
				_toggle_kit(id, false), owned and kit.has(id), not owned, 36))
	UiTheme.row(box, "Équipements", kits)

	if not fury:
		var sk := UiTheme.flow()
		var cur: String = c.get("sk", "")
		sk.add_child(UiTheme.chip("Aucun", func() -> void: _cust("sk", ""), cur == "", false, 36))
		var vcat: String = VehicleTypes.TYPES[vehicle()]["cat"]
		for s in Shop.SKINS:
			if s.has("cat") and s["cat"] != vcat:
				continue
			var id: String = s["id"]
			var owned := SaveGame.owns("sk:" + id)
			sk.add_child(UiTheme.chip(("" if owned else "🔒 ") + s["n"] + ("" if owned else " · %d" % int(s["p"])), func() -> void:
				if owned:
					_cust("sk", id)
				else:
					_ask_buy("sk:" + id, "Skin " + s["n"], s["p"], func() -> void: _cust("sk", id)), cur == id and owned, not owned, 36))
		UiTheme.row(box, "Skins", sk)

	if not _pending.is_empty():
		var pan := PanelContainer.new()
		pan.add_theme_stylebox_override("panel", UiTheme.box(Color("2a1a0c"), UiTheme.ORG, 2, 12, Vector4(12, 10, 12, 10)))
		pan.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		pan.custom_minimum_size.x = minf(540.0, _col.custom_minimum_size.x)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 12)
		var price: int = _pending["p"]
		var ok := SaveGame.points() >= price
		var l := _wrap(UiTheme.label("%s · %d points%s" % [_pending["n"], price, "" if ok else " (il t'en manque %d)" % (price - SaveGame.points())], 17))
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(l)
		var buy := UiTheme.cta("Acheter", func() -> void:
			var p := _pending
			if SaveGame.buy(p["id"], p["p"]):
				_pending = {}
				(p["apply"] as Callable).call(), 20, 46)
		buy.custom_minimum_size.x = 140
		buy.disabled = not ok
		h.add_child(buy)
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
	var box := _cust_box()
	_pilot_edit = LineEdit.new()
	_pilot_edit.max_length = 14
	_pilot_edit.placeholder_text = "Ton nom de pilote"
	_pilot_edit.text = p["name"]
	_pilot_edit.custom_minimum_size = Vector2(0, 46)
	_pilot_edit.text_submitted.connect(func(_t: String) -> void: _save_pilot())
	UiTheme.row(box, "Pseudo", _pilot_edit)
	WebText.attach(_pilot_edit)
	if first and _pilot_edit.focus_mode != Control.FOCUS_NONE:
		_pilot_edit.grab_focus.call_deferred()
	_hel = UiTheme.flow(7)
	_fill_helmets()
	UiTheme.row(box, "Casque", _hel)

	var objs := 0
	for id in p["owned"]:
		if not String(id).begins_with("col:"):
			objs += 1
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 8)
	for e in [["Points", str(int(p["pts"]))], ["Victoires", str(SaveGame.wins())], ["Objets", str(objs)]]:
		var pan := PanelContainer.new()
		pan.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.4), Color(0, 0, 0, 0), 0, 10, Vector4(10, 8, 10, 8)))
		pan.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 0)
		v.add_child(UiTheme.label(e[0], 13, UiTheme.DIM))
		v.add_child(UiTheme.label(e[1], 24, UiTheme.INK, UiTheme.anton()))
		pan.add_child(v)
		grid.add_child(pan)
	box.add_child(grid)
	_pilot_msg = UiTheme.label("", 16, Color("ffb27a"))
	_pilot_msg.custom_minimum_size = Vector2(0, 22)
	_content.add_child(_pilot_msg)
	var save := UiTheme.cta("Enregistrer", _save_pilot, 24, 54)
	_content.add_child(save)


## Pastilles des casques (redessinées seules : garde le pseudo en cours de saisie).
func _fill_helmets() -> void:
	for c in _hel.get_children():
		_hel.remove_child(c)
		c.queue_free()
	for col in Shop.HELMETS:
		var cv: int = col
		_hel.add_child(UiTheme.swatch(Shop.color(cv), cv == _pilot_col, false, func() -> void:
			_pilot_col = cv
			_fill_helmets.call_deferred()))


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
	_content.add_child(_seg("Difficulté", DIFFS, SaveGame.pref("difficulty"), func(v: Variant) -> void: _set_pref("difficulty", v)))
	var qn: Array = []
	for i in Quality.NAMES.size():
		qn.append([i, Quality.NAMES[i]])
	var qseg := _seg("Qualité", qn, Quality.preset_index(), func(v: Variant) -> void:
		Quality.use_preset(int(v))
		if Quality.level() != _ql:
			_reload_quality()
			return
		_q_sync()
		quality_changed.emit())
	_content.add_child(qseg)
	_q_preset_btns.clear()
	for b in qseg.find_children("*", "Button", true, false):
		_q_preset_btns.append(b as Button)

	# Curseurs (.qsb du jeu web).
	var qp := PanelContainer.new()
	qp.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.33), UiTheme.LINE, 1, 12, Vector4(14, 10, 14, 12)))
	qp.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	qp.custom_minimum_size.x = minf(560.0, _col.custom_minimum_size.x)
	var qv := VBoxContainer.new()
	qv.add_theme_constant_override("separation", 0)
	qp.add_child(qv)
	_q_sliders.clear()
	_q_values.clear()
	for sd in Quality.SLIDERS:
		var k: String = sd[0]
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 12)
		h.custom_minimum_size = Vector2(0, 40)
		var name: String = "Matériaux ↻" if k == "mat" else String(sd[1])
		var lab := UiTheme.label(name, 16)
		lab.custom_minimum_size = Vector2(118 if UiTheme.narrow else 134, 0)
		lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(lab)
		var sl := HSlider.new()
		sl.min_value = sd[2]
		sl.max_value = sd[3]
		sl.step = sd[4]
		sl.value = Quality.value(k)
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sl.custom_minimum_size = Vector2(0, 32)
		sl.focus_mode = Control.FOCUS_NONE
		h.add_child(sl)
		var val := UiTheme.label("", 17, UiTheme.INK, UiTheme.barlow_bold())
		val.custom_minimum_size = Vector2(74 if UiTheme.narrow else 86, 0)
		val.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		val.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(val)
		sl.value_changed.connect(func(v: float) -> void:
			if int(v) == Quality.value(k):
				return
			Quality.set_value(k, int(v))
			_q_sync()
			if k != "mat":       # les matériaux attendent « Appliquer ↻ » (rechargement)
				quality_changed.emit())
		qv.add_child(h)
		_q_sliders[k] = sl
		_q_values[k] = val
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 10)
	_q_note = _wrap(UiTheme.label("", 14, UiTheme.DIM))
	_q_note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_q_note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	foot.add_child(_q_note)
	_q_apply = UiTheme.cta("Appliquer ↻", _reload_quality, 19, 44)
	_q_apply.add_theme_stylebox_override("normal", _q_flat(_q_apply.get_theme_stylebox("normal")))
	_q_apply.add_theme_stylebox_override("hover", _q_flat(_q_apply.get_theme_stylebox("hover")))
	_q_apply.add_theme_stylebox_override("pressed", _q_flat(_q_apply.get_theme_stylebox("pressed")))
	foot.add_child(_q_apply)
	_vgap(qv, 4)
	qv.add_child(foot)
	_content.add_child(qp)
	_q_sync()

	if _ql >= 2:      # #wxRow : seulement en qualité High et xHigh, comme le jeu web
		var wx: String = SaveGame.pref("weather")
		_content.add_child(_seg("Météo", WX, wx if wx != "cloudy" else "auto", func(v: Variant) -> void:
			SaveGame.set_pref("weather", v)
			weather_changed.emit()
			render()))

	var row := HFlowContainer.new()
	row.add_theme_constant_override("h_separation", 10)
	row.add_theme_constant_override("v_separation", 10)
	var night: bool = SaveGame.pref("night")
	row.add_child(UiTheme.sec("☾ Nuit" if night else "☀ Jour", func() -> void:
		SaveGame.set_pref("night", not night)
		night_changed.emit()))
	row.add_child(UiTheme.sec("Musique : " + ("oui" if SaveGame.pref("music") else "non"), func() -> void: Controls.toggle_music()))
	row.add_child(UiTheme.sec("Sons : " + ("oui" if SaveGame.pref("sounds") else "non"), func() -> void:
		var on := not bool(SaveGame.pref("sounds"))
		SaveGame.set_pref("sounds", on)
		Sound.set_sounds(on)
		render()))
	_content.add_child(row)
	var tip := _wrap(UiTheme.label(TIP, 15, UiTheme.DIM))
	tip.custom_minimum_size.x = minf(600.0, _col.custom_minimum_size.x)
	tip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_content.add_child(tip)


static func _q_flat(s: StyleBox) -> StyleBox:
	var f := s.duplicate() as StyleBoxFlat
	if f:
		f.shadow_size = 0
		f.shadow_color = Color(0, 0, 0, 0)
		return f
	return s


## Matériaux changés : le jeu est rechargé (écran « Changement de qualité »).
func _reload_quality() -> void:
	start_screen = "set"
	reload_with.emit("Changement de qualité", Quality.NAMES[Quality.level()])


## Met à jour les curseurs, le préréglage choisi et la note après un changement de qualité.
func _q_sync() -> void:
	var pi := Quality.preset_index()
	for i in _q_preset_btns.size():
		_q_preset_btns[i].set_pressed_no_signal(i == pi)
	for k in _q_sliders:
		var v := Quality.value(k)
		(_q_sliders[k] as HSlider).set_value_no_signal(v)
		(_q_values[k] as Label).text = Quality.text(k, v)
	var mat_wait := Quality.level() != _ql
	if _q_note:
		_q_note.text = ("Réglages perso" if pi < 0 else "Préréglage " + Quality.NAMES[pi]) \
			+ (" · matériaux au rechargement" if mat_wait else "") + " · * au prochain match"
	if _q_apply:
		_q_apply.visible = mat_wait


# ---------------------------------------------------------------- défilement au doigt

const DRAG_DEADZONE := 10.0      # px : en dessous, le geste reste un appui (un clic)
const FLING_DECAY := 3.0         # 1/s : l'élan laissé par le doigt s'éteint en à peu près une seconde
var _td := -1                    # doigt posé sur le menu (index), -1 : aucun
var _td_from := Vector2.ZERO     # où il s'est posé
var _td_on := false              # la page suit le doigt
var _td_horiz := false           # geste plutôt horizontal (curseur de réglage) : la page reste en place
var _td_pos := 0.0               # défilement suivi au pixel près (scroll_vertical est entier)
var _td_v := 0.0                 # vitesse du doigt (px/s, vers le bas = page qui descend), lissée
var _td_t := 0                   # date du dernier déplacement (µs)
var _fling := 0.0                # élan après le geste (px/s)


## Glisser le doigt n'importe où fait défiler la page, comme sur une page web : plus besoin de la barre de droite.
## Les boutons et cartes touchés au départ abandonnent leur appui dès que la page bouge.
func _input(event: InputEvent) -> void:
	if not (event is InputEventScreenTouch or event is InputEventScreenDrag) or not is_visible_in_tree():
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			if _td != -1 or not _over_scroll(t.position):
				return
			_td = t.index
			_td_from = t.position
			_td_on = false
			_td_horiz = false
			_td_v = 0.0
			_td_t = Time.get_ticks_usec()
			_td_pos = float(_scroll.scroll_vertical)
			if _fling != 0.0:        # un doigt posé arrête la page lancée : ce n'est pas un clic
				_fling = 0.0
				Tap.guard_until = Time.get_ticks_msec() + 300
				_page_moves()
		elif t.index == _td:
			_td = -1
			if _td_on and (Time.get_ticks_usec() - _td_t) < 80000 and absf(_td_v) > 150.0:
				_fling = clampf(_td_v, -4000.0, 4000.0)
			_td_on = false
		return
	var d := event as InputEventScreenDrag
	if d.index != _td or _td_horiz:
		return
	if not _td_on:
		var m := d.position - _td_from
		if absf(m.x) > DRAG_DEADZONE and absf(m.x) > absf(m.y):
			_td_horiz = true
			return
		if absf(m.y) <= DRAG_DEADZONE:
			return
		_td_on = true
		_td_pos = float(_scroll.scroll_vertical)
		_page_moves()
	get_viewport().set_input_as_handled()
	var now := Time.get_ticks_usec()
	var dt := maxf((now - _td_t) / 1000000.0, 0.004)
	_td_t = now
	_td_v = lerpf(_td_v, -d.relative.y / dt, clampf(dt / 0.06, 0.0, 1.0))
	_scroll_by(-d.relative.y)


## La page se met à bouger : les appuis en cours (cartes, boutons) ne sont plus des clics.
func _page_moves() -> void:
	Tap.drag_gen += 1
	_scroll.propagate_notification(Control.NOTIFICATION_SCROLL_BEGIN)


func _over_scroll(p: Vector2) -> bool:
	var local := _scroll.get_global_transform_with_canvas().affine_inverse() * p
	return Rect2(Vector2.ZERO, _scroll.size).has_point(local)


## Fait défiler de dy pixels ; renvoie false si la page est arrivée en haut ou en bas.
func _scroll_by(dy: float) -> bool:
	var bar := _scroll.get_v_scroll_bar()
	var hi := maxf(0.0, bar.max_value - bar.page)
	_td_pos = clampf(_td_pos + dy, 0.0, hi)
	_scroll.scroll_vertical = roundi(_td_pos)
	return _td_pos > 0.0 and _td_pos < hi


func _process(delta: float) -> void:
	if _fling == 0.0:
		return
	if not _scroll_by(_fling * delta):
		_fling = 0.0
		return
	_fling *= exp(-FLING_DECAY * delta)
	if absf(_fling) < 30.0:
		_fling = 0.0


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


# ---------------------------------------------------------------- petits dessins

## Boîte cliquable à fond dégradé (UiBox) ; anneau orange autour quand choisie (.card.on).
class Tap extends UiBox:
	signal pressed
	## Augmente chaque fois qu'un glissement du doigt fait défiler la page : l'appui en cours n'est alors plus un clic.
	static var drag_gen := 0
	static var guard_until := 0      # ms : juste après l'arrêt d'une page lancée, un appui n'est pas un clic
	var ring := Color(0, 0, 0, 0)
	var _gen := -1

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		focus_mode = Control.FOCUS_ALL

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			if e.is_pressed():
				_gen = drag_gen
			elif _gen == drag_gen and Time.get_ticks_msec() >= guard_until \
					and Rect2(Vector2.ZERO, size).has_point((e as InputEventMouseButton).position):
				_gen = -1
				accept_event()
				pressed.emit()
		elif e.is_action_pressed("ui_accept"):
			accept_event()
			pressed.emit()

	func _draw() -> void:
		if ring.a > 0.0:
			draw_colored_polygon(UiBox.outline(Rect2(Vector2.ZERO, size).grow(3.0), radius + 3.0), ring)
		super._draw()
		if has_focus():
			var o := UiBox.outline(Rect2(Vector2.ZERO, size).grow(5.0), radius + 5.0)
			o.append(o[0])
			draw_polyline(o, UiTheme.ORG, 3.0, true)

	func _notification(what: int) -> void:
		if what == NOTIFICATION_FOCUS_ENTER or what == NOTIFICATION_FOCUS_EXIT:
			queue_redraw()


## Barre d'une note de véhicule (.st i / em du jeu web) : piste sombre, remplissage dégradé.
class StatBar extends Control:
	var value := 0.5

	func _init() -> void:
		custom_minimum_size = Vector2(0, 6)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var r := Rect2(0, (size.y - 6.0) * 0.5, size.x, 6.0)
		var track := UiBox.outline(r, 3.0)
		draw_colored_polygon(track, Color(0, 0, 0, 0.47))
		var w := r.size.x * clampf(value, 0.0, 1.0)
		if w < 1.0:
			return
		var fill := PackedVector2Array([r.position, Vector2(r.position.x + w, r.position.y),
			Vector2(r.position.x + w, r.end.y), Vector2(r.position.x, r.end.y)])
		for poly in Geometry2D.intersect_polygons(track, fill):
			var cols := PackedColorArray()
			for p in poly:
				cols.append(Color("b9933f").lerp(UiTheme.ORG, clampf(p.x / w, 0.0, 1.0)))
			draw_polygon(poly, cols)


## Casque du bouton du pilote (icône SVG du jeu web, 24 x 24 dessinée en 30 px).
class Helmet extends Control:
	var color := UiTheme.ORG

	func _init() -> void:
		custom_minimum_size = Vector2(30, 30)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	static func _arc(c: Vector2, r: float, a0: float, a1: float) -> PackedVector2Array:
		var pts := PackedVector2Array()
		for i in range(1, 11):
			var a := lerpf(a0, a1, i / 10.0)
			pts.append(c + Vector2(cos(a), sin(a)) * r)
		return pts

	func _draw() -> void:
		var s := size.x / 24.0
		# M12 2.5 a8.5 8.5 0 0 0 -8.5 8.5 v3.2 L5.6 17 H9 v-4.6 h9.6 V17 h-1.2 l2.1-2.8 V11 A8.5 8.5 0 0 0 12 2.5z
		var p := PackedVector2Array([Vector2(12, 2.5)])
		p.append_array(_arc(Vector2(12, 11), 8.5, -PI * 0.5, -PI))
		p.append_array([Vector2(3.5, 14.2), Vector2(5.6, 17), Vector2(9, 17), Vector2(9, 12.4), Vector2(18.6, 12.4),
			Vector2(18.6, 15.4), Vector2(19.5, 14.2), Vector2(19.5, 11)])  # (le petit retour h-1.2 croise le contour)
		p.append_array(_arc(Vector2(11.4, 11), 8.1, 0.0, -PI * 0.43))
		var xf := Transform2D(0.0, Vector2(s, s), 0.0, Vector2.ZERO)
		var shape := xf * p
		var visor := xf * PackedVector2Array([Vector2(5, 18.5), Vector2(19, 18.5), Vector2(19, 20.5), Vector2(5, 20.5)])
		# drop-shadow(0 1px 1px #000)
		var sh := Transform2D(0.0, Vector2(s, s), 0.0, Vector2(0, 1))
		draw_colored_polygon(sh * p, Color(0, 0, 0, 0.6))
		draw_colored_polygon(sh * PackedVector2Array([Vector2(5, 18.5), Vector2(19, 18.5), Vector2(19, 20.5), Vector2(5, 20.5)]), Color(0, 0, 0, 0.6))
		draw_colored_polygon(shape, color)
		draw_colored_polygon(visor, color)


## Pastille de couleur d'un joueur du salon (.mpr i).
class Dot extends Control:
	var color := UiTheme.ORG

	func _init() -> void:
		custom_minimum_size = Vector2(20, 20)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_circle(size * 0.5, 10.0, Color(0, 0, 0, 0.6), true, -1.0, true)
		draw_circle(size * 0.5, 8.0, color, true, -1.0, true)
