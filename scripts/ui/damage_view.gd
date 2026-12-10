class_name DamageView
extends Control
## Schéma de la voiture vue de dessus (svg #dmg du jeu web, 44 x 74 px) : 4 zones (avant arrondi,
## arrière arrondi, flancs) et 4 roues, du vert (intact) au rouge (très abîmé), noir = détruit.
## Formes du jeu web (viewBox 60 x 100), contour #0008 et ombre portée.

var car: Car

static var _shapes: Array = []      # [polygone, rôle] dans le repère 60 x 100


func _ready() -> void:
	custom_minimum_size = Vector2(44, 74)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _shapes.is_empty():
		_build_shapes()


## Couleur des dégâts (dcol du jeu web) : hsl(105 → 0, 70 %, 46 → 42 %), #2a2420 à 100.
static func dcol(v: float) -> Color:
	if v >= 99.5:
		return Color("2a2420")
	var h := roundf(lerpf(105.0, 0.0, v / 100.0)) / 360.0
	var l := roundf(lerpf(46.0, 42.0, v / 100.0)) / 100.0
	return hsl(h, 0.7, l)


static func hsl(h: float, s: float, l: float) -> Color:
	var c := (1.0 - absf(2.0 * l - 1.0)) * s
	var hp := h * 6.0
	var x := c * (1.0 - absf(fmod(hp, 2.0) - 1.0))
	var rgb := Vector3(c, x, 0.0) if hp < 1.0 else Vector3(x, c, 0.0) if hp < 2.0 else Vector3(0.0, c, x) \
		if hp < 3.0 else Vector3(0.0, x, c) if hp < 4.0 else Vector3(x, 0.0, c) if hp < 5.0 else Vector3(c, 0.0, x)
	var m := l - c * 0.5
	return Color(rgb.x + m, rgb.y + m, rgb.z + m)


static func _rrect(x: float, y: float, w: float, h: float, r: float) -> PackedVector2Array:
	if r <= 0.0:
		return PackedVector2Array([Vector2(x, y), Vector2(x + w, y), Vector2(x + w, y + h), Vector2(x, y + h)])
	return UiBox.outline(Rect2(x, y, w, h), r)


static func _quad(pts: PackedVector2Array, p0: Vector2, c: Vector2, p1: Vector2) -> void:
	for i in range(1, 9):
		var t := i / 8.0
		pts.append(p0.lerp(c, t).lerp(c.lerp(p1, t), t))


static func _build_shapes() -> void:
	# Roues w0..w3, puis zones z0 (avant), z1 (arrière), z2 (gauche), z3 (droite), puis le centre.
	for wr in [[1, 14], [50, 14], [1, 66], [50, 66]]:
		_shapes.append(_rrect(wr[0], wr[1], 9, 20, 2))
	var z0 := PackedVector2Array([Vector2(12, 31), Vector2(12, 18)])
	_quad(z0, Vector2(12, 18), Vector2(12, 4), Vector2(30, 4))
	_quad(z0, Vector2(30, 4), Vector2(48, 4), Vector2(48, 18))
	z0.append(Vector2(48, 31))
	_shapes.append(z0)
	var z1 := PackedVector2Array([Vector2(12, 69), Vector2(48, 69), Vector2(48, 88)])
	_quad(z1, Vector2(48, 88), Vector2(48, 96), Vector2(40, 96))
	z1.append(Vector2(20, 96))
	_quad(z1, Vector2(20, 96), Vector2(12, 96), Vector2(12, 88))
	_shapes.append(z1)
	_shapes.append(_rrect(12, 32, 9, 36, 0))
	_shapes.append(_rrect(39, 32, 9, 36, 0))
	_shapes.append(_rrect(22, 32, 16, 36, 0))


func _process(_dt: float) -> void:
	queue_redraw()


func _draw() -> void:
	if car == null or _shapes.is_empty():
		return
	var k := minf(size.x / 60.0, size.y / 100.0)
	var off := (size - Vector2(60, 100) * k) * 0.5
	var cols: Array[Color] = []
	for w in 4:
		if car.lost[w]:
			cols.append(Color("2a2420"))
		elif car.tf[w] == 2:
			cols.append(Color("77736d"))
		else:
			cols.append(dcol(maxf(car.wd[w], 60.0 if car.tf[w] > 0 else 0.0)))
	for z in 4:
		cols.append(dcol(car.zd[z]))
	cols.append(Color(0, 0, 0, 0.67))
	# Ombre portée (drop-shadow 0 2px 3px #000a).
	for i in _shapes.size() - 1:
		var sp := PackedVector2Array()
		for p in _shapes[i]:
			sp.append(off + p * k + Vector2(0, 2))
		draw_colored_polygon(sp, Color(0, 0, 0, 0.3))
	for i in _shapes.size():
		var pts := PackedVector2Array()
		for p in _shapes[i]:
			pts.append(off + p * k)
		draw_colored_polygon(pts, cols[i])
		pts.append(pts[0])
		draw_polyline(pts, Color(0, 0, 0, 0.53), 1.2 * k, true)
