extends Node
## Regroupe les commandes du joueur, qu'elles viennent du clavier ou de l'écran tactile.
## Chargé automatiquement au démarrage (voir Projet > Paramètres > Autoload).
## La voiture lit seulement : steer, throttle, brake, handbrake.

var steer := 0.0       # -1 = gauche, +1 = droite
var throttle := 0.0    # 0..1
var brake := 0.0       # 0..1 (marche arrière quand on est arrêté)
var handbrake := false

# Valeurs écrites par l'interface tactile (scripts/hud.gd).
var touch_steer := 0.0
var touch_throttle := false
var touch_brake := false
var touch_handbrake := false


func _physics_process(_delta: float) -> void:
	var key_steer := Input.get_axis("steer_left", "steer_right")
	steer = clampf(key_steer + touch_steer, -1.0, 1.0)
	throttle = 1.0 if (Input.is_action_pressed("throttle") or touch_throttle) else 0.0
	brake = 1.0 if (Input.is_action_pressed("brake") or touch_brake) else 0.0
	handbrake = Input.is_action_pressed("handbrake") or touch_handbrake
