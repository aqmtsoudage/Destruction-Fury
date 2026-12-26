class_name LiveryArt
extends Node2D
## Dessins des skins (police, taxi, pompiers...) et image des chiffres des numéros de portière.
## Chaque image est dessinée une seule fois dans un SubViewport (comme le canvas du jeu web),
## puis lue par le shader de la carrosserie (car_paint.gdshader). Les images restent en mémoire
## d'un match à l'autre.

const SKIN_W := 1024
const SKIN_H := 256
## Baguette noire en travers des portes, [bas, haut] en hauteur de dessin : l'inscription passe au-dessus et les
## bandes suivent (web : SKB).
const STRIP := {"p9": [0.43, 0.595]}

static var _cache := {}
static var _font: Font

var ops: Array = []
var L := 4.5          # longueur du véhicule (m)
var hb := 1.0         # hauteur de la caisse basse
var hv := 1.5         # hauteur totale dessinée (caisse + cabine)
var is_digits := false


static func font() -> Font:
	if _font == null:
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["Arial Black", "Impact", "Anton", "DejaVu Sans", "Liberation Sans"])
		f.font_weight = 900
		_font = f
	return _font


static func _viewport(size: Vector2i, art: LiveryArt) -> Texture2D:
	var sv := SubViewport.new()
	sv.size = size
	sv.transparent_bg = true
	sv.disable_3d = true
	sv.render_target_update_mode = SubViewport.UPDATE_ONCE
	sv.add_child(art)
	var tree := Engine.get_main_loop() as SceneTree
	tree.root.add_child.call_deferred(sv)
	return sv.get_texture()


## Image des chiffres 0 à 9, côte à côte (cases de 64 x 96 pixels).
static func digits() -> Texture2D:
	if not _cache.has("digits"):
		var a := LiveryArt.new()
		a.is_digits = true
		_cache["digits"] = _viewport(Vector2i(640, 96), a)
	return _cache["digits"]


## Dessin d'un skin pour un modèle de véhicule.
static func skin(id: String, type_id: String) -> Texture2D:
	var key := id + "_" + type_id
	if not _cache.has(key):
		var s := Shop.skin(id)
		var t: Dictionary = VehicleTypes.TYPES[type_id]
		var a := LiveryArt.new()
		a.ops = _above_strip(s.get("d", []), STRIP[type_id]) if type_id in STRIP else s.get("d", [])
		a.L = t["L"]
		a.hb = t["H"]
		a.hv = float(t["H"]) + float(t["cabH"])
		_cache[key] = _viewport(Vector2i(SKIN_W, SKIN_H), a)
	return _cache[key]


## Dessin recalé quand l'inscription centrale croiserait la baguette : posée juste au-dessus ; ce qui était dessous
## reste dessous, ce qui était au-dessus se resserre jusqu'au haut de caisse.
static func _above_strip(src: Array, strip: Array) -> Array:
	var t0 := -1.0
	var h0 := 0.0
	for op in src:
		if op[0] == "text" and op[2] == 0.5 and op[3] + 0.59 * op[4] > strip[0] and op[3] - 0.59 * op[4] < strip[1]:
			t0 = op[3] - 0.59 * op[4]
			h0 = 1.18 * op[4]
			break
	if t0 < 0.0:
		return src
	var h := minf(h0, 0.23)
	var b: float = strip[1] + 0.01
	var f := func(v: float) -> float:
		if v <= t0:
			return v * strip[0] / t0
		if v < t0 + h0:
			return b + (v - t0) * h / h0
		return b + h + (v - t0 - h0) * (1.0 - b - h) / (1.0 - t0 - h0)
	var out := []
	for op in src:
		var o: Array = op.duplicate()
		match op[0]:
			"band", "checker", "hazard":
				o[1] = f.call(op[1])
				o[2] = f.call(op[2])
			"text":
				o[3] = f.call(op[3])
				if op[3] > t0 and op[3] < t0 + h0:
					o[4] = op[4] * h / h0
		out.append(o)
	return out


func _py(v: float) -> float:
	return SKIN_H * (1.0 - v * hb / hv)


func _px(u: float) -> float:
	return u * SKIN_W


func _draw() -> void:
	if is_digits:
		for d in 10:
			var s := str(d)
			var fs := 92
			var w := font().get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
			var k := minf(1.0, 58.0 / w)
			draw_set_transform(Vector2(d * 64 + 32, 48), 0.0, Vector2(k, 1.0))
			var base := (font().get_ascent(fs) - font().get_descent(fs)) * 0.5
			draw_string(font(), Vector2(-w * 0.5, base), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color.WHITE)
		return
	var asp := (SKIN_W / L) / (SKIN_H / hv)
	var rng := RandomNumberGenerator.new()
	for op in ops:
		draw_set_transform(Vector2.ZERO)
		match op[0]:
			"band":
				draw_rect(Rect2(0, _py(op[2]), SKIN_W, _py(op[1]) - _py(op[2])), Color(op[3]))
			"text":
				_text(op[1], op[2], op[3], op[4], Color(op[5]), asp)
			"cab_text":
				for u in [1.6 / L, 1.0 - 1.6 / L]:
					_text(op[1], u, op[2], op[3], Color(op[4]), asp)
			"checker":
				var h := _py(op[1]) - _py(op[2])
				var q := h * 0.5
				var qw := q * asp
				var i := 0
				while i * qw < SKIN_W:
					for j in 2:
						draw_rect(Rect2(i * qw, _py(op[2]) + j * q, qw + 1, q + 1), Color(op[3] if (i + j) % 2 else op[4]))
					i += 1
			"box":
				var u: float = op[1]
				var v: float = op[2]
				var bw: float = op[3]
				var bh: float = op[4]
				draw_rect(Rect2(_px(u - bw * 0.5), _py(v + bh * 0.5), _px(bw), _py(0.0) - _py(bh)), Color(op[5]))
			"hazard":
				var y0 := _py(op[2])
				var y1 := _py(op[1])
				var h := y1 - y0
				draw_rect(Rect2(0, y0, SKIN_W, h), Color("f6c800"))
				var i := -2
				while i * h * 0.9 < SKIN_W + h:
					var x := i * h * 0.9
					draw_colored_polygon(PackedVector2Array([Vector2(x, y1), Vector2(x + h * 0.45, y1),
						Vector2(x + h * 1.45, y0), Vector2(x + h, y0)]), Color("141414"))
					i += 1
			"camo":
				rng.seed = 7
				for col in ["3c4224", "2a2c18", "6b5f3a", "1c1d12"]:
					for i in 34:
						_ellipse(Vector2(rng.randf() * SKIN_W, rng.randf() * SKIN_H),
							Vector2((14 + rng.randf() * 36) * asp, 10 + rng.randf() * 26), rng.randf() * 3.0, Color(col))
			"dots":
				rng.seed = 3
				var cols := [Color.WHITE, Color("7cc8e8"), Color("ffd21a"), Color("8bd17c")]
				for i in 140:
					draw_rect(Rect2(rng.randf() * SKIN_W, _py(0.42 + rng.randf() * 0.5), 5 * asp, 5), cols[i % 4])
			"flames":
				_flames(rng)


func _text(t: String, u: float, v: float, sz: float, col: Color, asp: float) -> void:
	var fs := int(sz * 1.65 * hb * SKIN_H / hv)
	var w := font().get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var k := asp
	var mw := SKIN_W * 0.8
	if w * k > mw:
		k = mw / w
	draw_set_transform(Vector2(_px(u), _py(v)), 0.0, Vector2(k, 1.0))
	var base := (font().get_ascent(fs) - font().get_descent(fs)) * 0.5
	var p := Vector2(-w * 0.5, base)
	draw_string_outline(font(), p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(2, int(fs * 0.16)), Color(0, 0, 0, 0.35))
	draw_string(font(), p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
	draw_set_transform(Vector2.ZERO)


func _ellipse(c: Vector2, r: Vector2, rot: float, col: Color) -> void:
	var pts := PackedVector2Array()
	for i in 16:
		var a := TAU * i / 16.0
		pts.append(c + Vector2(cos(a) * r.x, sin(a) * r.y).rotated(rot))
	draw_colored_polygon(pts, col)


## Flammes de hot rod : partent de l'avant (à droite de l'image) vers l'arrière.
func _flames(rng: RandomNumberGenerator) -> void:
	rng.seed = 5
	var y0 := _py(0.18)
	var y1 := _py(0.82)
	var pts := PackedVector2Array([Vector2(SKIN_W, y1)])
	var cur := Vector2(SKIN_W, y1)
	for i in 7:
		var yt := y1 + (y0 - y1) * i / 7.0
		var yb := y1 + (y0 - y1) * (i + 1) / 7.0
		var ln := SKIN_W * (0.35 + 0.3 * rng.randf())
		var tip := Vector2(SKIN_W - ln, (yt + yb) * 0.5)
		cur = _quad_to(pts, cur, Vector2(SKIN_W - ln * 0.6, yt + (yb - yt) * 0.1), tip)
		cur = _quad_to(pts, cur, Vector2(SKIN_W - ln * 0.55, yb), Vector2(SKIN_W - ln * 0.25, yb))
	pts.append(Vector2(SKIN_W, y0))
	# Dégradé jaune -> orange -> rouge de l'avant vers l'arrière (couleur par sommet).
	var cols := PackedColorArray()
	for p in pts:
		var f := clampf((SKIN_W - p.x) / (SKIN_W * 0.65), 0.0, 1.0)
		cols.append(Color("ffe14a").lerp(Color("ff8a00"), minf(1.0, f / 0.45)) if f < 0.45 else Color("ff8a00").lerp(Color("d81e10"), (f - 0.45) / 0.55))
	var tri := Geometry2D.triangulate_polygon(pts)
	if tri.is_empty():
		draw_colored_polygon(pts, Color("ff8a00"))
	else:
		for i in range(0, tri.size(), 3):
			draw_polygon(PackedVector2Array([pts[tri[i]], pts[tri[i + 1]], pts[tri[i + 2]]]),
				PackedColorArray([cols[tri[i]], cols[tri[i + 1]], cols[tri[i + 2]]]))
	pts.append(pts[0])
	draw_polyline(pts, Color("ffe9a0"), 3.0, true)


static func _quad_to(pts: PackedVector2Array, a: Vector2, c: Vector2, b: Vector2) -> Vector2:
	for i in range(1, 9):
		var t := i / 8.0
		pts.append(a.lerp(c, t).lerp(c.lerp(b, t), t))
	return b
