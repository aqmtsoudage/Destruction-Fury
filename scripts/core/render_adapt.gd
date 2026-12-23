class_name RenderAdapt
extends Node
## Résolution automatique du jeu web (adapt, docs/index.html) : pendant le jeu, sur la durée médiane d'image par tranche de
## 0,75 s (un à-coup isolé ne compte pas). Deux tranches lentes : elle baisse d'un cran (0,25), puis d'un cran par tranche.
## Arrivée au plus bas sans gain (écran bloqué à 30 images/s, processeur à la traîne) : baisser ne sert à rien, elle revient
## où elle était ; _cap garde cette durée, qui devient la référence. Un cran trop lourd est retenté après 20 s, puis 40, 80 et
## 160 s au plus. Utile surtout sur les écrans Retina (Quality.init_dpr) ; coupée sur un écran tactile.

const WINDOW := 0.75
const STEP := 0.25

var _l := PackedFloat64Array()      # durées d'image de la tranche (s)
var _acc := 0.0
var _last := 0                      # heure de l'image précédente (µs)
var _t := 0.0                       # temps de jeu mesuré
var _ok := 0                        # tranches rapides de suite
var _bad := 0                       # tranches lentes de suite
var _cap := 0.0                     # durée que baisser n'améliore pas (0 : aucune)
var _start := []                    # essai de baisse en cours : [résolution de départ, durée de départ]
var _prev := 0.0                    # durée avant le dernier cran
var _up := -99.0                    # heure du dernier cran remonté
var _ceil_t := 0.0                  # heure où le plafond est levé
var _wait := 20.0                   # délai avant de retenter un cran
var _hold := 0.0                    # pas de nouvel essai avant cette heure


func _ready() -> void:
	name = "ResolutionAdaptative"


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	var dt := (now - _last) * 1e-6
	_last = now
	var m := get_parent() as Main
	var play := m != null and (m.state == Main.State.COUNT or m.state == Main.State.PLAY or m.state == Main.State.DEAD)
	if not play or dt > 1.0 or Quality.touch:
		_l.clear()
		_acc = 0.0
		_bad = 0
		return
	_l.append(dt)
	_acc += dt
	_t += dt
	if _acc < WINDOW:
		return
	_l.sort()
	var med := _l[_l.size() >> 1]
	_l.clear()
	_acc = 0.0
	if step(med):
		get_viewport().scaling_3d_scale = Quality.res_scale()


## Une tranche de durée médiane m (s) : true si la résolution (Quality.dpr) a changé.
func step(m: float) -> bool:
	if _cap > 0.0 and m < _cap * 0.85:
		_cap = 0.0
	if _t >= _ceil_t:
		Quality.dpr_ceil = Quality.dpr_max
	var slow := m > maxf(0.022, _cap * 1.15)
	var ok := m < maxf(0.0175, _cap * 1.06)
	if slow and Quality.dpr > 1.0:
		_ok = 0
		if _start.is_empty():
			_bad += 1
			if _bad < 2 or _t < _hold:
				return false
			_start = [Quality.dpr, m]
			_wait = minf(160.0, _wait * 2.0) if _t - _up < 8.0 else 20.0
			Quality.dpr_ceil = Quality.dpr - 0.01
			_ceil_t = _t + _wait
		_prev = m
		Quality.dpr = maxf(1.0, Quality.dpr - STEP)
		return true
	var back := false
	if slow and not _start.is_empty():
		if m > float(_start[1]) * 0.9:
			_cap = m
			Quality.dpr = _start[0]
			Quality.dpr_ceil = Quality.dpr_max
			_hold = _t + 30.0
			back = true
		elif m > _prev * 0.93:
			_cap = m
	_start = []
	_bad = 0
	if not ok:
		_ok = 0
		return back
	if Quality.dpr + STEP <= Quality.dpr_ceil + 1e-6:
		_ok += 1
		if _ok >= 4:
			_ok = 0
			_up = _t
			Quality.dpr = minf(Quality.dpr_ceil, Quality.dpr + STEP)
			return true
	return back
