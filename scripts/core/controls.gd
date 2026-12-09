extends Node
## Autoload "Controls" : déclare les actions clavier et regroupe clavier + tactile.
## Le reste du jeu lit uniquement steer(), throttle(), brake(), handbrake().

## Valeurs écrites par l'interface tactile (scripts/ui/touch_controls.gd).
var touch_steer := 0.0
var touch_throttle := false
var touch_brake := false
var touch_handbrake := false

const ACTIONS := {
	# Touches physiques : W/A/S/D sur un clavier QWERTY = Z/Q/S/D sur un clavier AZERTY.
	"accelerate": [KEY_UP, KEY_W],
	"brake": [KEY_DOWN, KEY_S],
	"steer_left": [KEY_LEFT, KEY_A],
	"steer_right": [KEY_RIGHT, KEY_D],
	"handbrake": [KEY_SPACE],
	"camera": [KEY_C],
	"pause": [KEY_ESCAPE],
	"reset_car": [KEY_R],
	"use_item": [KEY_E, KEY_SHIFT],   # objet du mode Nawak
}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for action in ACTIONS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for key in ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)


## Braquage de -1 (gauche) à 1 (droite).
func steer() -> float:
	var k := Input.get_axis("steer_left", "steer_right")
	return clampf(k + touch_steer, -1.0, 1.0)


func throttle() -> float:
	return 1.0 if (Input.is_action_pressed("accelerate") or touch_throttle) else 0.0


func brake() -> float:
	return 1.0 if (Input.is_action_pressed("brake") or touch_brake) else 0.0


func handbrake() -> bool:
	return Input.is_action_pressed("handbrake") or touch_handbrake
