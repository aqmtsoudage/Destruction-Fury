class_name DamageView
extends Control
## Schéma de la voiture vue de dessus (comme le jeu web) : 4 zones (avant, arrière,
## gauche, droite) et 4 roues, du vert (intact) au rouge (très abîmé), noir = détruit.

var car: Car


func _ready() -> void:
	custom_minimum_size = Vector2(60, 100)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


static func dcol(v: float) -> Color:
	if v >= 99.5:
		return Color("2a2420")
	return Color.from_hsv(lerpf(105.0, 0.0, v / 100.0) / 360.0, 0.75, lerpf(0.78, 0.72, v / 100.0))


func _process(_dt: float) -> void:
	queue_redraw()


func _draw() -> void:
	if car == null:
		return
	var s := size / Vector2(60, 100)
	var r := func(x: float, y: float, w: float, h: float) -> Rect2: return Rect2(Vector2(x, y) * s, Vector2(w, h) * s)
	draw_rect(r.call(12, 4, 36, 27), dcol(car.zd[0]))        # avant
	draw_rect(r.call(12, 69, 36, 27), dcol(car.zd[1]))       # arrière
	draw_rect(r.call(12, 32, 9, 36), dcol(car.zd[2]))        # gauche
	draw_rect(r.call(39, 32, 9, 36), dcol(car.zd[3]))        # droite
	draw_rect(r.call(22, 32, 16, 36), Color(0.1, 0.09, 0.08, 0.8))
	var wr := [r.call(1, 14, 9, 20), r.call(50, 14, 9, 20), r.call(1, 66, 9, 20), r.call(50, 66, 9, 20)]
	for k in 4:
		var c: Color
		if car.lost[k]:
			c = Color("2a2420")
		elif car.tf[k] == 2:
			c = Color("77736d")
		else:
			c = dcol(maxf(car.wd[k], 60.0 if car.tf[k] > 0 else 0.0))
		draw_rect(wr[k], c)
