class_name Tsunami
extends Node
## Pacific Fury : le tsunami, une fois par match (réglages CoteData.TSU, tools/cote_plan.py).
## - Après TSU[0] secondes de jeu : « L'EAU SE RETIRE ! », puis « ALERTE TSUNAMI ! ». Sirène, la mer recule jusqu'aux
##   bouées en DRAW_T secondes, la vague approche pendant TSU[1] secondes.
## - Elle déferle : la mer monte au niveau TSU[2] et court sur le sable (TSU[3] mètres sur la plage nue).
##   Tout véhicule dont le sol passe sous l'eau quand le front l'atteint est emporté : éliminé, entraîné au large,
##   puis caché et éteint au bout de TSU[7] secondes. La dalle rocheuse et le haut de la plage restent au sec.
## - L'eau se retire, la partie continue. L'IA quitte le rivage dès l'alerte et n'y revient qu'après le reflux.
## L'océan et le sol reçoivent le même état (CoteDecor.set_tsunami) ; ni simulation d'eau ni collision.
## Mêmes règles, mêmes temps et mêmes formules que tsuState, tsuStep et tsuPose dans docs/index.html.

const MARGIN := 6.0            # IA : marge gardée au-delà de la portée de la vague (m)
const DRAW_T := 5.0            # durée du retrait de la mer (s)
const CALL_T := 1.1            # « ALERTE TSUNAMI ! » suit « L'EAU SE RETIRE ! » (durée du grand texte, s)

static var inst: Tsunami

var main: Main
var arena: Arena
var t := 0.0                   # temps de jeu (s), décompte exclu
var phase := 0                 # 0 calme, 1 alerte, 2 inondation, 3 reflux, 4 terminé
var front := 9999.0            # position du front (m au large, négative sur la plage)
var _swept: Array[Dictionary] = []     # véhicules emportés : car, t (prise), xf (pose à la prise), side, top
var _spray := 0.0


func _init(p_main: Main, p_arena: Arena) -> void:
	main = p_main
	arena = p_arena
	name = "Tsunami"
	inst = self


func _exit_tree() -> void:
	if inst == self:
		inst = null


## État de la mer à l'instant t (s de jeu) : [phase, niveau devant le front, niveau derrière, position du front (m au
## large), crête, écume]. La vague grossit en approchant, s'écroule en courant sur le sable, puis se retire.
static func state(t: float) -> PackedFloat32Array:
	var T: Array = CoteData.TSU
	var a: float = t - float(T[0])
	if a < 0.0:
		return PackedFloat32Array([0.0, 0.0, 0.0, 9999.0, 0.0, 0.0])
	var lvl: float = T[2]
	var draw: float = T[4]
	var k: float = a - float(T[1])
	var reach: float = float(T[3]) + 4.0
	if k < 0.0:
		var s0: float = -k * float(T[9])
		var g := smoothstep(0.0, 2.5, a)                # la vague se lève au large, sans à-coup
		return PackedFloat32Array([1.0, draw * smoothstep(0.0, DRAW_T, a), lerpf(lvl, 0.9, smoothstep(0.0, 60.0, s0)) * g, s0,
			float(T[8]) * (0.1 + 0.9 * smoothstep(-18.0, 4.0, s0)) * (0.35 + 0.65 * (1.0 - smoothstep(40.0, 300.0, s0))) * g, g])
	if k < float(T[5]):
		var e := 1.0 - pow(1.0 - minf(k / (2.0 * reach / float(T[9])), 1.0), 2.0)       # arrive à T[9], s'arrête à reach
		return PackedFloat32Array([2.0, draw * (1.0 - e), lvl, -reach * e, float(T[8]) * (0.1 + 0.9 * smoothstep(-18.0, 4.0, -reach * e)) * (1.0 - e * e * e), 1.0])
	var r: float = k - float(T[5])
	if r < float(T[6]):
		var e := smoothstep(0.0, float(T[6]), r)
		return PackedFloat32Array([3.0, 0.0, lvl * (1.0 - e), -reach, 0.0, 1.0 - e])
	return PackedFloat32Array([4.0, 0.0, 0.0, 9999.0, 0.0, 0.0])


## Niveau atteint par l'eau (m) en x, à d m du rivage (positif vers la plage) : la vague se brise au bord de la dalle
## rocheuse de l'est, où l'eau monte moins (tsu_level de tools/cote_plan.py, tsu_at des shaders).
static func level(x: float, d: float) -> float:
	return lerpf(float(CoteData.TSU[2]), float(CoteData.TSU[10]), smoothstep(66.0, 80.0, x) * smoothstep(-2.0, 1.0, d))


## Vrai si le sol en (x, z) passe sous l'eau du tsunami : bande du rivage, sous le niveau atteint.
static func floods(ar: Arena, x: float, z: float) -> bool:
	var d := z - CoteData.shore_z(x)
	return d < float(CoteData.TSU[3]) + 4.0 and ar.height_at(x, z) < level(x, d)


## Pose d'un véhicule emporté, k secondes après sa prise : soulevé à peine, poussé d'un mètre vers la plage puis tiré au
## large, il s'enfonce aussitôt, pique du nez et se couche.
static func pose(xf: Transform3D, k: float, side: float, top: float) -> Transform3D:
	var up := maxf(xf.origin.y, 0.0)                                                  # pris haut sur la plage : tiré plus fort
	var b := xf.basis * Basis(Vector3.UP, side * 0.12 * k) * Basis(Vector3(0.0, 0.0, 1.0), side * 0.5 * smoothstep(0.3, 4.0, k)) \
		* Basis(Vector3(1.0, 0.0, 0.0), 0.3 * smoothstep(1.0, 5.0, k))
	return Transform3D(b, xf.origin + Vector3(side * 0.3 * k, 0.12 * smoothstep(0.0, 0.4, k) - (top + 0.6 + up) * smoothstep(0.3, 4.2, k), 2.6 * k - (1.6 + up) * k * k))


## Vrai si la vague a atteint ce véhicule : le front l'a dépassé et son sol est sous l'eau.
func reached(c: Car) -> bool:
	if phase != 1 and phase != 2:
		return false
	var p := c.global_position
	return CoteData.shore_z(p.x) - p.z > front - 1.0 and floods(arena, p.x, p.z)


## IA : z en deçà duquel on ne roule plus tant que la vague menace (alerte, inondation, reflux) ; -INF sinon. Sur la
## dalle rocheuse, quelques mètres suffisent.
func limit(x: float) -> float:
	return CoteData.shore_z(x) + lerpf(float(CoteData.TSU[3]), 2.0, smoothstep(72.0, 80.0, x)) + MARGIN if phase >= 1 and phase <= 3 else -INF


## Emporte un véhicule : éliminé s'il roulait encore, ni solide ni simulé (Car.sweep), déplacé ici ; après Car.FELL_T il se cache
## et s'endort, comme sous la glace d'Alaska.
func sweep(c: Car) -> void:
	if c.drowned:
		return
	var xf := c.global_transform
	c.sweep()
	var ty: Dictionary = VehicleTypes.TYPES[c.type_id]
	_swept.append({"car": c, "t": t, "xf": xf, "side": 1.0 if randf() < 0.5 else -1.0, "top": float(ty["ride"]) + float(ty["H"])})
	_splash(xf.origin, 26)


## Ligne du HUD pendant l'alerte : [texte, vrai si le joueur est dans la bande inondable].
func hud_line(p: Car) -> Array:
	if phase != 1:
		return ["", false]
	var left := maxi(0, ceili(float(CoteData.TSU[0]) + float(CoteData.TSU[1]) - t))
	if p == null or not p.alive:
		return ["Tsunami : %d s" % left, false]
	var pos := p.global_position
	var bad := floods(arena, pos.x, pos.z)
	return ["Tsunami : %d s · %s" % [left, "QUITTE LE RIVAGE" if bad else "à l'abri"], bad]


func _physics_process(dt: float) -> void:
	var st := main.state
	if st == Main.State.MENU or st == Main.State.COUNT or (phase >= 4 and _swept.is_empty()):
		return
	if phase == 0 and (st == Main.State.END or st == Main.State.OVER):
		return                  # match terminé avant l'alerte : pas de vague sur l'écran des résultats
	t += dt
	var s := state(t)
	var ph := int(s[0])
	front = s[3]
	if ph != phase:
		if phase < 1 and ph >= 1:
			_alert()
		if phase < 2 and ph >= 2:
			_impact()
		phase = ph
	var call_t: float = float(CoteData.TSU[0]) + CALL_T
	if t >= call_t and t - dt < call_t and st != Main.State.END and st != Main.State.OVER:
		main.announce("ALERTE TSUNAMI !", "")
	if arena.decor and arena.decor.cote:
		arena.decor.cote.set_tsunami(Vector4(s[1], s[2], s[3], s[4]), s[5])
	# La vague prend les véhicules calculés ici et toutes les épaves ; les véhicules encore en course des autres
	# ordinateurs le sont à leur élimination (main.gd).
	if phase == 1 or phase == 2:
		for c in main.cars:
			if not c.drowned and not (c.alive and c.remote) and reached(c):
				sweep(c)
	if phase == 2:
		_surf(dt)
	for i in range(_swept.size() - 1, -1, -1):
		var w: Dictionary = _swept[i]
		var c: Car = w["car"]
		var k := t - float(w["t"])
		if not is_instance_valid(c):
			_swept.remove_at(i)
		elif k >= float(CoteData.TSU[7]):
			_swept.remove_at(i)        # sous l'eau : la voiture se cache et s'endort (Car._physics_process)
		else:
			var xf: Transform3D = w["xf"]
			c.global_transform = pose(xf, k, w["side"], w["top"])
			if k < 2.6 and randf() < 0.55:       # l'eau bouillonne autour de lui
				_splash(Vector3(c.global_position.x, maxf(xf.origin.y, 0.0), c.global_position.z), 1)


func _alert() -> void:
	Sound.siren()
	if main.state != Main.State.END and main.state != Main.State.OVER:
		main.announce("L'EAU SE RETIRE !", "Tsunami dans %d s : monte sur la roche ou file au fond de la plage" % roundi(float(CoteData.TSU[1])))


func _impact() -> void:
	Sound.wave()
	if main.state != Main.State.END and main.state != Main.State.OVER:
		main.announce("TSUNAMI !", "")


## Gerbe d'écume (particules de boue, en blanc).
func _splash(pos: Vector3, n: int) -> void:
	var fx := Fx.inst
	if fx == null or fx.mud == null:
		return
	for i in n:
		var a := randf() * TAU
		var v := randf_range(1.5, 5.0)
		var c := randf_range(0.86, 1.0)
		fx.mud.emit(pos + Vector3(cos(a) * 1.2, 0.3, sin(a) * 1.2), Vector3(cos(a) * v, randf_range(3.0, 7.5), sin(a) * v + 3.0),
			randf_range(0.6, 1.2), randf_range(0.09, 0.22), 0.0, Color(c, c, c, 1.0), 9.8)


## Embruns du front qui court sur le sable, devant la caméra.
func _surf(dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or front < -float(CoteData.TSU[3]) - 3.0:
		return
	_spray += dt * 140.0
	while _spray >= 1.0:
		_spray -= 1.0
		var x := clampf(cam.global_position.x + randf_range(-45.0, 45.0), -105.0, 105.0)
		var z := CoteData.shore_z(x) - front
		if arena.height_at(x, z) < level(x, -front) + 0.15:
			_splash(Vector3(x, maxf(arena.height_at(x, z), 0.0), z), 1)
