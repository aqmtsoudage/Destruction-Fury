extends Node
## Autoload "Controls" : déclare les actions clavier et regroupe clavier + tactile.
## Le reste du jeu lit uniquement steer(), throttle(), brake(), handbrake().
## Comme le jeu web : C ou V change de vue, Échap ou P met en pause, M coupe la musique,
## E ou Maj utilise l'objet (Nawak). Le clavier est détecté (kb) : les commandes tactiles
## se cachent dès qu'on conduit au clavier et reviennent au premier toucher de l'écran.

signal kb_changed
signal music_toggled

## Valeurs écrites par l'interface tactile (scripts/ui/touch_controls.gd).
var touch_steer := 0.0
var touch_throttle := false
var touch_brake := false
var touch_handbrake := false
var touch_use := false        # bouton OBJET (Nawak) : un appui, lu et remis à false par main.gd

## Clavier en cours d'utilisation (body.kb du jeu web). Vrai au départ sur ordinateur
## (souris et clavier), faux sur téléphone et tablette.
var kb := _has_kb()

const ACTIONS := {
	# Touches physiques : W/A/S/D sur un clavier QWERTY = Z/Q/S/D sur un clavier AZERTY.
	"accelerate": [KEY_UP, KEY_W],
	"brake": [KEY_DOWN, KEY_S],
	"steer_left": [KEY_LEFT, KEY_A],
	"steer_right": [KEY_RIGHT, KEY_D],
	"handbrake": [KEY_SPACE],
	"camera": [KEY_C, KEY_V],
	"pause": [KEY_ESCAPE, KEY_P],
	"music": [KEY_M],
	"use_item": [KEY_E, KEY_SHIFT],   # objet du mode Nawak
}
## Touches de conduite qui signalent le clavier (GK du jeu web : flèches, W A S D Z Q, Espace).
const DRIVE_KEYS := [KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_W, KEY_A, KEY_S, KEY_D, KEY_Z, KEY_Q, KEY_SPACE]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for action in ACTIONS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for key in ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.is_pressed() and DRIVE_KEYS.has((event as InputEventKey).physical_keycode):
		_set_kb(true)
	elif event is InputEventScreenTouch and event.is_pressed():
		_set_kb(false)


func _set_kb(v: bool) -> void:
	if kb != v:
		kb = v
		kb_changed.emit()


func _unhandled_input(event: InputEvent) -> void:
	# M : musique oui / non, partout (comme le bouton Musique de la pause).
	if event.is_action_pressed("music") and not event.is_echo():
		toggle_music()


func toggle_music() -> void:
	SaveGame.set_pref("music", not bool(SaveGame.pref("music")))
	Sound.set_music(bool(SaveGame.pref("music")))
	music_toggled.emit()


## Braquage de -1 (gauche) à 1 (droite) : le clavier l'emporte sur le volant tactile.
func steer() -> float:
	var l := Input.is_action_pressed("steer_left")
	var r := Input.is_action_pressed("steer_right")
	if l or r:
		return (1.0 if r else 0.0) - (1.0 if l else 0.0)
	return clampf(touch_steer, -1.0, 1.0)


## Pédales visées (0 ou 1) ; main.gd les fait monter et descendre à 14 par seconde.
func throttle() -> float:
	return 1.0 if (Input.is_action_pressed("accelerate") or touch_throttle) else 0.0


func brake() -> float:
	return 1.0 if (Input.is_action_pressed("brake") or touch_brake) else 0.0


func handbrake() -> bool:
	return Input.is_action_pressed("handbrake") or touch_handbrake


## Remet les commandes tactiles à zéro (pause, fin de match).
func release_touch() -> void:
	touch_steer = 0.0
	touch_throttle = false
	touch_brake = false
	touch_handbrake = false
	touch_use = false


## Clavier et souris au départ ? Navigateur (export Web) : même test que le jeu web
## (« (hover:hover) and (pointer:fine) ») ; sinon, faux sur téléphone et tablette.
static func _has_kb() -> bool:
	if OS.has_feature("web"):
		return bool(JavaScriptBridge.eval("matchMedia('(hover:hover) and (pointer:fine)').matches", true))
	return not (OS.has_feature("mobile") or OS.get_name() == "Android" or OS.get_name() == "iOS")
