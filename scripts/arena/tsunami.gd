class_name Tsunami
extends Node
## Pacific Fury : le tsunami, une fois par match (réglages CoteData.TSU, tools/cote_plan.py).
## - Après TSU[0] secondes de jeu : « L'EAU SE RETIRE ! », puis « ALERTE TSUNAMI ! ». Sirène, la mer recule jusqu'aux
##   bouées en DRAW_T secondes, la vague approche pendant TSU[1] secondes.
## - Elle grimpe la face de la dune, déferle sur son bord, passe par-dessus tout le plateau et finit au fond (TSU[3] mètres
##   de chemin) ; elle arrache le front de mer et le camp (CoteDecor, pièces de cote_decor_data.gd). Deux cartes de tools/cote_plan.py font la règle : la distance au bord de l'inondation (FLOOD_E, positive
##   du côté de l'eau) et le chemin parcouru par l'eau depuis le rivage (FLOOD_A, l'ordre d'arrivée).
##   Tout véhicule du côté de l'eau quand le front l'atteint est emporté : éliminé, entraîné par le courant, puis caché
##   et éteint au bout de TSU[7] secondes. Deux refuges restent au sec : le plateau de l'hôtel et la dune verte.
## - L'eau se retire, la partie continue. L'IA gagne le sec dès l'alerte et n'en sort qu'après le reflux.
## L'océan, le sol et la grande vague (CoteVague) reçoivent le même état (CoteDecor.set_tsunami) ; ni simulation d'eau ni
## collision.
## Mêmes règles, mêmes temps et mêmes formules que tsuState, tsuStep et tsuPose dans docs/index.html.

const MARGIN := 6.0            # IA : marge gardée au-delà du bord de l'inondation (m)
const DRAW_T := 5.0            # durée du retrait de la mer (s)
const CALL_T := 1.1            # « ALERTE TSUNAMI ! » suit « L'EAU SE RETIRE ! » (durée du grand texte, s)
const FALL := 2.3              # la lèvre touche le sol à cette heure du profil (FALL de tools/cote_vague.py)
const EBB := 50.0              # reflux : longueur sur laquelle l'eau baisse, du fond de la plage vers la mer (m)

static var inst: Tsunami
static var _me := PackedFloat32Array()     # distance au bord (m), carte FLOOD_E
static var _ma := PackedFloat32Array()     # chemin de l'eau (m), carte FLOOD_A

var main: Main
var arena: Arena
var t := 0.0                   # temps de jeu (s), décompte exclu
var phase := 0                 # 0 calme, 1 alerte, 2 inondation, 3 reflux, 4 terminé
var front := 9999.0            # position du front (m au large ; sur la plage, moins le chemin parcouru)
var _swept: Array[Dictionary] = []     # véhicules emportés : car, t (prise), xf (pose à la prise), side, top
var _spray := 0.0
var _fog := 0.0
var _rim: Array[PackedVector2Array] = []   # points inondés rangés par mètre de chemin : embruns du front


func _init(p_main: Main, p_arena: Arena) -> void:
	main = p_main
	arena = p_arena
	name = "Tsunami"
	inst = self


func _exit_tree() -> void:
	if inst == self:
		inst = null


## Lit les deux cartes (CoteData.FLOOD_B64), une fois pour toutes.
static func _load() -> void:
	var raw := Marshalls.base64_to_raw(CoteData.FLOOD_B64)
	var ne := int(CoteData.FLOOD_E[2]) * int(CoteData.FLOOD_E[3])
	var na := int(CoteData.FLOOD_A[2]) * int(CoteData.FLOOD_A[3])
	_me.resize(ne)
	_ma.resize(na)
	for i in ne:
		var q := raw[i] - 127
		_me[i] = float(q * absi(q)) / 16129.0 * CoteData.FLOOD_EM
	for i in na:
		_ma[i] = float(raw[ne + i * 2] * 256 + raw[ne + i * 2 + 1]) / 100.0 - 40.0


static func _map(m: PackedFloat32Array, g: Array, x: float, z: float) -> float:
	var nx := int(g[2])
	var fx := clampf((x - float(g[0])) / float(g[4]), 0.0, nx - 1.001)
	var fz := clampf((z - float(g[1])) / float(g[4]), 0.0, float(g[3]) - 1.001)
	var i := int(fx)
	var j := int(fz)
	var k := j * nx + i
	return lerpf(lerpf(m[k], m[k + 1], fx - i), lerpf(m[k + nx], m[k + nx + 1], fx - i), fz - j)


## Distance (m) au bord de l'inondation : positive là où l'eau vient, négative au sec.
static func edge(x: float, z: float) -> float:
	if _me.is_empty():
		_load()
	return _map(_me, CoteData.FLOOD_E, x, z)


## Chemin (m) parcouru par l'eau depuis le rivage pour arriver ici ; négatif au large.
static func path(x: float, z: float) -> float:
	if _ma.is_empty():
		_load()
	return _map(_ma, CoteData.FLOOD_A, x, z)


## Sens du courant qui monte (unitaire) : vers la plage au bord de l'eau, puis le long du couloir et du fond.
static func flow(x: float, z: float) -> Vector2:
	var d := Vector2(path(x + 2.0, z) - path(x - 2.0, z), path(x, z + 2.0) - path(x, z - 2.0))
	return d.normalized() if d.length_squared() > 0.01 else Vector2(0.0, 1.0)


## Épaisseur d'eau (m) au plus fort de l'inondation, à e m du bord : nulle au bord, TSU[2] au milieu de la plage.
static func depth(e: float) -> float:
	return float(CoteData.TSU[2]) * (1.0 - exp(-e / 9.0)) if e > 0.0 else maxf(e * 0.156, -0.5)


## État de la mer à l'instant t (s de jeu) : [phase, niveau devant le front, niveau derrière, position du front (m au
## large ; sur la plage, moins le chemin parcouru), bourrelet de la nappe (m), écume, queue du reflux (m de chemin),
## hauteur de la grande vague (m), son heure dans le profil (s depuis le départ de la lèvre, négative avant), sa part (0 à 1)].
## La vague grandit et se dresse en approchant ; sa lèvre part sur la face de la dune, tombe en 2,7 s sur son bord, puis le
## bourrelet d'écume traverse le plateau en perdant peu à peu sa hauteur. Au fond, la nappe continue seule. L'eau se retire, le
## fond de la plage d'abord.
static func state(t: float) -> PackedFloat32Array:
	var T: Array = CoteData.TSU
	var a: float = t - float(T[0])
	if a < 0.0:
		return PackedFloat32Array([0.0, 0.0, 0.0, 9999.0, 0.0, 0.0, 9999.0, 0.0, 0.0, 0.0])
	var lvl: float = T[2]
	var draw: float = T[4]
	var k: float = a - float(T[1])
	var reach: float = float(T[3]) + 4.0
	if k < 0.0:
		var s0: float = -k * float(T[9])
		var g := smoothstep(0.0, 2.5, a)                # la vague se lève au large, sans à-coup
		return PackedFloat32Array([1.0, draw * smoothstep(0.0, DRAW_T, a), lerpf(lvl, 0.9, smoothstep(0.0, 60.0, s0)) * g, s0,
			0.0, g, 9999.0, float(T[8]) * (0.34 + 0.66 * (1.0 - smoothstep(35.0, 210.0, s0))) * g, (k - float(T[10])) * float(T[11]), 1.0])
	if k < float(T[5]):
		var e := 1.0 - pow(1.0 - minf(k / (1.4 * reach / float(T[9])), 1.0), 1.4)      # arrive à T[9], s'arrête à reach
		var d := reach * e
		return PackedFloat32Array([2.0, draw * (1.0 - smoothstep(0.0, 40.0, d)), lvl, -d,
			2.0 * smoothstep(96.0, 126.0, d) * (1.0 - pow(e, 6.0)), 1.0, 9999.0, float(T[8]) * (1.0 - 0.62 * smoothstep(40.0, 150.0, d)),
			(k - float(T[10])) * float(T[11]), 1.0 - smoothstep(116.0, 140.0, d)])
	var r: float = k - float(T[5])
	if r < float(T[6]):
		var e := smoothstep(0.0, float(T[6]), r)
		var tail := lerpf(reach, -EBB, e)
		return PackedFloat32Array([3.0, 0.0, lvl * (1.0 - clampf(-tail / EBB, 0.0, 1.0)), -reach, 0.0, 1.0 - e, tail, 0.0, 0.0, 0.0])
	return PackedFloat32Array([4.0, 0.0, 0.0, 9999.0, 0.0, 0.0, 9999.0, 0.0, 0.0, 0.0])


## Vrai si l'eau du tsunami vient en (x, z).
static func floods(x: float, z: float) -> bool:
	return edge(x, z) > 0.0


## Vrai si la vague a atteint ce véhicule : le front l'a dépassé et l'eau monte jusqu'à lui.
func reached(c: Car) -> bool:
	if phase != 1 and phase != 2:
		return false
	var p := c.global_position
	return -path(p.x, p.z) > front - 1.0 and floods(p.x, p.z)


## IA : vrai si l'on est trop près de l'eau, ou si l'élan (v, m/s) y mène, tant que la vague menace (alerte, inondation,
## reflux).
func threat(p: Vector2, v: Vector2) -> bool:
	return phase >= 1 and phase <= 3 and maxf(edge(p.x, p.y), edge(p.x + v.x * 1.1, p.y + v.y * 1.1)) > -MARGIN


## IA : direction (unitaire) du sec le plus proche.
static func away(x: float, z: float) -> Vector2:
	# Sous l'hôtel : le long du pied du talus, pas dedans.
	if x < float(CoteData.RAVIN[2]) + 6.0 and z < float(CoteData.RAVIN[1]) - 1.0:
		return Vector2(0.97, -0.24 if z > float(CoteData.RAVIN[0]) - 8.0 else 0.0)
	var d := Vector2(edge(x - 2.0, z) - edge(x + 2.0, z), edge(x, z - 2.0) - edge(x, z + 2.0))
	return d.normalized() if d.length_squared() > 0.04 else Vector2(0.0, 1.0)


## IA : but ramené au sec pendant la menace (cible dans l'eau : on l'attend au bord).
func dry(goal: Vector2) -> Vector2:
	for i in 4:
		var e := edge(goal.x, goal.y) + MARGIN + 2.0
		if phase < 1 or phase > 3 or e <= 0.0:
			break
		goal += away(goal.x, goal.y) * e
	return Vector2(minf(goal.x, float(CoteData.ZONE[0]) - 5.0), goal.y)        # cible en zone militaire : on l'attend à la ligne


## Emporte un véhicule : éliminé s'il roulait encore, ni solide ni simulé (Car.sweep), déplacé ici ; après Car.FELL_T il se cache
## et s'endort, comme sous la glace d'Alaska.
func sweep(c: Car) -> void:
	if c.drowned:
		return
	var xf := c.global_transform
	c.sweep()
	var ty: Dictionary = VehicleTypes.TYPES[c.type_id]
	_swept.append({"car": c, "t": t, "xf": xf, "p": Vector2(xf.origin.x, xf.origin.z), "g": xf.origin.y - arena.height_at(xf.origin.x, xf.origin.z),
		"side": 1.0 if randf() < 0.5 else -1.0, "top": float(ty["ride"]) + float(ty["H"])})
	_splash(xf.origin, 26)


## Déplace un véhicule emporté, k secondes après sa prise : soulevé à peine, poussé d'un mètre par le flot puis tiré vers la
## mer par le même chemin, il s'enfonce aussitôt, pique du nez et se couche.
func _drift(w: Dictionary, k: float, dt: float) -> void:
	var xf: Transform3D = w["xf"]
	var side: float = w["side"]
	var p: Vector2 = w["p"]
	var f := flow(p.x, p.y)
	p += (f * (2.6 - 4.4 * k) + Vector2(f.y, -f.x) * side * 0.3) * dt
	w["p"] = p
	var b := xf.basis * Basis(Vector3.UP, side * 0.12 * k) * Basis(Vector3(0.0, 0.0, 1.0), side * 0.5 * smoothstep(0.3, 4.0, k)) \
		* Basis(Vector3(1.0, 0.0, 0.0), 0.3 * smoothstep(1.0, 5.0, k))
	var c: Car = w["car"]
	c.global_transform = Transform3D(b, Vector3(p.x, arena.height_at(p.x, p.y) + float(w["g"]) + 0.12 * smoothstep(0.0, 0.4, k)
		- (float(w["top"]) + 0.6) * smoothstep(0.3, 4.2, k), p.y))


## Ligne du HUD pendant l'alerte : [texte, vrai si le joueur est dans la zone inondable].
func hud_line(p: Car) -> Array:
	if phase != 1:
		return ["", false]
	var left := maxi(0, ceili(float(CoteData.TSU[0]) + float(CoteData.TSU[1]) - t))
	if p == null or not p.alive:
		return ["Tsunami : %d s" % left, false]
	var pos := p.global_position
	var bad := floods(pos.x, pos.z)
	return ["Tsunami : %d s · %s" % [left, "PRENDS DE LA HAUTEUR" if bad else "à l'abri"], bad]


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
		arena.decor.cote.set_tsunami(s, t)
	# La vague prend les véhicules calculés ici et toutes les épaves ; les véhicules encore en course des autres
	# ordinateurs le sont à leur élimination (main.gd).
	if phase == 1 or phase == 2:
		for c in main.cars:
			if not c.drowned and not (c.alive and c.remote) and reached(c):
				sweep(c)
	if phase == 2:
		_surf(dt)
	if s[9] > 0.0:
		_drops(s, dt)
	for i in range(_swept.size() - 1, -1, -1):
		var w: Dictionary = _swept[i]
		var c: Car = w["car"]
		var k := t - float(w["t"])
		if not is_instance_valid(c):
			_swept.remove_at(i)
		elif k >= float(CoteData.TSU[7]):
			_swept.remove_at(i)        # sous l'eau : la voiture se cache et s'endort (Car._physics_process)
		else:
			_drift(w, k, dt)
			if k < 2.6 and randf() < 0.55:       # l'eau bouillonne autour de lui
				var p: Vector2 = w["p"]
				_splash(Vector3(p.x, maxf(arena.height_at(p.x, p.y), 0.0) + 0.3 * depth(edge(p.x, p.y)), p.y), 1)


func _alert() -> void:
	Sound.siren()
	if main.state != Main.State.END and main.state != Main.State.OVER:
		main.announce("L'EAU SE RETIRE !", "Tsunami dans %d s : file à l'hôtel ou sur la dune verte" % roundi(float(CoteData.TSU[1])))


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


## Paquets d'eau et gouttes que la lèvre et le rouleau projettent devant eux, près de la caméra (les voiles d'embruns sont
## dessinés par CoteVague).
func _drops(s: PackedFloat32Array, dt: float) -> void:
	var fx := Fx.inst
	var cam := get_viewport().get_camera_3d()
	if fx == null or cam == null or s[3] > 40.0 or arena.decor == null or arena.decor.cote == null:
		return
	var c0 := cam.global_position
	_fog += dt * 260.0 * smoothstep(0.0, 1.5, s[8]) * s[9]
	while _fog >= 1.0:
		_fog -= 1.0
		var x := clampf(c0.x + randf_range(-45.0, 45.0), float(CoteData.ENDS[0]) - 8.0, float(CoteData.ENDS[1]) + 8.0)
		var c: Vector4 = arena.decor.cote.vague.at(x)
		var h := s[7] * c.y
		var k := s[8] + CoteVague.lead(x)
		if h < 1.5 or k < 0.3:
			continue
		# Le bout de la lèvre s'effiloche en tombant ; au choc, l'eau jaillit ; puis le bourrelet crache devant lui.
		var w := randf_range(0.86, 1.0)
		var q := CoteVague.point(k, randi_range(20, 28) if k < FALL else randi_range(17, 27))
		var hit := maxf(0.0, 1.0 - absf(k - FALL - 0.35) / 0.7)
		fx.mud.emit(Vector3(x, c.z + maxf(q.y, 0.02) * h, CoteData.shore_z(x) + c.x + q.x * h),
			Vector3(randf_range(-2.5, 2.5) * (1.0 + hit), randf_range(-2.0, 2.0) if k < FALL else randf_range(2.0, 7.0) + hit * randf_range(0.0, 9.0),
				randf_range(9.0, 15.0)), randf_range(0.7, 1.5), randf_range(0.08, 0.26), 0.0, Color(w, w, w, 1.0), 9.8)


## Embruns du front qui court sur le sable, près de la caméra.
func _surf(dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or -front > float(CoteData.TSU[3]):
		return
	if _rim.is_empty():
		_rim.resize(int(CoteData.TSU[3]) + 1)
		for j in range(-34, 38):
			for i in range(-100, 101):
				var x := i * 2.0
				var z := j * 2.0
				var a := path(x, z)
				if edge(x, z) > 0.5 and arena.sdf(x, z) < 0.0 and a >= 0.0 and a < _rim.size():
					_rim[int(a)].append(Vector2(x, z))
	_spray += dt * 140.0
	while _spray >= 1.0:
		_spray -= 1.0
		var cell: PackedVector2Array = _rim[clampi(int(-front) - (randi() & 1), 0, _rim.size() - 1)]
		if cell.is_empty():
			continue
		var p := cell[randi() % cell.size()] + Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0))
		if p.distance_squared_to(Vector2(cam.global_position.x, cam.global_position.z)) < 3600.0:
			_splash(Vector3(p.x, maxf(arena.height_at(p.x, p.y), 0.0), p.y), 1)
