class_name CarCamera
extends Camera3D
## Caméra qui suit la voiture. 4 vues (touche C ou bouton CAM) :
## 0 poursuite, 1 proche, 2 aérienne éloignée, 3 cockpit. Distances reprises du jeu web.

const NAMES := ["Poursuite", "Proche", "Aérienne", "Cockpit"]

var target: Car
var arena: Arena
var mode := 0
var shake := 0.0          # secousse (explosions du mode Nawak), retombe toute seule
var _pos := Vector3.ZERO
var _look := Vector3.ZERO
var _heading := 0.0
var _ready_once := false


func _ready() -> void:
	# La caméra bouge à chaque image (et non à chaque pas de physique) : pas d'interpolation pour elle.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	near = 0.1
	far = 600.0
	fov = 60.0


func next_mode() -> void:
	mode = (mode + 1) % 4
	if target:
		target.set_interior_visible(mode == 3)


## Change de voiture suivie (mode spectateur).
func set_target(c: Car) -> void:
	if target == c:
		return
	if target:
		target.set_interior_visible(false)
	target = c
	_ready_once = false
	if target:
		target.set_interior_visible(mode == 3)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("camera"):
		next_mode()


func _process(dt: float) -> void:
	if not target:
		return
	var tb := target.get_global_transform_interpolated()
	var fwd := tb.basis.z
	var h := atan2(fwd.x, fwd.z)
	if not _ready_once:
		_heading = h
	_heading = lerp_angle(_heading, h, 1.0 - exp(-dt * 6.0))
	var portrait := get_viewport().get_visible_rect().size.y > get_viewport().get_visible_rect().size.x

	if mode == 3:
		fov = 76.0
		var eye := tb * target.eye_position()
		var look := tb * (target.eye_position() + Vector3(0.0, -0.3, 12.0))
		global_position = eye
		look_at(look, tb.basis.y)
		_pos = eye
		_look = look
		_ready_once = true
		return

	var t: Dictionary = VehicleTypes.TYPES[target.type_id]
	var L: float = t["L"]
	var H: float = t["H"]
	var dist: float = [L * 1.05 + 5.2, L * 0.7 + 3.4, 17.0][mode]
	var hg: float = [2.4 + H * 1.1, 1.7 + H * 0.7, 25.0][mode]
	if portrait:
		dist *= 1.3
		hg *= 1.25
	fov = (84.0 if portrait else 72.0) if mode == 2 else (74.0 if portrait else 60.0)
	var c := tb.origin
	var tp := Vector3(c.x - sin(_heading) * dist, c.y + hg, c.z - cos(_heading) * dist)
	var la := 0.0 if mode == 2 else 4.0
	var lp := Vector3(c.x + sin(_heading) * la, c.y + (0.0 if mode == 2 else 0.9), c.z + cos(_heading) * la)
	if arena:
		# Reste dans l'arène et au-dessus du sol.
		var s := arena.sdf(tp.x, tp.z)
		if s > 2.5:
			var n := arena.sdf_normal(tp.x, tp.z)
			tp.x -= n.x * (s - 2.5)
			tp.z -= n.y * (s - 2.5)
		tp.y = maxf(tp.y, arena.height_at(tp.x, tp.z) + 1.3)
	if not _ready_once:
		_pos = tp
		_look = lp
		_ready_once = true
	var k := 1.0 - exp(-dt * 10.0)
	_pos = _pos.lerp(tp, k)
	_look = _look.lerp(lp, 1.0 - exp(-dt * 14.0))
	global_position = _pos
	if _pos.distance_to(_look) > 0.01:
		look_at(_look, Vector3.UP)
	if shake > 0.01:
		global_position += Vector3(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * shake * 0.35
		shake *= exp(-dt * 6.0)
