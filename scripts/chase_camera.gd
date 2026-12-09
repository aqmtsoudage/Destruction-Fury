extends Camera3D
## Caméra qui suit la voiture. Touche C (ou bouton CAM) : change de vue.
## 0 = poursuite, 1 = proche, 2 = aérienne éloignée, 3 = cockpit.
## Distances et hauteurs reprises du jeu web.

const Car := preload("res://scripts/car.gd")

@export var target_path: NodePath

var mode := 0
var _car: Car
var _arena = null  # arène (scripts/arena_stade.gd)
var _pos := Vector3.ZERO
var _look := Vector3.ZERO
var _first := true


func _ready() -> void:
	_car = get_node(target_path)
	_arena = get_tree().get_first_node_in_group("arena")


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("camera_next"):
		cycle()


func cycle() -> void:
	mode = (mode + 1) % 4


func _process(delta: float) -> void:
	if _car == null:
		return
	var T: Dictionary = _car.T
	var xf := _car.global_transform
	var portrait := get_viewport().get_visible_rect().size.x < get_viewport().get_visible_rect().size.y

	if mode == 3:
		# Cockpit : place du conducteur, fixée à la voiture.
		fov = 76.0
		var seat := Vector3(-T["W"] * 0.22, T["ride"] + T["H"] + T["cabH"] * 0.55 - _car.hc, T["L"] * 0.01)
		global_transform = xf * Transform3D(Basis.IDENTITY, seat)
		_first = true
		return

	fov = 84.0 if (mode == 2 and portrait) else (72.0 if mode == 2 else (74.0 if portrait else 60.0))
	var L: float = T["L"]
	var H: float = T["H"]
	var dist: float = [L * 1.05 + 5.2, L * 0.7 + 3.4, 17.0][mode]
	var hg: float = [2.4 + H * 1.1, 1.7 + H * 0.7, 25.0][mode]
	if portrait:
		dist *= 1.3
		hg *= 1.25

	# Direction de la voiture, à plat.
	var f := -xf.basis.z
	f.y = 0.0
	if f.length() < 0.01:
		f = Vector3.FORWARD
	f = f.normalized()
	var c := xf.origin
	var tpos := c - f * dist + Vector3.UP * hg
	var la := 0.0 if mode == 2 else 4.0
	var tlook := c + f * la + Vector3.UP * (0.0 if mode == 2 else 0.9)

	if _arena:
		# La caméra reste dans le stade et au-dessus du sol.
		var s: float = _arena.sdf(tpos.x, tpos.z)
		if s > 2.5:
			var flat := Vector2(tpos.x, tpos.z)
			var e := 0.1
			var n := Vector2(_arena.sdf(tpos.x + e, tpos.z) - _arena.sdf(tpos.x - e, tpos.z),
				_arena.sdf(tpos.x, tpos.z + e) - _arena.sdf(tpos.x, tpos.z - e)).normalized()
			flat -= n * (s - 2.5)
			tpos.x = flat.x
			tpos.z = flat.y
		tpos.y = maxf(tpos.y, _arena.height_at(tpos.x, tpos.z) + 1.3)

	if _first:
		_pos = tpos
		_look = tlook
		_first = false
	var k := minf(1.0, 1.0 - exp(-delta * 5.0))
	var k2 := minf(1.0, k * 1.5)
	_pos += (tpos - _pos) * k
	_look += (tlook - _look) * k2
	look_at_from_position(_pos, _look, Vector3.UP)
