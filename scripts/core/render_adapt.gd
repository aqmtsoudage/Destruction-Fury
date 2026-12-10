class_name RenderAdapt
extends Node
## Résolution adaptative du jeu web (adapt, reference/web/index.html l. 2390) : pendant le jeu,
## le temps moyen des images est mesuré par fenêtres de 0,75 s et Quality.adapt() baisse ou
## remonte la résolution (utile surtout sur les écrans Retina : voir Quality.init_dpr).

var _acc := 0.0
var _n := 0


func _ready() -> void:
	name = "ResolutionAdaptative"


func _process(dt: float) -> void:
	var m := get_parent() as Main
	var play := m != null and (m.state == Main.State.COUNT or m.state == Main.State.PLAY or m.state == Main.State.DEAD)
	if not play or dt <= 0.0:
		_acc = 0.0
		_n = 0
		return
	_acc += dt
	_n += 1
	if _acc < 0.75:
		return
	var avg := _acc / _n
	_acc = 0.0
	_n = 0
	if Quality.adapt(avg):
		get_viewport().scaling_3d_scale = Quality.res_scale()
