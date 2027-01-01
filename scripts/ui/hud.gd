class_name Hud
extends Control
## Interface pendant le match, reprise du #hud du jeu web (positions et tailles en px pour un
## écran de 1280 x 720) :
## - en haut à gauche : schéma des dégâts (44 x 74) et état du moteur « 100% moteur » ;
## - en haut au centre : « N/M en piste », temps · éliminations · points, météo, contact obligatoire ;
## - en haut à droite : boutons « Vue » et « II » (pause), et l'objet du mode Nawak ;
## - en bas au centre : compteur (km/h en Anton 40, rapport en orange, barre de régime) ;
## - fil de messages (4 pilules au plus, la plus récente en haut, fondu en 3,6 s) ;
## - gros texte au centre (Anton 110 px, ombres orange et noire, animation « pop » d'1 s) ;
## - aide clavier en bas à gauche (s'efface après 11 s), barre du spectateur ;
## - commandes tactiles (cachées quand on joue au clavier).

signal camera_pressed
signal pause_pressed
signal spec_next
signal spec_quit

## Objets du mode Nawak : [nom, emoji] (NWI du jeu web).
const ITEMS := {"fl": ["Lance-flammes", "🔥"], "gr": ["Grenade", "💣"], "pu": ["Flaque d'huile", "🛢️"],
	"tnt": ["Caisse TNT", "🧨"], "tb": ["Turbo", "⚡"], "rp": ["Réparation", "🔧"], "ms": ["Missile", "🚀"],
	"mt": ["Missile téléguidé", "🎯"], "sh": ["Bouclier", "🛡️"], "sw": ["Onde de choc", "🌀"], "zp": ["Foudre", "🌩️"],
	"jm": ["Super saut", "🦘"], "mg": ["Mitrailleuse", "🔫"]}
const WXI := {"clear": "☀ Soleil", "cloudy": "☁ Couvert", "rain": "🌧 Pluie", "storm": "⛈ Orage", "fog": "🌫 Brouillard"}
const KEYS := "[b]←→[/b] ou [b]Q D[/b] braquer · [b]↑[/b] ou [b]Z[/b] gaz · [b]↓[/b] ou [b]S[/b] frein, marche arrière · " \
	+ "[b]Espace[/b] frein à main · [b]C[/b] vue · [b]E[/b] objet (Nawak) · [b]M[/b] musique · [b]Échap[/b] pause"

var main: Main
var touch: TouchControls
var spectating := false
var results := false

var _dmg: DamageView
var _hp: Label
var _alive: Runs
var _sub: Label
var _wxi: Label
var _nohit: Label
var _thin: VBoxContainer         # Alaska : alerte glace fragile (compte à rebours de la voiture du joueur)
var _thin_bar: ColorRect
var _thin_fill: ColorRect
var _zm: VBoxContainer         # Pacific Fury : message et décompte de la zone militaire
var _zm_n: Label
var _tsu: Label                # Pacific Fury : compte à rebours du tsunami
var _spd: Speedo
var _itm: PanelContainer
var _itm_i: Label
var _itm_n: Label
var _itm_last := "-"
var _feed: VBoxContainer
var _big: Shout
var _big_t := 9.0
var _wait: Shout
var _keys: PanelContainer
var _keys_t := 0.0
var _spec: PanelContainer
var _spec_n: Label
var _hud_t := 0.0


func _init(p_main: Main) -> void:
	main = p_main
	theme = UiTheme.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	Phone.inset(self)               # encoche et barre d'accueil du téléphone
	var nawak := Main.game_mode == "nawak"
	# --- en haut à gauche : #tl
	var tl := HBoxContainer.new()
	tl.position = Vector2(12, 10)
	tl.add_theme_constant_override("separation", 8)
	tl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dmg = DamageView.new()
	_dmg.car = main.player
	_dmg.custom_minimum_size = Vector2(44, 74)
	tl.add_child(_dmg)
	var hv := VBoxContainer.new()
	hv.add_theme_constant_override("separation", 0)
	hv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hp = UiTheme.hud_label("100%", 24, UiTheme.anton_lh(24))
	_hp.add_theme_constant_override("line_spacing", -6)
	hv.add_child(_hp)
	hv.add_child(UiTheme.hud_label("moteur", 15, UiTheme.barlow_bold()))
	tl.add_child(hv)
	add_child(tl)

	# --- en haut au centre : #tc
	var tc := VBoxContainer.new()
	tc.set_anchors_preset(Control.PRESET_CENTER_TOP)
	tc.grow_horizontal = Control.GROW_DIRECTION_BOTH
	tc.offset_top = 8
	tc.add_theme_constant_override("separation", -2)
	tc.alignment = BoxContainer.ALIGNMENT_BEGIN
	tc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_alive = Runs.new()
	_alive.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	tc.add_child(_alive)
	_sub = UiTheme.hud_label("", 14, UiTheme.barlow(), Color("e5d6b8"))
	_wxi = UiTheme.hud_label("", 14, UiTheme.barlow_bold(), Color("dfe6f0"))
	_nohit = UiTheme.hud_label("", 16, UiTheme.barlow_bold(), Color("ffb27a"))
	_tsu = UiTheme.hud_label("", 18, UiTheme.barlow_bold(), Color("ffb27a"))
	for l in [_sub, _tsu, _wxi, _nohit]:
		(l as Label).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		tc.add_child(l)
	add_child(tc)
	_build_thin()
	_build_zone()

	# --- en haut à droite : #trb (Vue, II)
	var trb := HBoxContainer.new()
	trb.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	trb.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	trb.offset_right = -10
	trb.offset_top = 8
	trb.add_theme_constant_override("separation", 8)
	trb.add_child(_hud_button("Vue", camera_pressed.emit))
	trb.add_child(_hud_button("II", pause_pressed.emit))
	add_child(trb)

	# --- objet Nawak : #itm
	_itm = PanelContainer.new()
	_itm.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_itm.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_itm.offset_right = -12
	_itm.offset_top = 68
	_itm.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_itm.add_theme_stylebox_override("panel", UiTheme.box(UiTheme.DIMBG, Color(1, 1, 1, 0.19), 2, 12, Vector4(8, 6, 12, 6)))
	var ih := HBoxContainer.new()
	ih.add_theme_constant_override("separation", 8)
	_itm_i = UiTheme.hud_label("·", 30, UiTheme.barlow())
	_itm_i.custom_minimum_size = Vector2(36, 0)
	_itm_i.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_itm_i.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	ih.add_child(_itm_i)
	var iv := VBoxContainer.new()
	iv.add_theme_constant_override("separation", 0)
	iv.alignment = BoxContainer.ALIGNMENT_CENTER
	_itm_n = UiTheme.hud_label("Aucun objet", 20, UiTheme.anton())
	iv.add_child(_itm_n)
	iv.add_child(UiTheme.hud_label("E ou bouton Objet", 12, UiTheme.barlow(), Color("cdbd9f")))
	ih.add_child(iv)
	_itm.add_child(ih)
	_itm.visible = nawak
	add_child(_itm)

	# --- compteur : #spd
	_spd = Speedo.new()
	_spd.car = main.player
	add_child(_spd)

	# --- aide clavier : #keys
	_keys = PanelContainer.new()
	_keys.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_keys.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_keys.offset_left = 14
	_keys.offset_bottom = -14
	_keys.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_keys.add_theme_stylebox_override("panel", UiTheme.box(UiTheme.DIMBG, Color(0, 0, 0, 0), 0, 10, Vector4(10, 6, 10, 6)))
	var kt := RichTextLabel.new()
	kt.bbcode_enabled = true
	kt.fit_content = true
	kt.scroll_active = false
	kt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	kt.custom_minimum_size = Vector2(280, 0)
	kt.add_theme_font_override("normal_font", UiTheme.barlow())
	kt.add_theme_font_override("bold_font", UiTheme.barlow_bold())
	kt.add_theme_font_size_override("normal_font_size", 14)
	kt.add_theme_font_size_override("bold_font_size", 14)
	kt.add_theme_color_override("default_color", Color("e5d6b8"))
	kt.add_theme_constant_override("line_separation", 3)
	kt.text = KEYS.replace("[b]", "[b][color=#f3ead8]").replace("[/b]", "[/color][/b]")
	kt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_keys.add_child(kt)
	add_child(_keys)

	# --- commandes tactiles : #ctrl
	touch = TouchControls.new()
	touch.nawak = nawak
	add_child(touch)

	# --- fil de messages : #feed
	_feed = VBoxContainer.new()
	_feed.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_feed.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_feed.offset_left = -260
	_feed.offset_right = 260
	_feed.offset_top = 84
	_feed.add_theme_constant_override("separation", 4)
	_feed.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_feed)

	# --- gros texte : #big
	_big = Shout.make("", 110, UiTheme.INK, [[Vector2(4, 4), UiTheme.ORG], [Vector2(8, 8), Color(0, 0, 0, 0.67)]])
	_big.align = HORIZONTAL_ALIGNMENT_CENTER
	_big.modulate.a = 0.0
	add_child(_big)
	_wait = Shout.make("", 40, UiTheme.INK, [[Vector2(3, 3), UiTheme.ORG], [Vector2(6, 6), Color(0, 0, 0, 0.67)]])
	_wait.align = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_wait)

	# --- barre du spectateur : #spec
	_spec = PanelContainer.new()
	_spec.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_spec.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_spec.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_spec.offset_bottom = -14
	_spec.add_theme_stylebox_override("panel", UiTheme.box(UiTheme.DIMBG, Color(0, 0, 0, 0), 0, 12, Vector4(14, 6, 6, 6)))
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", 8)
	_spec_n = UiTheme.label("Spectateur", 16, UiTheme.INK, UiTheme.barlow_bold())
	_spec_n.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	sh.add_child(_spec_n)
	for e in [["Suivant", spec_next], ["Quitter", spec_quit]]:
		var sig: Signal = e[1]
		var b := UiTheme.button(e[0], func() -> void: sig.emit(), 16, 44)
		b.add_theme_stylebox_override("normal", UiTheme.box(Color("3a2d20"), Color(0, 0, 0, 0), 0, 10, Vector4(14, 0, 14, 0)))
		b.focus_mode = Control.FOCUS_NONE
		sh.add_child(b)
	_spec.add_child(sh)
	_spec.visible = false
	add_child(_spec)
	Controls.kb_changed.connect(_update_touch)
	resized.connect(_place_big)
	_place_big()
	_update_touch()


func _unhandled_input(event: InputEvent) -> void:
	# Échap ou P : pause (ce nœud tourne aussi pendant la pause, il sert aussi à reprendre).
	if event.is_action_pressed("pause") and not event.is_echo():
		pause_pressed.emit()
		get_viewport().set_input_as_handled()
	elif get_tree().paused and event is InputEventKey and event.is_pressed() and not event.is_echo() \
			and ((event as InputEventKey).physical_keycode == KEY_ENTER or (event as InputEventKey).physical_keycode == KEY_KP_ENTER):
		pause_pressed.emit()          # Entrée reprend le match (jeu web)
		get_viewport().set_input_as_handled()


func _hud_button(text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE   # Espace ne doit pas « cliquer » le bouton
	b.custom_minimum_size = Vector2(46, 46)
	b.add_theme_font_override("font", UiTheme.barlow_bold())
	b.add_theme_font_size_override("font_size", 15)
	var n := UiTheme.box(UiTheme.DIMBG, Color(1, 1, 1, 0.19), 1, 10, Vector4(10, 0, 10, 0))
	var hv := n.duplicate() as StyleBoxFlat
	hv.bg_color = Color(0.16, 0.12, 0.08, 0.8)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", hv)
	b.add_theme_stylebox_override("pressed", hv)
	b.add_theme_stylebox_override("hover_pressed", hv)
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(k, UiTheme.INK)
	b.pressed.connect(cb)
	return b


## Alerte glace fragile (#thn du jeu web) : titre, consigne et jauge qui se remplit jusqu'à la rupture.
func _build_thin() -> void:
	_thin = VBoxContainer.new()
	_thin.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_thin.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_thin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_thin.add_theme_constant_override("separation", 2)
	var a := UiTheme.hud_label("GLACE FRAGILE", 34, UiTheme.anton_lh(34))
	var b := UiTheme.hud_label("Reviens derrière la rubalise !", 18, UiTheme.barlow_bold())
	for l: Label in [a, b]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_thin.add_child(l)
	_thin_bar = ColorRect.new()
	_thin_bar.color = Color(0.0, 0.0, 0.0, 0.67)
	_thin_bar.custom_minimum_size = Vector2(230, 12)
	_thin_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_thin_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_thin_fill = ColorRect.new()
	_thin_fill.position = Vector2(2, 2)
	_thin_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_thin_bar.add_child(_thin_fill)
	_thin.add_child(_thin_bar)
	_thin.visible = false
	add_child(_thin)


## Pacific Fury, zone militaire : grand message et décompte (#zm du jeu web). n : secondes restantes, 0 pour l'enlever.
func _build_zone() -> void:
	_zm = VBoxContainer.new()
	_zm.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_zm.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_zm.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_zm.add_theme_constant_override("separation", -8)
	var a := UiTheme.hud_label("ZONE MILITAIRE !\nDÉGAGE !", 60, UiTheme.anton_lh(60))
	_zm_n = UiTheme.hud_label("6", 130, UiTheme.anton_lh(130), Color("ff3b1f"))
	for l: Label in [a, _zm_n]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		_zm.add_child(l)
	a.add_theme_color_override("font_shadow_color", Color("b3211a"))
	_zm.visible = false
	add_child(_zm)


func zone(n: int) -> void:
	_zm.visible = n > 0
	if n < 1:
		return
	_zm.offset_top = size.y * 0.2
	_zm_n.text = str(n)
	_zm_n.pivot_offset = _zm_n.size * 0.5
	_zm_n.scale = Vector2.ONE * 1.5
	create_tween().tween_property(_zm_n, "scale", Vector2.ONE, 0.25).set_ease(Tween.EASE_OUT)


func _update_thin(p: Car) -> void:
	var on := false
	if main.arena and main.arena.kind == Arena.ALASKA and p.alive and not spectating and main.state != Main.State.COUNT:
		on = p.thin > 0.01 or AlaskaData.thin_d(p.global_position.x, p.global_position.z) > 0.5
	_thin.visible = on
	if on:
		_thin.offset_top = size.y * 0.3
		_thin_fill.size = Vector2(226.0 * p.thin, 8)
		_thin_fill.color = UiTheme.ORG.lerp(Color(0.85, 0.12, 0.08), smoothstep(0.45, 0.8, p.thin))


func _place_big() -> void:
	_wait.position = Vector2(0, size.y * 0.34 + 30.0)
	_wait.size = Vector2(size.x, 50)
	# font: clamp(56px, 14vw, 110px)/1 Anton ; top: 34 %
	var fs := clampi(int(size.x * 0.14), 56, 110)
	_big.font_size = fs
	_big.font = UiTheme.anton_lh(fs)
	_big.position = Vector2(0, size.y * 0.34)
	_big.size = Vector2(size.x, fs)
	_big.pivot_offset = Vector2(size.x * 0.5, fs * 0.5)
	_keys.visible = Controls.kb and size.x > 640.0 and _keys_t < 11.0
	_place_speedo()


## Compteur : en bas au centre ; en portrait, à droite sous les boutons Vue / Pause
## (@media (orientation:portrait) du jeu web), pour laisser la place aux pédales.
func _place_speedo() -> void:
	var ms := _spd.get_combined_minimum_size()
	if size.y > size.x:
		_spd.set_anchors_preset(Control.PRESET_TOP_RIGHT)
		_spd.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		_spd.grow_vertical = Control.GROW_DIRECTION_END
		_spd.offset_left = -8.0 - ms.x
		_spd.offset_right = -8.0
		_spd.offset_top = 62.0
		_spd.offset_bottom = 62.0 + ms.y
	else:
		_spd.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
		_spd.grow_horizontal = Control.GROW_DIRECTION_BOTH
		_spd.grow_vertical = Control.GROW_DIRECTION_BEGIN
		_spd.offset_left = -ms.x * 0.5
		_spd.offset_right = ms.x * 0.5
		_spd.offset_top = -12.0 - ms.y
		_spd.offset_bottom = -12.0


## Commandes tactiles : seulement au tactile, pendant la course (pas sur les résultats).
func _update_touch() -> void:
	touch.visible = not Controls.kb and not results and not spectating
	if not touch.visible:
		touch.release()
	if Controls.kb:
		_keys_t = 0.0                # l'aide clavier réapparaît (animation relancée)
	_place_big()


func set_results(v: bool) -> void:
	results = v
	_update_touch()


func set_spectating(v: bool) -> void:
	spectating = v
	_spec.visible = v
	_update_touch()


# ---------------------------------------------------------------- messages

## Gros texte au centre, animation « pop » d'1 s (big du jeu web).
func big(text: String) -> void:
	_big.text = text
	_big_t = 0.0


## Texte fixe au centre (multijoueur : attente des autres joueurs) ; "" pour l'enlever.
func wait(text: String) -> void:
	_wait.text = text


## Message du fil (hl = en orange : concerne le joueur).
func feed(text: String, hl := false) -> void:
	# Pilule dans un conteneur fixe : elle peut glisser de 6 px sans gêner la colonne.
	var w := Control.new()
	w.mouse_filter = Control.MOUSE_FILTER_IGNORE
	w.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var p := PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("panel", UiTheme.box(UiTheme.ORG if hl else Color(0, 0, 0, 0.67), Color(0, 0, 0, 0), 0, 8, Vector4(10, 2, 10, 3)))
	var l := UiTheme.hud_label(text, 17, UiTheme.barlow_bold(), UiTheme.DARK if hl else UiTheme.INK)
	if hl:
		l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	p.add_child(l)
	w.add_child(p)
	p.resized.connect(func() -> void: w.custom_minimum_size = p.size)
	w.set_meta("t", 0.0)
	w.modulate.a = 0.0
	_feed.add_child(w)
	_feed.move_child(w, 0)
	while _feed.get_child_count() > 4:
		var last := _feed.get_child(_feed.get_child_count() - 1)
		_feed.remove_child(last)
		last.queue_free()


static func _ease_out(x: float) -> float:
	# cubic-bezier(0, 0, .58, 1) (ease-out du CSS), approché.
	return 1.0 - pow(1.0 - clampf(x, 0.0, 1.0), 2.2)


func _process(dt: float) -> void:
	# Gros texte : 0 → 15 % apparition et réduction (1,6 → 1), 75 → 100 % disparition (1 → 0,96).
	if _big_t < 1.0:
		_big_t += dt
		var t := _big_t
		var a := 1.0
		var s := 1.0
		if t < 0.15:
			var e := _ease_out(t / 0.15)
			a = e
			s = lerpf(1.6, 1.0, e)
		elif t > 0.75:
			var e := _ease_out((t - 0.75) / 0.25)
			a = 1.0 - e
			s = lerpf(1.0, 0.96, e)
		_big.modulate.a = a if t < 1.0 else 0.0
		_big.scale = Vector2(s, s)
	# Fil : apparition en 8 % (glisse de 6 px vers le bas), disparition à partir de 80 % de 3,6 s.
	for p in _feed.get_children():
		var t: float = float(p.get_meta("t")) + dt
		p.set_meta("t", t)
		var k := t / 3.6
		var a := 1.0
		if k < 0.08:
			a = k / 0.08
		elif k > 0.8:
			a = maxf(0.0, 1.0 - (k - 0.8) / 0.2)
		(p as Control).modulate.a = a
		if p.get_child_count() > 0:
			(p.get_child(0) as Control).position.y = -6.0 * (1.0 - minf(1.0, k / 0.08))
		if t > 3.7:
			p.queue_free()
	if _keys.visible:
		_keys_t += dt
		_keys.modulate.a = 1.0 if _keys_t < 8.8 else maxf(0.0, (11.0 - _keys_t) / 2.2)
		if _keys_t >= 11.0:
			_keys.visible = false
	var p := main.player
	if p == null:
		return
	_update_thin(p)
	if Main.game_mode == "nawak":
		var k: String = p.item
		if k != _itm_last:
			_itm_last = k
			_itm_i.text = ITEMS[k][1] if k != "" else "·"
			_itm_n.text = ITEMS[k][0] if k != "" else "Aucun objet"
			(_itm.get_theme_stylebox("panel") as StyleBoxFlat).border_color = UiTheme.NAWAK if k != "" else Color(1, 1, 1, 0.19)
			touch.item_on = k != ""
	_hud_t -= dt
	if _hud_t > 0.0:
		return
	_hud_t = 0.1
	_spd.refresh()
	var n := 0
	for c in main.cars:
		if c.alive:
			n += 1
	_alive.runs = [["%d/%d" % [n, main.cars.size()], UiTheme.anton(), 30, UiTheme.INK, 0.0],
		["en piste", UiTheme.barlow(), 15, UiTheme.INK, 4.0]]
	_sub.text = "%s · %d élim. · %d pts" % [fmt(main.match_t), p.kills, roundi(p.dealt)]
	var hp := maxi(0, roundi(p.hp))
	_hp.text = "%d%%" % hp
	_hp.add_theme_color_override("font_color", DamageView.dcol(100.0 - hp))
	var left := Main.NO_HIT_LIMIT - (Car.sim_t - p.last_hit_t)
	_nohit.text = "Contact obligatoire : %d s" % maxi(0, ceili(left)) if (main.state == Main.State.PLAY and p.alive and left < 15.0) else ""
	var tl: Array = Tsunami.inst.hud_line(p) if Tsunami.inst else ["", false]
	_tsu.text = tl[0]
	_tsu.visible = tl[0] != ""
	_feed.position.y = 106.0 if tl[0] != "" else 84.0       # le fil passe sous la ligne du tsunami
	_tsu.add_theme_color_override("font_color", UiTheme.ORG if tl[1] else Color("ffb27a"))
	_wxi.text = weather_text(main.weather, main.arena)
	if spectating and main.cam and main.cam.target:
		_spec_n.text = "Spectateur · " + main.cam.target.driver_name


## Ligne météo (wxi du jeu web) : seulement en matériaux High et plus, dans les arènes où le temps change.
static func weather_text(w: Weather, a: Arena) -> String:
	if w and a and a.kind == Arena.ALASKA:      # météo unique, affichée à toutes les qualités comme dans le jeu web (akWx)
		return "☁ Chutes de neige" if w.snow > 0.05 else ("☾ Nuit polaire" if Weather.wants_night(a.kind) else "☾ Crépuscule polaire")
	if w == null or not Quality.hq() or (a and Weather.SOLE.has(a.kind)):
		return ""
	if Weather.night and w.kind == "clear":
		return "☾ Dégagé"
	return WXI.get(w.kind, "")


static func fmt(s: float) -> String:
	return "%d:%02d" % [int(s) / 60, int(s) % 60]


# ================================================================ éléments dessinés

## Morceaux de texte de polices différentes posés sur une même ligne de base.
## runs = [[texte, police, taille, couleur, marge à gauche], ...]
class Runs extends Control:
	var runs: Array = []:
		set(v):
			runs = v
			update_minimum_size()
			queue_redraw()
	var shadow := true

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _get_minimum_size() -> Vector2:
		var w := 0.0
		var asc := 0.0
		var desc := 0.0
		for r in runs:
			var f: Font = r[1]
			w += float(r[4]) + f.get_string_size(r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, r[2]).x
			asc = maxf(asc, f.get_ascent(r[2]))
			desc = maxf(desc, f.get_descent(r[2]))
		return Vector2(w, asc + desc)

	func _draw() -> void:
		var asc := 0.0
		for r in runs:
			asc = maxf(asc, (r[1] as Font).get_ascent(r[2]))
		var x := 0.0
		for r in runs:
			var f: Font = r[1]
			x += float(r[4])
			if shadow:
				for o in [Vector2(0, 1), Vector2(0, 2), Vector2(1, 1), Vector2(-1, 1)]:
					draw_string(f, Vector2(x, asc) + o, r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, r[2], Color(0, 0, 0, 0.22))
			draw_string(f, Vector2(x, asc), r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, r[2], r[3])
			x += f.get_string_size(r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, r[2]).x


## Compteur (#spd) : vitesse, « km/h », rapport et barre de régime blanc → ambre → rouge.
class Speedo extends Control:
	var car: Car
	var _runs: Array = []
	var _rpm := 0.0
	static var _grad: GradientTexture1D

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		if _grad == null:
			var g := Gradient.new()
			g.offsets = PackedFloat32Array([0.0, 0.7, 1.0])
			g.colors = PackedColorArray([Color("f3ead8"), Color("ffb000"), Color("ff3b1f")])
			_grad = GradientTexture1D.new()
			_grad.gradient = g
			_grad.width = 128
		refresh()

	func refresh() -> void:
		if car == null:
			return
		var f := UiTheme.anton()
		var kmh := str(roundi(absf(car.speed) * 3.6))
		# min-width 2.2ch, aligné à droite : les chiffres ne font pas bouger le compteur.
		var pad := maxf(0.0, f.get_string_size("00", HORIZONTAL_ALIGNMENT_LEFT, -1, 40).x * 1.1 - f.get_string_size(kmh, HORIZONTAL_ALIGNMENT_LEFT, -1, 40).x)
		_runs = [[kmh, f, 40, UiTheme.INK, pad], ["km/h", UiTheme.barlow(), 16, UiTheme.INK, 6.0],
			["R" if car.gear < 0 else str(car.gear), UiTheme.barlow_bold(), 22, UiTheme.ORG, 12.0]]
		_rpm = clampf(car.rpm / maxf(car.red, 1.0), 0.0, 1.0)
		update_minimum_size()
		queue_redraw()

	func _get_minimum_size() -> Vector2:
		var w := 0.0
		for r in _runs:
			w += float(r[4]) + (r[1] as Font).get_string_size(r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, r[2]).x
		return Vector2(w + 28.0, 40.0 + 16.0)

	func _draw() -> void:
		# Fond : dégradé transparent → #0008 (coins arrondis de 12 px en bas).
		var r := Rect2(Vector2.ZERO, size)
		UiBox.draw_box(self, r, 12.0, Color(0, 0, 0, 0), Color(0, 0, 0, 0.53))
		var asc := UiTheme.anton().get_ascent(40)
		var base := 6.0 + asc - (UiTheme.anton().get_height(40) - 40.0) * 0.5
		var x := 14.0
		for rr in _runs:
			var f: Font = rr[1]
			x += float(rr[4])
			for o in [Vector2(0, 1), Vector2(0, 2)]:
				draw_string(f, Vector2(x, base) + o, rr[0], HORIZONTAL_ALIGNMENT_LEFT, -1, rr[2], Color(0, 0, 0, 0.3))
			draw_string(f, Vector2(x, base), rr[0], HORIZONTAL_ALIGNMENT_LEFT, -1, rr[2], rr[3])
			x += f.get_string_size(rr[0], HORIZONTAL_ALIGNMENT_LEFT, -1, rr[2]).x
		var bar := Rect2(14.0, size.y - 8.0, size.x - 28.0, 4.0)
		draw_rect(bar, Color(1, 1, 1, 0.13))
		if _rpm > 0.0:
			draw_texture_rect(_grad, Rect2(bar.position, Vector2(bar.size.x * _rpm, 4.0)), false)
