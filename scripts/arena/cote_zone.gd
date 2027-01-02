class_name CoteZone
extends Node
## Pacific Fury : barrières en bois du bord est et zone militaire derrière elles (réglages CoteData.ZONE, tools/cote_plan.py).
## - Barrières : ZONE[6] tronçons de ZONE[4] mètres le long de la ligne x = ZONE[0]. Un choc net (plus de ZONE[3] m/s) en arrache un :
##   planches et poteaux volent (Fx.throw, réglage « Pièces au sol »), éclats ; une poussée lente ne fait que le plier. Ni corps
##   physique ni dégâts : la voiture perd 3,5 % de sa vitesse.
## - Zone : tout véhicule encore en jeu dont le centre passe la ligne a ZONE[1] secondes. Sirène, grand message, décompte et bips pour
##   le joueur ; à ZONE[2] s un missile part du lance-missiles le plus proche et le suit ; à ZONE[1] s il est éliminé, bouclier ou
##   non, et l'explosion (ZONE[7] m, force ZONE[8]) souffle ses voisins. Sorti avant : compte à zéro, le missile déjà parti s'écrase
##   dans le sable. Poussé dedans : l'élimination revient à son dernier agresseur.
## En ligne, chaque ordinateur juge ses véhicules. Mêmes règles que le bloc ZN de docs/index.html.

const LINE: float = CoteData.ZONE[0]

static var inst: CoteZone


## Un tronçon : arraché ou non, angle plié (rad), milieu (z), sol, pente.
class Panel_:
	var gone := false
	var bend := 0.0
	var z := 0.0
	var y := 0.0
	var slope := 0.0


## Un missile en vol : sa cible (nulle : il s'écrase en `to`), son départ, l'heure du vol.
class Shot:
	var node: MeshInstance3D
	var car: Car
	var t := 0.0
	var from := Vector3.ZERO
	var to := Vector3.ZERO
	var at := Vector3.ZERO


## Un véhicule dans la zone.
class Visit:
	var t := 0.0
	var by: Car
	var shot: Shot


var main: Main
var arena: Arena
var panels: Array[Panel_] = []
var shots: Array[Shot] = []
var visits := {}               # Car -> Visit
var _dirty := true
var _n := 0                    # dernier chiffre affiché au joueur
var _siren := -9.0
var _mesh: ArrayMesh
var _plank: BoxMesh
var _post: BoxMesh
var _wood: StandardMaterial3D


func _init(p_main: Main, p_arena: Arena) -> void:
	main = p_main
	arena = p_arena
	name = "ZoneMilitaire"
	inst = self
	var z: Array = CoteData.ZONE
	for i in int(z[6]):
		var p := Panel_.new()
		p.z = float(z[5]) + float(z[4]) * i
		var a := arena.height_at(LINE, p.z - float(z[4]) * 0.5)
		var b := arena.height_at(LINE, p.z + float(z[4]) * 0.5)
		p.y = (a + b) * 0.5
		p.slope = atan2(a - b, float(z[4]))
		panels.append(p)


func _exit_tree() -> void:
	if inst == self:
		inst = null


func _ready() -> void:
	_mesh = Nawak.missile_mesh(true)
	_plank = BoxMesh.new()
	_plank.size = Vector3(0.045, 0.24, float(CoteData.ZONE[4]))
	_post = BoxMesh.new()
	_post.size = Vector3(0.14, 0.14, float(CoteData.ZONE[4]) * 0.6)
	_wood = StandardMaterial3D.new()
	_wood.albedo_color = Color.hex(0x8a8274ff)
	_wood.roughness = 0.92


## Secondes passées dans la zone par ce véhicule (0 dehors).
func time_in(c: Car) -> float:
	return (visits[c] as Visit).t if visits.has(c) else 0.0


## IA : cap de sortie, INF si rien ne presse. Au-delà de la ligne, ou plus près que sa distance d'arrêt : droit vers l'arène ; sur le talus sous l'hôtel : vers la plage, par les passages entre les roches (CoteData.CAP). on : sortie déjà engagée, elle s'éloigne encore de 4 m de la ligne, de 6 m de l'enrochement (sinon elle hésite sur place).
func way_out(c: Car, on := false) -> float:
	var x := c.global_position.x
	var z := c.global_position.z
	var vx := maxf(c.linear_velocity.x, 0.0)
	if x + maxf(vx * 0.4, vx * vx / 14.0) > LINE - float(VehicleTypes.TYPES[c.type_id]["L"]) * 0.3 - (4.0 if on else 0.0):
		return -PI * 0.5
	if x < float(CoteData.RAVIN[3]) + 16.0 and z > float(CoteData.ROCKS[0]) - (7.0 if on else 1.0) and z < float(CoteData.RAVIN[1]) - 1.0:
		var g: Array = CoteData.SORTIE
		var i := clampi(floori((x - g[0]) / g[4]), 0, int(g[2]) - 1)
		var j := clampi(floori((z - g[1]) / g[4]), 0, int(g[3]) - 1)
		return wrapf(deg_to_rad(10.0 * "0123456789abcdefghijklmnopqrstuvwxyz".find(CoteData.CAP[j * int(g[2]) + i])), -PI, PI)
	return INF


## IA qui manœuvre pour se dégager : va-t-elle passer la ligne ?
func backs_in(c: Car) -> bool:
	var x := c.global_position.x
	var vx := c.linear_velocity.x
	return vx > 0.05 and x < LINE and x + vx * 0.4 > LINE - float(VehicleTypes.TYPES[c.type_id]["L"]) * 0.3


func _physics_process(dt: float) -> void:
	var st := main.state
	if st != Main.State.MENU and st != Main.State.COUNT:
		step(dt)
	if _dirty and arena.decor and arena.decor.cote and not arena.decor.cote.barrieres.is_empty():
		_dirty = false
		_pose()


func step(dt: float) -> void:
	var z: Array = CoteData.ZONE
	var over := main.state == Main.State.END or main.state == Main.State.OVER
	for c in main.cars:
		if not c.asleep and not c.drowned:
			_touch(c, dt)
	for c in main.cars:
		if not (c.global_position.x > LINE and c.alive and not c.drowned and not over):
			if visits.has(c):
				visits.erase(c)
				if c.is_player:
					_show(0)
			continue
		if not visits.has(c):
			var v := Visit.new()
			v.by = c.last_by if c.last_by and c.last_by != c and Car.sim_t - c.last_by_t < 5.0 else null
			visits[c] = v
			if c.is_player:
				_n = 0
				if Car.sim_t - _siren > 4.0:
					_siren = Car.sim_t
					Sound.siren()
		var w: Visit = visits[c]
		var was := w.t
		w.t += dt
		if c.is_player:
			var n := maxi(1, ceili(float(z[1]) - was - 1e-6))
			if n != _n:
				_show(n)
				Sound.beep(880 if n > 2 else 1320)
		if was < float(z[2]) and w.t >= float(z[2]):
			w.shot = _launch(c)
		if w.t >= float(z[1]) - 1e-6 and not c.remote:
			_kill(c, w)
	for i in range(shots.size() - 1, -1, -1):
		_fly(shots[i], dt)


func _show(n: int) -> void:
	_n = n
	if main.hud:
		main.hud.zone(n)


# ---------------------------------------------------------------- barrières

## Barrières et panneaux à leur place : pliés, ou réduits à rien une fois arrachés.
func _pose() -> void:
	var mm := arena.decor.cote.barrieres
	for k in mm.size():
		var n := 0
		for i in panels.size():
			if k == 1 and i % 6 != 3:
				continue
			var p := panels[i]
			var b := Basis(Vector3.BACK, p.bend) * Basis(Vector3.RIGHT, p.slope)
			if n < mm[k].instance_count:
				mm[k].set_instance_transform(n, Transform3D(b.scaled_local(Vector3.ONE * (0.0001 if p.gone else 1.0)), Vector3(LINE, p.y, p.z)))
			n += 1


## Voiture contre les tronçons : la ligne coupe-t-elle sa boîte ?
func _touch(c: Car, dt: float) -> void:
	var g: Array = CoteData.ZONE
	var cp := c.global_position
	var dx := LINE - cp.x
	if absf(dx) > c.rad + 0.2:
		return
	var f := c.global_basis.z
	var h := atan2(f.x, f.z)
	var s := sin(h)
	var k := cos(h)
	var hw := float(VehicleTypes.TYPES[c.type_id]["W"]) * 0.5
	var l: float = g[4]
	for i in range(maxi(0, ceili((cp.z - c.rad - float(g[5])) / l - 0.5)), mini(panels.size() - 1, floori((cp.z + c.rad - float(g[5])) / l + 0.5)) + 1):
		var p := panels[i]
		if p.gone or cp.y - p.y > 1.3:
			continue
		# Le tronçon dans le repère de la voiture : côté = dx k - dz s, avant = dx s + dz k.
		var t0 := -l * 0.5
		var t1 := l * 0.5
		var z := p.z - cp.z
		for e: Array in [[dx * k - z * s, -s, -hw, hw], [dx * s + z * k, k, -c.hr, c.hf]]:
			if absf(e[1]) < 1e-6:
				if e[0] < e[2] or e[0] > e[3]:
					t1 = -9.0
				continue
			var u: float = (e[2] - e[0]) / e[1]
			var v: float = (e[3] - e[0]) / e[1]
			t0 = maxf(t0, minf(u, v))
			t1 = minf(t1, maxf(u, v))
		if t0 >= t1:
			continue
		var lv := c.linear_velocity
		var v := lv.x + c.angular_velocity.y * (z + (t0 + t1) * 0.5)
		if absf(v) > float(g[3]):
			tear(i, Vector2(lv.x, lv.z))
			if not c.remote:
				c.linear_velocity = Vector3(lv.x * 0.965, lv.y, lv.z * 0.985)
		elif absf(v) > 0.05 and absf(p.bend) < 1.38:
			p.bend = clampf(p.bend - v * dt * 1.1, -1.4, 1.4)
			if not c.remote:
				c.linear_velocity.x *= 1.0 - 1.2 * dt
			_dirty = true


## Le tronçon i est arraché : planches et poteaux partent avec la vitesse v, éclats, craquement.
func tear(i: int, v: Vector2) -> void:
	var p := panels[i]
	if p.gone:
		return
	p.gone = true
	_dirty = true
	var fx := Fx.inst
	var low := Quality.level() == 0
	if fx:
		for k in (3 if low else 5):
			var plank := k < 3
			var o := MeshInstance3D.new()
			o.mesh = _plank if plank else _post
			o.material_override = _wood
			o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if low else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			fx.add_child(o)
			o.global_transform = Transform3D(Basis.from_euler(Vector3(0.0 if plank else 1.57, 0.0, randf_range(-0.2, 0.2))),
				Vector3(LINE, p.y + (0.34 + 0.4 * k if plank else 0.6), p.z + (0.0 if plank else -1.0 if k == 3 else 1.0)))
			fx.throw(o, 0.05 if plank else 0.08, Vector3(v.x * randf_range(0.5, 1.0) + randf_range(-1.0, 1.0), randf_range(1.5, 4.5),
				v.y * randf_range(0.4, 1.0) + randf_range(-2.0, 2.0)))
	if fx:
		for k in (10 if low else 26):
			var c := randf_range(0.75, 1.15)
			fx.mud.emit(Vector3(LINE + randf_range(-0.2, 0.2), p.y + randf_range(0.2, 1.3), p.z + randf_range(-1.2, 1.2)),
				Vector3(v.x * randf_range(0.3, 1.0) + randf_range(-2.0, 2.0), randf_range(1.0, 5.0), v.y * 0.5 + randf_range(-2.0, 2.0)),
				randf_range(0.7, 1.6), randf_range(0.04, 0.12), 0.0, Color(0.42 * c, 0.38 * c, 0.32 * c, 1.0), 9.8)
	Sound.play_at("crash_1", Vector3(LINE, p.y + 0.6, p.z), 0.5 + 0.4 * minf(1.0, v.length() / 14.0), randf_range(1.35, 1.6))


# ---------------------------------------------------------------- missile

func _launch(c: Car) -> Shot:
	var z := c.global_position.z
	var l: Array = CoteData.LAUNCH[0]
	for e: Array in CoteData.LAUNCH:
		if absf(float(e[2]) - z) < absf(float(l[2]) - z):
			l = e
	var q := Shot.new()
	q.car = c
	q.from = Vector3(l[0], l[1], l[2])
	q.at = q.from
	q.to = c.global_position
	q.node = MeshInstance3D.new()
	q.node.mesh = _mesh
	q.node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	arena.add_child(q.node)
	q.node.global_transform = Transform3D(Basis().scaled(Vector3.ONE * 3.4), q.from)
	shots.append(q)
	if Fx.inst:
		for i in (10 if Quality.level() == 0 else 26):
			Fx.inst.smoke.emit(q.from + Vector3(randf_range(0.0, 2.0), -randf_range(0.0, 2.0), randf_range(-1.0, 1.0)),
				Vector3(randf_range(2.0, 9.0), randf_range(-1.0, 2.0), randf_range(-2.0, 2.0)), randf_range(1.2, 2.2), randf_range(1.0, 1.8), 3.2,
				Color(0.84, 0.82, 0.78, 0.55), -0.2)
	Sound.play_at("launch", (q.from + c.global_position) * 0.5, 1.5 if c.is_player else 0.8)
	return q


func _fly(q: Shot, dt: float) -> void:
	var g: Array = CoteData.ZONE
	q.t += dt
	var c := q.car
	if c and (not is_instance_valid(c) or not visits.has(c) or (visits[c] as Visit).shot != q):
		# Sorti à temps, ou déjà une épave : il tombe là où était la voiture, bien derrière la ligne.
		c = null
		q.car = null
		q.to.x = maxf(q.to.x, LINE + float(g[7]) + 2.0)
		q.to.y = arena.height_at(q.to.x, q.to.z)
	elif c:
		q.to = c.global_position + Vector3.UP * 0.8
	var span: float = float(g[1]) - float(g[2])
	var u := q.t / span
	if u >= 1.0 and c == null or q.t > span + 1.0:
		_blast(q, Vector3(q.to.x, arena.height_at(q.to.x, q.to.z) + 0.2, q.to.z))
		return
	var w := minf(u, 0.985)
	var e := w * w * (1.6 - 0.6 * w)
	var n := q.from.lerp(q.to, e)
	n.y += 15.0 * 4.0 * w * (1.0 - w) * (1.0 - 0.35 * w)
	var v := n - q.at
	var d := v.normalized() if v.length() > 1e-4 else Vector3.UP
	q.node.global_transform = Transform3D((Basis.looking_at(d, Vector3.UP if absf(d.y) < 0.98 else Vector3.RIGHT, true) * Basis(Vector3.BACK, q.t * 7.0)).scaled_local(Vector3.ONE * 3.4), n)
	if Fx.inst:
		for k in 2:
			var b := n - v * (k * 0.5)
			Fx.inst.fire.emit(b - d * 1.9, Vector3(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)), randf_range(0.1, 0.2),
				randf_range(0.8, 1.3), 1.4, Color(1.0, randf_range(0.55, 0.8), 0.2, 1.0), 0.0)
			Fx.inst.smoke.emit(b - d * 2.4, Vector3(randf_range(-0.4, 0.4), randf_range(-0.2, 0.4), randf_range(-0.4, 0.4)), randf_range(1.4, 2.4),
				randf_range(0.7, 1.1), 2.6, Color(0.86, 0.84, 0.8, 0.5), -0.05)
	q.at = n


func _blast(q: Shot, p: Vector3) -> void:
	shots.erase(q)
	q.node.queue_free()
	var k := Nawak.blast(p, float(CoteData.ZONE[7]), float(CoteData.ZONE[8]), null, main.cars, arena)
	if main.cam:
		main.cam.shake = maxf(main.cam.shake, k)


## Le missile touche : rien ne protège ; le dernier à l'avoir heurté avant l'entrée, ou depuis, en a le crédit.
func _kill(c: Car, w: Visit) -> void:
	visits.erase(c)
	c.zoned = true
	c.shield_t = 0.0
	if c.is_player:
		_show(0)
	if not (c.last_by and Car.sim_t - c.last_by_t < 5.0) and w.by and is_instance_valid(w.by):
		c.last_by = w.by
		c.last_by_t = Car.sim_t
	var by := c.last_by
	var bt := c.last_by_t
	if w.shot and shots.has(w.shot):
		_blast(w.shot, c.global_position + Vector3.UP * 0.6)
	if c.alive:
		c.last_by = by
		c.last_by_t = bt
		c.die()


## Véhicule d'un autre ordinateur éliminé là-bas : s'il était dans la zone et le missile en vol, c'est lui qui l'a eu.
func out_there(c: Car) -> void:
	if not c.remote or not visits.has(c) or (visits[c] as Visit).t <= float(CoteData.ZONE[2]):
		return
	var w: Visit = visits[c]
	visits.erase(c)
	c.zoned = true
	if w.shot and shots.has(w.shot):
		_blast(w.shot, c.global_position + Vector3.UP * 0.6)
