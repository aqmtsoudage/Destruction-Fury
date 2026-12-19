extends SceneTree
## Continuité de la baie et déplacement des accessoires en tonneau.
## godot --headless --path . --script tools/regression/roof_crush.gd

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var damage := load("res://scripts/vehicle/car_damage.gd").new() as Node
	damage._dc.resize(damage.MAX_DENTS)
	damage._dv.resize(damage.MAX_DENTS)
	damage._crush_g = Vector4(1, -1, 1, 2)
	damage._crush_h = Vector4(1.6, 0.9, -1, 1)
	damage._crush = Vector4(0, 0, 0.2, 0)
	var left: Vector3 = damage.disp_at(Vector3(-0.001, 1.3, 0))
	var right: Vector3 = damage.disp_at(Vector3(0.001, 1.3, 0))
	var roof := Vector3(0, 1.6, 0)
	var glass := Vector3(0, 1.4, 0)
	var base_roof: Vector3 = damage.disp_at(roof)
	var base_glass: Vector3 = damage.disp_at(glass)
	damage._dc[0] = Vector4(0, 1.6, 0, 0.8)
	damage._dv[0] = Vector4(0, -0.08, 0, 1)
	var dent_roof: Vector3 = damage.disp_at(roof)
	var dent_glass: Vector3 = damage.disp_at(glass)
	damage._dv[0] = Vector4(0.08, 0, 0, 1)
	var side: Vector3 = damage.disp_at(glass)
	# La baie suit un mouvement commun, même si les deux peaux ont des triangles différents.
	damage._roof_front = 0.4
	damage._dc[0] = Vector4(0, 1.6, 0.5, 0.8)
	damage._dv[0] = Vector4(0, -0.08, 0, 1)
	var upper: Vector3 = damage.disp_at(Vector3(0, 1.6, 0.5))
	var edge: Vector3 = damage.disp_at(Vector3(0.6, 1.6, 0.5))
	var middle: Vector3 = damage.disp_at(Vector3(0, 1.3, 0.5))
	var nose: Vector3 = damage.disp_at(Vector3(0, 1.3, 1.8))
	damage.free()
	print("Baie (mm) : écart transversal ", 1000 * (right.x - left.x),
		", bosse sur la vitre ", 1000 * (dent_glass.y - base_glass.y),
		", bosse au sommet ", 1000 * (dent_roof.y - base_roof.y))
	var ok := absf(right.x - left.x) < 0.001 and base_glass.y < 0.0
	ok = ok and dent_glass.is_equal_approx(base_glass) and side.x > 0.05
	ok = ok and is_equal_approx(dent_roof.y - base_roof.y, -0.08)
	ok = ok and upper.is_equal_approx(Vector3(0, -0.2, 0)) and upper.is_equal_approx(edge)
	ok = ok and middle.is_equal_approx(upper * 0.5) and nose.is_zero_approx()
	print("Traverse : ", upper, " bord ", edge, " milieu ", middle, " nez ", nose)
	quit(0 if ok else 1)
