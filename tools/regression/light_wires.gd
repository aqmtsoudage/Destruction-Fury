extends SceneTree
## godot --headless --path . --script tools/regression/light_wires.gd
## Rejoue la disparition indépendante du bloc, d'un brin puis du support.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var damage := load("res://scripts/vehicle/car_damage.gd").new() as Node
	var support := MeshInstance3D.new()
	var lens := MeshInstance3D.new()
	var first := MeshInstance3D.new()
	var last := MeshInstance3D.new()
	var wires: Array[MeshInstance3D] = [first, last]
	var light := {"mi": support, "lens": lens, "wires": wires, "wh": Vector3.ONE * 0.1, "p0": Vector3.BACK}
	lens.position = Vector3.RIGHT
	damage._wires_upd(light)
	var connected := last.position
	lens.free()
	first.free()
	damage._wires_upd(light)
	var ok := connected.x > 0.4 and last.position.y < 0 and last.position.x < 0.1
	support.free()
	damage._wires_upd(light)
	damage._wires_upd(light)
	ok = ok and not light.has("wires") and last.is_queued_for_deletion()
	if not last.is_queued_for_deletion():
		last.free()
	damage.free()
	print("Fils de phare : ", ok)
	quit(0 if ok else 1)
