class_name UiTheme
extends RefCounted
## Thème des menus et de l'interface, repris des feuilles de style du jeu web :
## couleurs (brun sombre, crème, un seul orange), polices Anton (titres, gros chiffres)
## et Barlow Condensed (tout le reste), gros boutons faciles à toucher,
## et petites fonctions pour construire les écrans.

const INK := Color("f3ead8")       # --ink : texte
const SOFT := Color("efe0c2")      # texte secondaire
const DIM := Color("d6c5a3")       # petits textes (small, tip)
const ORG := Color("ff6a13")       # --org : orange du jeu
const DARK := Color("1a0f05")      # texte sur orange
const BG := Color("2a2017")
const BG2 := Color("17110c")
const LINE := Color("5c4934")      # --line
const DIMBG := Color(20 / 255.0, 15 / 255.0, 10 / 255.0, 0.72)   # --dim
const FURY := Color("d8301c")      # rouge du mode Fury
const NAWAK := Color("ff2fa8")     # rose du mode Nawak

static var _theme: Theme
static var _fonts := {}


# ---------------------------------------------------------------- polices

static func _font(file: String) -> Font:
	if not _fonts.has(file):
		var f: FontFile = load("res://assets/fonts/" + file)
		var fb: Array[Font] = [symbols()]
		f.fallbacks = fb
		_fonts[file] = f
	return _fonts[file]


## Pictogrammes (★ ☾ ↻ ← → et les emoji du jeu : 🔒 🔥 💣 🚀 🌧…), tirés de Noto Emoji. Police de secours de
## toutes les polices du jeu : le navigateur ne laisse pas utiliser les polices du système, et sans elle ces
## caractères s'affichent en cases vides sur téléphone.
static func symbols() -> Font:
	if not _fonts.has("symbols"):
		_fonts["symbols"] = load("res://assets/fonts/Symbols.ttf")
	return _fonts["symbols"]


## Anton : titres, compteurs, gros chiffres (font Anton du jeu web).
static func anton() -> Font:
	return _font("Anton-Regular.ttf")


## Anton avec une hauteur de ligne imposée (font: 25px/1 Anton du jeu web) : la hauteur
## naturelle d'Anton est d'environ 1,5 fois sa taille. Ne vaut que pour la taille fs.
static func anton_lh(fs: int, lh := 1.0) -> Font:
	var key := "anton:%d:%.2f" % [fs, lh]
	if not _fonts.has(key):
		var base := anton()
		var extra := roundi(fs * lh) - int(base.get_ascent(fs) + base.get_descent(fs))
		var v := FontVariation.new()
		v.base_font = base
		v.spacing_top = floori(extra * 0.5)
		v.spacing_bottom = extra - floori(extra * 0.5)
		_fonts[key] = v
	return _fonts[key]


## Barlow Condensed 500 (texte courant du jeu web).
static func barlow() -> Font:
	return _font("BarlowCondensed-Medium.ttf")


## Barlow Condensed 700 (boutons, puces, messages).
static func barlow_bold() -> Font:
	return _font("BarlowCondensed-Bold.ttf")


## Police système sans empattement (system-ui du jeu web : écran de chargement).
static func system() -> Font:
	if not _fonts.has("sys"):
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["system-ui", "Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Roboto",
			"Noto Sans", "DejaVu Sans", "Arial", "sans-serif"])
		_fonts["sys"] = f
	return _fonts["sys"]


## Ancien nom (police des titres).
static func title_font() -> Font:
	return anton()


# ---------------------------------------------------------------- boîtes

static func _box(bg: Color, border: Color, bw := 2, r := 12) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_corner_radius_all(r)
	s.corner_detail = 6
	s.anti_aliasing = true
	s.content_margin_left = 14
	s.content_margin_right = 14
	s.content_margin_top = 4
	s.content_margin_bottom = 4
	return s


## Boîte arrondie : fond, bord, marges intérieures (gauche, haut, droite, bas).
static func box(bg: Color, border := Color(0, 0, 0, 0), bw := 0, r := 12, pad := Vector4(14, 4, 14, 4)) -> StyleBoxFlat:
	var s := _box(bg, border, bw, r)
	s.content_margin_left = pad.x
	s.content_margin_top = pad.y
	s.content_margin_right = pad.z
	s.content_margin_bottom = pad.w
	return s


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = barlow()
	t.default_font_size = 16
	t.set_color("font_color", "Label", INK)
	t.set_color("font_color", "Button", INK)
	t.set_color("font_hover_color", "Button", INK)
	t.set_color("font_pressed_color", "Button", INK)
	t.set_color("font_hover_pressed_color", "Button", INK)
	t.set_color("font_focus_color", "Button", INK)
	t.set_color("font_disabled_color", "Button", Color(INK, 0.4))
	t.set_font("font", "Button", barlow_bold())
	t.set_stylebox("normal", "Button", _box(Color("3a2d20"), Color(0, 0, 0, 0), 0, 10))
	t.set_stylebox("hover", "Button", _box(Color("45352a"), Color(0, 0, 0, 0), 0, 10))
	t.set_stylebox("pressed", "Button", _box(Color("4a2a10"), ORG, 2, 10))
	t.set_stylebox("hover_pressed", "Button", _box(Color("4a2a10"), ORG, 2, 10))
	t.set_stylebox("disabled", "Button", _box(Color("2a2119"), Color(0, 0, 0, 0), 0, 10))
	# Focus clavier : contour orange de 3 px (button:focus-visible du jeu web).
	var fo := _box(Color(0, 0, 0, 0), ORG, 3, 12)
	fo.draw_center = false
	fo.expand_margin_left = 3
	fo.expand_margin_right = 3
	fo.expand_margin_top = 3
	fo.expand_margin_bottom = 3
	t.set_stylebox("focus", "Button", fo)
	t.set_stylebox("panel", "PanelContainer", _box(Color(0, 0, 0, 0.44), LINE, 2, 14))
	t.set_stylebox("normal", "LineEdit", box(Color(0, 0, 0, 0.53), LINE, 2, 10, Vector4(12, 4, 12, 4)))
	t.set_stylebox("focus", "LineEdit", box(Color(0, 0, 0, 0), ORG, 3, 10))
	t.set_color("font_color", "LineEdit", INK)
	t.set_color("font_placeholder_color", "LineEdit", Color(INK, 0.4))
	t.set_font("font", "LineEdit", barlow_bold())
	t.set_font_size("font_size", "LineEdit", 20)
	# Curseurs des réglages : piste sombre, poignée et partie remplie orange (accent-color).
	var track := box(Color(1, 1, 1, 0.18), Color(0, 0, 0, 0), 0, 3, Vector4(0, 3, 0, 3))
	t.set_stylebox("slider", "HSlider", track)
	var fill := box(ORG, Color(0, 0, 0, 0), 0, 3, Vector4(0, 3, 0, 3))
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", fill)
	t.set_icon("grabber", "HSlider", _knob(18, ORG))
	t.set_icon("grabber_highlight", "HSlider", _knob(18, ORG.lightened(0.15)))
	t.set_stylebox("panel", "TooltipPanel", box(Color(BG2, 0.95), LINE, 1, 6, Vector4(8, 4, 8, 4)))
	var sb := box(Color(1, 1, 1, 0.12), Color(0, 0, 0, 0), 0, 4, Vector4(4, 4, 4, 4))
	t.set_stylebox("scroll", "VScrollBar", box(Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 4, Vector4(4, 4, 4, 4)))
	t.set_stylebox("grabber", "VScrollBar", sb)
	t.set_stylebox("grabber_highlight", "VScrollBar", box(Color(1, 1, 1, 0.22), Color(0, 0, 0, 0), 0, 4, Vector4(4, 4, 4, 4)))
	t.set_stylebox("grabber_pressed", "VScrollBar", box(Color(ORG, 0.6), Color(0, 0, 0, 0), 0, 4, Vector4(4, 4, 4, 4)))
	_theme = t
	return t


## Poignée ronde d'un curseur.
static func _knob(d: int, col: Color) -> ImageTexture:
	var img := Image.create(d, d, false, Image.FORMAT_RGBA8)
	var r := d * 0.5
	for y in d:
		for x in d:
			var dist := Vector2(x + 0.5 - r, y + 0.5 - r).length()
			img.set_pixel(x, y, Color(col, clampf(r - dist, 0.0, 1.0)))
	return ImageTexture.create_from_image(img)


# ---------------------------------------------------------------- textes

static func label(text: String, size := 16, col := INK, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	if font:
		l.add_theme_font_override("font", font)
	return l


## Texte du HUD : ombre portée sombre (text-shadow: 0 1px 3px #000c du jeu web).
static func hud_label(text: String, size: int, font: Font, col := INK) -> Label:
	var l := label(text, size, col, font)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	l.add_theme_constant_override("shadow_offset_x", 0)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.add_theme_constant_override("shadow_outline_size", 4)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Titre en Anton avec ombre orange décalée (h2 du jeu web).
static func title(text: String, size := 30, shadow := false) -> Control:
	if shadow:
		return Shout.make(text, size, INK, [[Vector2(3, 3), ORG]])
	return label(text, size, INK, anton())


# ---------------------------------------------------------------- boutons

static func button(text: String, cb: Callable, size := 17, h := 44.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, h)
	b.add_theme_font_size_override("font_size", size)
	b.pressed.connect(cb)
	return b


## Bouton principal orange (.cta du jeu web) : Anton, ombre portée orange foncé.
static func cta(text: String, cb: Callable, size := 24, h := 54.0) -> Button:
	var b := button(text, cb, size, h)
	b.add_theme_font_override("font", anton())
	var n := box(ORG, Color(0, 0, 0, 0), 0, 12)
	n.shadow_color = Color("8a3205")
	n.shadow_offset = Vector2(0, 4)
	n.shadow_size = 1
	var hv := n.duplicate() as StyleBoxFlat
	hv.bg_color = ORG.lightened(0.08)
	var pr := n.duplicate() as StyleBoxFlat
	pr.shadow_offset = Vector2(0, 2)
	pr.content_margin_top += 2
	var ds := n.duplicate() as StyleBoxFlat
	ds.bg_color = Color(ORG, 0.55)
	ds.shadow_color = Color("8a3205", 0.55)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", hv)
	b.add_theme_stylebox_override("pressed", pr)
	b.add_theme_stylebox_override("hover_pressed", pr)
	b.add_theme_stylebox_override("disabled", ds)
	for k in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(k, DARK)
	b.add_theme_color_override("font_disabled_color", Color(DARK, 0.7))
	return b


## Applique un style (normal / survol / choisi) à un bouton à bascule.
static func style_toggle(b: Button, normal: StyleBox, on: StyleBox, col_off := SOFT, col_on := INK) -> void:
	var hv := normal.duplicate() as StyleBoxFlat
	if hv:
		hv.bg_color = hv.bg_color.lightened(0.06)
		b.add_theme_stylebox_override("hover", hv)
	else:
		b.add_theme_stylebox_override("hover", normal)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("pressed", on)
	b.add_theme_stylebox_override("hover_pressed", on)
	b.add_theme_color_override("font_color", col_off)
	b.add_theme_color_override("font_hover_color", col_off.lightened(0.1))
	b.add_theme_color_override("font_focus_color", col_off)
	b.add_theme_color_override("font_pressed_color", col_on)
	b.add_theme_color_override("font_hover_pressed_color", col_on)


## Puce (.chips button du jeu web) : arrondie, bord fin, orange quand choisie.
static func chip(text: String, cb: Callable, on: bool, locked := false, h := 38.0) -> Button:
	var b := button(text, cb, 15, h)
	b.toggle_mode = true
	b.button_pressed = on
	var n := box(Color(0, 0, 0, 0.31), LINE, 1, int(h * 0.5), Vector4(12, 0, 12, 0))
	var o := box(Color("3a2410"), ORG, 1, int(h * 0.5), Vector4(12, 0, 12, 0))
	style_toggle(b, n, o, Color("a8987c") if locked else SOFT, INK)
	return b


## Bouton d'un groupe à choix unique (.seg button du jeu web).
static func seg_button(text: String, cb: Callable, on: bool) -> Button:
	var b := button(text, cb, 17, 44)
	b.toggle_mode = true
	b.button_pressed = on
	var n := box(Color("3a2d20"), Color(0, 0, 0, 0), 0, 10, Vector4(14, 0, 14, 0))
	var o := box(Color("4a2a10"), ORG, 1, 10, Vector4(14, 0, 14, 0))
	style_toggle(b, n, o, SOFT, INK)
	return b


## Bouton secondaire à bord orange (.sec du jeu web).
static func sec(text: String, cb: Callable) -> Button:
	var b := button(text, cb, 21, 54)
	b.add_theme_font_override("font", anton())
	var n := box(Color(0.043, 0.035, 0.027, 0.85), ORG, 2, 12, Vector4(16, 0, 16, 0))
	style_toggle(b, n, n, INK, INK)
	return b


## Bouton retour (.back du jeu web).
static func back(text: String, cb: Callable) -> Button:
	var b := button(text, cb, 17, 44)
	var n := box(Color(0.043, 0.035, 0.027, 0.85), LINE, 2, 10, Vector4(14, 0, 14, 0))
	style_toggle(b, n, n, SOFT, SOFT)
	return b


## Pastille de couleur (choix de peinture, de casque) : rond de 36 px, contour orange si choisie.
static func swatch(col: Color, on: bool, locked: bool, cb: Callable, fin := -1, t2 := Color.BLACK) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(36, 36)
	b.focus_mode = Control.FOCUS_NONE
	var s := box(col, Color(0, 0, 0, 0.6), 2, 18, Vector4.ZERO)
	var hv := s.duplicate() as StyleBoxFlat
	hv.bg_color = col.lightened(0.1)
	b.add_theme_stylebox_override("normal", s)
	b.add_theme_stylebox_override("hover", hv)
	b.add_theme_stylebox_override("pressed", s)
	# Ombre intérieure en bas (box-shadow: inset 0 -4px 0 #0005), anneau orange si choisie
	# (outline: 3px à 2 px de la pastille) et cadenas si à acheter (bord en pointillés).
	var deco := Control.new()
	deco.set_anchors_preset(Control.PRESET_FULL_RECT)
	deco.mouse_filter = Control.MOUSE_FILTER_IGNORE
	deco.draw.connect(func() -> void:
		var c := deco.size * 0.5
		var r := deco.size.x * 0.5
		if fin >= 0:
			finish_dot(deco, c, r - 2.0, col, fin, t2)
		var arc := PackedVector2Array()
		for i in 17:
			var a := PI * (0.15 + 0.7 * i / 16.0)
			arc.append(c + Vector2(cos(a), sin(a)) * (r - 3.0))
		deco.draw_polyline(arc, Color(0, 0, 0, 0.33), 4.0, true)
		if locked:
			for i in 12:
				deco.draw_arc(c, r - 1.0, TAU * i / 12.0, TAU * (i + 0.5) / 12.0, 4, Color(1, 1, 1, 0.55), 2.0, true)
			deco.draw_string(label_font(), Vector2(deco.size.x - 6.0, deco.size.y + 6.0), "🔒", HORIZONTAL_ALIGNMENT_LEFT, -1, 13)
		if on:
			deco.draw_arc(c, r + 3.5, 0.0, TAU, 40, ORG, 3.0, true))
	b.add_child(deco)
	b.pressed.connect(cb)
	return b


## Reflet d'une finition de peinture (Shop.FINISHES) sur une pastille ronde de centre c et de rayon r :
## dégradé, second ton (nacre, caméléon), fond profond (candy), reflet net, doux ou absent (mate),
## paillettes (métallisée). Comme finBg du jeu web.
static func finish_dot(ci: CanvasItem, c: Vector2, r: float, col: Color, fin: int, t2: Color) -> void:
	var n := 28
	var pts := PackedVector2Array()
	var cols := PackedColorArray()
	var d := Vector2(-0.6, -0.8)
	var k: Array = [[0.14, 0.2], [0.32, 0.4], [0.12, 0.25], [0.22, 0.2], [0.08, 0.14], [0.0, 0.06], [0.1, 0.2], [0.05, 0.12]][clampi(fin, 0, 7)]
	for i in n:
		var a := TAU * i / n
		var v := Vector2(cos(a), sin(a))
		var t := v.dot(d) * 0.5 + 0.5          # 1 : en haut à gauche, 0 : en bas à droite
		var cc := col.lightened(float(k[0]) * t).darkened(float(k[1]) * (1.0 - t))
		if fin == 2:
			cc = cc.lerp(t2, 0.55 * (1.0 - t))
		elif fin == 6:
			cc = col.lerp(t2, clampf(1.15 - t * 1.3, 0.0, 1.0)).lightened(0.15 * t)
		pts.append(c + v * r)
		cols.append(cc)
	ci.draw_polygon(pts, cols)
	if fin == 3:
		# Candy : fond profond sur le pourtour, couleur vive au centre.
		for i in 6:
			var f := i / 6.0
			ci.draw_circle(c + Vector2(-0.08, -0.08) * r * f, r * (1.0 - f * 0.75), col.lerp(t2, 0.75 * (1.0 - f)).lightened(0.25 * f * f))
	match fin:
		0, 2, 3, 6:
			ci.draw_circle(c + Vector2(-0.34, -0.42) * r, r * 0.34, Color(1, 1, 1, 0.12))
			ci.draw_circle(c + Vector2(-0.34, -0.42) * r, r * 0.16, Color(1, 1, 1, 0.72))
		1:
			ci.draw_circle(c + Vector2(-0.3, -0.38) * r, r * 0.4, Color(1, 1, 1, 0.16))
			ci.draw_circle(c + Vector2(-0.3, -0.38) * r, r * 0.17, Color(1, 1, 1, 0.6))
			for i in 11:
				var a := float(i) * 2.399
				var q := c + Vector2(cos(a), sin(a)) * r * (0.2 + 0.68 * fmod(float(i) * 0.618, 1.0))
				ci.draw_circle(q, maxf(0.8, r * 0.045), Color(1, 1, 1, 0.55 + 0.4 * fmod(float(i) * 0.37, 1.0)))
		4:
			ci.draw_circle(c + Vector2(-0.25, -0.3) * r, r * 0.55, Color(1, 1, 1, 0.1))
			ci.draw_circle(c + Vector2(-0.25, -0.3) * r, r * 0.32, Color(1, 1, 1, 0.1))


## Police des petits textes dessinés à la main (cadenas compris, grâce aux pictogrammes de secours).
static func label_font() -> Font:
	return barlow_bold()


## Écran étroit (moins de 400 px de large, téléphone en portrait) : libellés plus étroits.
static var narrow := false


## Ligne « libellé : contenu » (.crow du jeu web, libellé de 118 px ; 90 px sur un écran étroit).
static func row(parent: Control, text: String, content: Control, lw := 118.0) -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	var l := label(text, 15, SOFT)
	l.custom_minimum_size = Vector2(minf(lw, 90.0) if narrow else lw, 0)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(content)
	parent.add_child(h)


static func flow(gap := 6) -> HFlowContainer:
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", gap)
	f.add_theme_constant_override("v_separation", gap)
	return f


static var _logo_tex: Texture2D


## Logo Destruction Fury (tools/blender/logo.py), avec ses mipmaps : net à toutes les tailles du menu.
static func logo_texture() -> Texture2D:
	if _logo_tex == null:
		var img := (preload("res://assets/branding/logo.webp") as Texture2D).get_image()
		if img.is_compressed():
			img.decompress()
		img.generate_mipmaps()
		_logo_tex = ImageTexture.create_from_image(img)
	return _logo_tex


## Hauteur du logo pour une largeur donnée.
static func logo_height(width: float) -> float:
	return width * 498.0 / 1000.0


## Logo, commun à l’accueil, au chargement et aux fiches.
static func brand_logo(width: float) -> TextureRect:
	var logo := TextureRect.new()
	logo.texture = logo_texture()
	logo.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	logo.custom_minimum_size = Vector2(width, logo_height(width))
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo.accessibility_name = "Destruction Fury"
	return logo
