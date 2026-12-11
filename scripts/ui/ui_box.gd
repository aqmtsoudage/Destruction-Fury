class_name UiBox
extends PanelContainer
## Boîte arrondie à fond dégradé vertical (linear-gradient du jeu web), avec bord et ombre :
## panneaux de pause et de résultats, cartes des véhicules, boutons de l'accueil.
## Le fond est dessiné ici (polygone aux couleurs interpolées) ; les enfants se placent
## comme dans un PanelContainer, avec les marges pad.

var top := Color("2c2117")
var bottom := Color("1c150f")
var border := UiTheme.LINE
var border_w := 2.0
var radius := 16.0
## Ombre floue (box-shadow 0 dy flou couleur) : décalage vertical, flou, couleur.
var shadow_dy := 0.0
var shadow_blur := 0.0
var shadow_col := Color(0, 0, 0, 0)
## Ombre pleine (box-shadow 0 4px 0 couleur).
var hard_dy := 0.0
var hard_col := Color(0, 0, 0, 0)


static func make(p_top: Color, p_bottom: Color, p_border: Color, bw: float, r: float, pad := Vector4(20, 18, 20, 18)) -> UiBox:
	var b := UiBox.new()
	b.top = p_top
	b.bottom = p_bottom
	b.border = p_border
	b.border_w = bw
	b.radius = r
	b.set_pad(pad)
	return b


func set_pad(pad: Vector4) -> void:
	var e := StyleBoxEmpty.new()
	e.content_margin_left = pad.x
	e.content_margin_top = pad.y
	e.content_margin_right = pad.z
	e.content_margin_bottom = pad.w
	add_theme_stylebox_override("panel", e)


## Contour d'un rectangle arrondi (sens horaire), 6 segments par coin.
static func outline(r: Rect2, rad: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var rr := minf(rad, minf(r.size.x, r.size.y) * 0.5)
	var cs := [Vector2(r.end.x - rr, r.position.y + rr), Vector2(r.end.x - rr, r.end.y - rr),
		Vector2(r.position.x + rr, r.end.y - rr), Vector2(r.position.x + rr, r.position.y + rr)]
	for k in 4:
		var a0 := -PI * 0.5 + k * PI * 0.5
		for i in 7:
			var a := a0 + i / 6.0 * PI * 0.5
			pts.append(cs[k] + Vector2(cos(a), sin(a)) * rr)
	return pts


## Dessine un rectangle arrondi à dégradé vertical sur ci.
static func draw_box(ci: CanvasItem, r: Rect2, rad: float, c_top: Color, c_bot: Color, bc := Color(0, 0, 0, 0), bw := 0.0) -> void:
	var pts := outline(r, rad)
	var cols := PackedColorArray()
	for p in pts:
		cols.append(c_top.lerp(c_bot, clampf((p.y - r.position.y) / maxf(r.size.y, 1.0), 0.0, 1.0)))
	ci.draw_polygon(pts, cols)
	if bw > 0.0 and bc.a > 0.0:
		var o := outline(r.grow(-bw * 0.5), maxf(0.0, rad - bw * 0.5))
		o.append(o[0])
		ci.draw_polyline(o, bc, bw, true)
	elif c_top.a > 0.0:
		# Bord lissé du fond.
		var o2 := pts.duplicate()
		o2.append(o2[0])
		ci.draw_polyline(o2, c_top.lerp(c_bot, 0.5), 1.0, true)


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	if shadow_col.a > 0.0:
		# Ombre floue : quelques couches de plus en plus larges et transparentes.
		var n := 5
		for i in n:
			var g := shadow_blur * (i + 1) / n
			var c := Color(shadow_col, shadow_col.a / n * 1.4)
			draw_colored_polygon(outline(Rect2(r.position + Vector2(0, shadow_dy), r.size).grow(g * 0.6), radius + g), c)
	if hard_col.a > 0.0:
		draw_colored_polygon(outline(Rect2(r.position + Vector2(0, hard_dy), r.size), radius), hard_col)
	draw_box(self, r, radius, top, bottom, border, border_w)
