class_name LoadingScreen
extends Control
## Fond de chargement : logo complet au démarrage, aperçu de l’arène pour la préparer
## ou y jouer, plaque seule pour les réglages. Le titre et la progression restent devant.

## Écrans de chargement affichés (les champs de texte du navigateur se cachent dessous).
static var active := 0
var _fill := 0.0
var _shown := 0.0
var _pct: Label
var _bar: Control
var _fade := -1.0


func _init(title: String, sub: String, startup := false, arena_kind := -1) -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := TextureRect.new()
	bg.texture = _background()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.stretch_mode = TextureRect.STRETCH_SCALE
	bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	var art := _add_art(startup, arena_kind)
	var c := CenterContainer.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(c)
	var v := VBoxContainer.new()
	v.custom_minimum_size = Vector2(440, 0)
	v.add_theme_constant_override("separation", 0)
	c.add_child(v)
	if not art:
		var k := UiTheme.brand_plate(165.0)
		k.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		v.add_child(k)
		v.add_child(_gap(18))
	var t := UiTheme.label(title.to_upper(), 38, UiTheme.INK, UiTheme.anton_lh(38, 1.1))
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	v.add_child(_gap(8))
	var n := UiTheme.label(sub, 28, Color("ffb27a"), UiTheme.anton_lh(28, 1.1))
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	n.custom_minimum_size = Vector2(0, 31)
	v.add_child(n)
	v.add_child(_gap(26))
	_bar = Control.new()
	_bar.custom_minimum_size = Vector2(440, 10)
	_bar.draw.connect(_draw_bar)
	v.add_child(_bar)
	v.add_child(_gap(10))
	_pct = UiTheme.label("Préparation de la scène…", 14, Color("c9b99c"), UiTheme.system())
	_pct.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_pct)


## Réutilise les ressources de l’icône et des cartes d’arènes, sans charger toutes les cartes.
func _add_art(startup: bool, arena_kind: int) -> bool:
	var path := ""
	if startup:
		path = "res://assets/branding/icon.png"
	elif arena_kind >= 0:
		path = "res://assets/ui/maps/%s.webp" % Arena.FILES[Arena.valid(arena_kind)]
	if path.is_empty() or not ResourceLoader.exists(path, "Texture2D"):
		return false
	var tex := load(path) as Texture2D
	if tex == null:
		return false
	var art := TextureRect.new()
	art.name = "LoadingArt"
	art.texture = tex
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art.set_anchors_preset(Control.PRESET_FULL_RECT)
	if startup:
		art.set_anchor(SIDE_LEFT, 0.11)
		art.set_anchor(SIDE_TOP, 0.11)
		art.set_anchor(SIDE_RIGHT, 0.89)
		art.set_anchor(SIDE_BOTTOM, 0.89)
		art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		art.modulate.a = 0.38
	else:
		art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		art.modulate.a = 0.42
	add_child(art)
	return true


static func _gap(h: float) -> Control:
	var g := Control.new()
	g.custom_minimum_size = Vector2(0, h)
	return g


## radial-gradient(ellipse at 50% 40%, #2a1d12, #0c0907 75%), calculé une fois.
static func _background() -> ImageTexture:
	var w := 160
	var h := 90
	var img := Image.create(w, h, false, Image.FORMAT_RGB8)
	var a := Color("2a1d12")
	var b := Color("0c0907")
	for y in h:
		for x in w:
			var du := (x + 0.5) / w - 0.5
			var dv := (y + 0.5) / h - 0.4
			var r := sqrt(pow(du / 0.901, 2.0) + pow(dv / 0.721, 2.0))
			img.set_pixel(x, y, a.lerp(b, clampf(r / 0.75, 0.0, 1.0)))
	return ImageTexture.create_from_image(img)


func _draw_bar() -> void:
	var r := Rect2(Vector2.ZERO, _bar.size)
	UiBox.draw_box(_bar, r, 5.0, Color("2c2016"), Color("3a2b1d"))
	if _shown > 0.001:
		var fr := Rect2(Vector2.ZERO, Vector2(r.size.x * _shown, r.size.y))
		var pts := UiBox.outline(fr, minf(5.0, fr.size.x * 0.5))
		var cols := PackedColorArray()
		for p in pts:
			cols.append(UiTheme.ORG.lerp(Color("ffc04a"), clampf(p.x / maxf(fr.size.x, 1.0), 0.0, 1.0)))
		_bar.draw_polygon(pts, cols)


## Progression de 0 à 1.
func set_progress(v: float) -> void:
	_fill = clampf(v, 0.0, 1.0)
	var pc := roundi(minf(0.99, _fill) * 100.0)
	_pct.text = "Prêt" if _fill >= 1.0 else "Préparation de la scène… %d %%" % pc
	if _fill >= 1.0:
		_shown = 1.0
	_bar.queue_redraw()


## Fin du chargement : fondu puis disparition.
func finish() -> void:
	set_progress(1.0)
	_fade = 0.0


func _process(dt: float) -> void:
	if _shown < _fill:
		_shown = minf(_fill, _shown + dt * 4.0)
		_bar.queue_redraw()
	if _fade >= 0.0:
		# 0,25 s sur « Prêt », puis fondu de 0,45 s.
		_fade += dt
		if _fade > 0.25:
			modulate.a = maxf(0.0, 1.0 - (_fade - 0.25) / 0.45)
			mouse_filter = Control.MOUSE_FILTER_IGNORE
			if modulate.a <= 0.0:
				queue_free()


func _enter_tree() -> void:
	active += 1


func _exit_tree() -> void:
	active -= 1
