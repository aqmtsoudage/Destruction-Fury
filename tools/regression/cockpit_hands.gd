extends SceneTree
## godot --headless --path . --script tools/regression/cockpit_hands.gd
## Même séquence que pilote_web.js hands=1, y compris les inversions sans rampe.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(0)
	var arena: Node3D = load("res://scripts/arena/arena.gd").new()
	arena.setup(0)
	root.add_child(load("res://scripts/fx/fx.gd").new(arena))
	for id: String in ["g1", "e3", "o1", "jp", "u2", "dp", "x3", "ht"]:
		var car: Node3D = load("res://scripts/vehicle/car.gd").new()
		car.setup(id, arena, Color("c03020"), "classic")
		root.add_child(car)
		car.set_interior_visible(true)
		for hz: int in [15, 30, 60, 120]:
			if not check(car, hz):
				push_error("Écart de prise %s à %d Hz" % [id, hz])
				quit(1)
				return
		car.free()
		await process_frame
	arena.free()
	print("COCKPIT MAINS OK 8 véhicules, 15/30/60/120 Hz")
	quit()


func check(car: Node3D, hz: int) -> bool:
	var ck: Node3D = car.cockpit
	var dt := 1.0 / hz
	var last: Array[Vector3] = []
	var opened := [false, false]
	for h in ck._hands:
		if h.mesh.get_blend_shape_count() != 1:
			return false
		last.append(h.mesh.position)
	for i in 6 * hz:
		var t := i * dt
		car.steer = 1.0 if t < 1 else (-1.0 if t < 2 else (signf(sin(t * 19)) if t < 3.5 else 0.0))
		car.speed = 18.0 if t < 2 else 0.0
		car._ax_l = 7.0 if t < 1 else -8.0
		car._ay_x = 12.0 * car.steer
		car.slip_r = 4.0 * car.steer
		ck._arms_upd(dt)
		var contacts := 0
		for s in 2:
			var h: RefCounted = ck._hands[s]
			var p: Vector3 = h.mesh.position
			var flex: float = h.mesh.get_blend_shape_value(0)
			if flex == 0.0 and absf(p.length() - ck._radius) < 0.00001 and absf(p.z) < 0.00001:
				contacts += 1
			if flex > 0.9:
				opened[s] = true
			var a: Transform3D = ck._arms[2 * s].transform
			var b: Transform3D = ck._arms[2 * s + 1].transform
			var wrist: Vector3 = (h.mesh.get_parent() as Node3D).transform * h.mesh.transform * Vector3(0.043 * h.sign_x, -0.009, -0.101)
			if absf(a.basis.z.length() - 0.32) > 0.00001 or absf(b.basis.z.length() - 0.29) > 0.00001:
				return false
			if (a.origin + a.basis.z).distance_to(b.origin) > 0.00001 or (b.origin + b.basis.z).distance_to(wrist) > 0.00001:
				return false
			if not wrist.is_finite() or a.basis.z.angle_to(b.basis.z) > 2.45 or p.distance_to(last[s]) > 2.3 * dt:
				return false
			last[s] = p
		if not contacts:
			return false
	for h in ck._hands:
		if absf(h.a - 0.105) > 0.045 or h.open > 0.0:
			return false
	return not opened.has(false)
