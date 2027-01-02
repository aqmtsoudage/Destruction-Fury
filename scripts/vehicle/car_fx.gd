class_name CarFx
extends Node
## Particules de la voiture qui roule (Car.emit du jeu web) :
## - gerbes de boue derrière les roues motrices quand elles patinent ou glissent, fumée de
##   pneus sur le goudron ;
## - projections de boue sur les côtés à bonne vitesse dans la boue (HQ) ;
## - traînée de poussière dans le Dôme ;
## - étincelles des jantes à nu (pneu arraché) ;
## - gerbes des réceptions de saut et des coups de carrosserie au sol (land, bodyHit) ;
## - lumière du lance-flammes (FPL, HQ) ;
## - vibration de la caméra quand une jante nue racle le sol.
## Les feux, la fumée du moteur et l'épave en feu sont dans car_damage.gd.

var car: Car
var _powder_acc := 0.0
var _e_acc := 0.0                       # eA : gerbes des roues motrices
var _m_acc := 0.0                       # sA2 : projections de boue (HQ)
var _r_acc := [0.0, 0.0, 0.0, 0.0]      # rA : étincelles des jantes
var _hq := false
var _dome := false
var _sand := false             # Dôme et Pacific Fury : jets de sable (grains balistiques, nuage qui retombe)
var _coast := false            # Pacific Fury : le voile de sable suit le sable sec ; embruns au bord de l'eau
var _wet := false              # Pacific Fury : la voiture roule dans la nappe d'eau
var _wood := false            # Une promenade dans les bois : rivière
var _wd := 0.0                # hauteur d'eau sous la voiture (m)
var _ash := false              # Volcan : gravier et cendre, poussière gris-rose
var _snow := false             # Alaska : gerbes et traînées de neige
var _lv := 2
var _earth := false            # Stade, Champ de maïs, Bois : voile de terre sèche à vive allure (rien en Low)
var _dawn := false             # Clairière à l'aube : poussière sèche derrière les voitures
var _L := 4.5
var _W := 1.9


func _init(p_car: Car) -> void:
	car = p_car
	name = "Particules"
	_hq = Quality.hq()
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	_L = t["L"]
	_W = t["W"]
	_dome = car.arena != null and car.arena.is_dirt()
	_coast = car.arena != null and car.arena.kind == Arena.COTE
	_sand = car.arena != null and (car.arena.kind == Arena.DOME or _coast)
	_wood = car.arena != null and car.arena.kind == Arena.BOIS
	_snow = car.arena != null and car.arena.kind == Arena.ALASKA
	_ash = car.arena != null and car.arena.kind == Arena.VOLCAN
	_lv = Quality.level()
	_dawn = car.arena != null and car.arena.kind == Arena.CLAIRIERE and not Weather.night
	_earth = car.arena != null and car.arena.kind in [Arena.STADE, Arena.STADE_XL, Arena.MAIS, Arena.BOIS] and _lv > 0


func _physics_process(dt: float) -> void:
	var fx := Fx.inst
	if fx == null or car.arena == null or car.sunk >= 0:
		return
	var xf := car.global_transform
	var v := car.linear_velocity
	var spd := Vector2(v.x, v.z).length()
	var fw := Vector3(xf.basis.z.x, 0.0, xf.basis.z.z).normalized()
	var lx := Vector3(xf.basis.x.x, 0.0, xf.basis.x.z).normalized()   # gauche
	var gy := xf.origin.y
	var air := car.in_air
	var mud := car.mud
	var tar := car.tar
	var spin := car.spin
	var wheels := car.wheels

	# Projections de boue sur les côtés (HQ).
	# Alaska : la neige vole dès qu'elle est un peu meuble (0,1), en gerbes blanches.
	if _hq and car.alive and not air and (mud > 0.25 or (_snow and mud > 0.1)) and tar < 0.5 and spd > 4.0:
		_m_acc += dt * spd * (maxf(mud, 0.3) if _snow else mud) * 3.2
		var n := 0
		while _m_acc >= 1.0 and n < 6:
			n += 1
			_m_acc -= 1.0
			var w: Dictionary = wheels[randi() % 4]
			var sd := 1.0 if float(w["x"]) > 0.0 else -1.0
			var p := xf * Vector3(float(w["x"]) + sd * 0.15, 0.0, w["z"])
			var f := randf_range(1.5, 4.5)
			var c := randf_range(0.7, 1.1)
			var col := Color(0.72, 0.62, 0.45) if _sand else Color(0.9, 0.94, 1.0) if _snow else Color(0.27, 0.235, 0.23) if _ash else Color(0.5, 0.4, 0.26) if _dome else Color(0.34, 0.18, 0.11) if car.arena.kind == Arena.MAIS else (Color(0.22, 0.16, 0.1) if mud > 0.5 else Color(0.26, 0.21, 0.1))
			fx.mud.emit(Vector3(p.x, gy + 0.12, p.z),
				Vector3(v.x * 0.55, randf_range(1.5, 4.5) + spd * 0.06, v.z * 0.55) + lx * sd * f,
				randf_range(0.5, 1.1), randf_range(0.05, 0.17), 0.0, Color(col.r * c, col.g * c, col.b * c, 1.0), 9.8)
		if _m_acc > 3.0:
			_m_acc = 0.0

	# Gerbes des roues motrices : patinage, glissade, roue perdue qui laboure.
	var lost_n := 0
	for l in car.lost:
		if l:
			lost_n += 1
	var slip := car.slip_r
	var rate := 0.0
	if not air and _snow:
		# Neige : gerbe continue derrière les roues dès qu'on roule (moins sur la glace, où seul le patinage arrache
		# des éclats), comme le sable du Dôme.
		var sk := maxf(mud, 0.28 * (1.0 - car.ice))
		rate = spin * 55.0 * (1.0 - 0.5 * car.ice) + spd * sk * 1.6 + absf(slip) * sk * 4.0 + (spd * 3.0 if lost_n > 0 and spd > 1.0 else 0.0)
	elif not air:
		rate = spin * 55.0 + spd * mud * 1.6 + absf(slip) * mud * 4.0 \
			+ (maxf(0.0, absf(slip) - 2.5) * 2.5 if tar > 0.5 else 0.0) + (spd * 3.0 if lost_n > 0 and spd > 1.0 else 0.0)
		if _coast:
			var gc := car.arena.height_at(xf.origin.x, xf.origin.z)
			_wd = CoteEau.depth(xf.origin.x, xf.origin.z, gc)                # les roues dans la nappe : embruns
			_wet = _wd > 0.03 and gy < gc + 1.2
			if _wet:
				rate += spd * 1.6
		elif _wood:
			var gd := car.arena.height_at(xf.origin.x, xf.origin.z)
			_wd = BoisData.water(xf.origin.x, xf.origin.z, gd)               # dans la rivière : gerbes, plus hautes en eau profonde
			_wet = _wd > 0.04 and gy < gd + 1.2
			if _wet:
				rate += spd * (1.6 + 3.0 * minf(_wd, 0.6))
	_e_acc += rate * dt
	if _e_acc >= 1.0:
		var rg := -lx
		var dir := -1.0 if car.gear > 0 else 1.0
		var s := 1.5 + spin * 5.0
		var awd := car.drive_type == "awd"
		var k0 := 0 if car.drive_type == "fwd" else 2
		var n := 0
		while _e_acc >= 1.0 and n < 8:
			n += 1
			_e_acc -= 1.0
			var w: Dictionary = wheels[randi() % 4 if awd else k0 + randi() % 2]
			var p := xf * Vector3(w["x"], 0.0, w["z"])
			var vel := Vector3(v.x * 0.4, 0.0, v.z * 0.4) + fw * dir * s + rg * slip * 0.3 \
				+ Vector3(randf_range(-1.2, 1.2), 0.0, randf_range(-1.2, 1.2))
			if _wet:
				# Pacific Fury, au bord de l'eau : gerbe d'embruns clairs, vite retombée.
				var e := randf_range(0.82, 1.0)
				fx.mud.emit(Vector3(p.x + randf_range(-0.15, 0.15), gy + _wd + 0.12, p.z + randf_range(-0.15, 0.15)),
					Vector3(vel.x * 1.1, randf_range(2.0, 4.2) + spin * 3.0, vel.z * 1.1),
					randf_range(0.6, 1.0), randf_range(0.04, 0.1), 0.0, Color(0.88 * e, 0.94 * e, 0.97 * e, 1.0), 9.8)
				continue
			if tar > 0.5:
				fx.smoke.emit(Vector3(p.x, gy + 0.3, p.z), Vector3(vel.x * 0.25, randf_range(0.4, 1.2), vel.z * 0.25),
					randf_range(0.9, 1.5), 0.45, 1.8, Color(0.72, 0.71, 0.7, 0.32), -0.2)
				continue
			var c := randf_range(0.75, 1.15)
			if _snow:
				# Teintes sous 0,9 et presque neutres : ramenée à la lumière de la scène (fx_web), une couleur proche du
				# blanc donne un bleu énorme, et le voile, mélangé avant la conversion d'affichage (rendu Mobile,
				# résolution 3D réduite), virait au turquoise.
				# Jet de neige : grains lancés en cloche par la roue, et un voile qui retombe dans les projecteurs
				# (un sur trois, un sur huit en Low ; aucun sur la glace vive). Il reste bas et bref : il ne cache
				# ni le virage suivant ni l'adversaire.
				var cs := randf_range(0.86, 1.0)
				fx.mud.emit(Vector3(p.x + randf_range(-0.15, 0.15), gy + 0.15, p.z + randf_range(-0.15, 0.15)),
					Vector3(vel.x * 1.1, randf_range(1.6, 3.2) + spin * 3.0, vel.z * 1.1),
					randf_range(0.6, 1.1), randf_range(0.04, 0.1), 0.0, Color(0.82 * cs, 0.85 * cs, 0.9 * cs, 1.0), 9.8)
				if not fx.powder and car.ice < 0.5 and randf() < (0.34 if _lv > 0 else 0.12):
					fx.smoke.emit(Vector3(p.x, gy + 0.25, p.z), Vector3(vel.x * 0.3, randf_range(0.5, 1.2) + spin, vel.z * 0.3),
						randf_range(1.1, 1.8), randf_range(0.4, 0.7), 1.6, Color(0.74, 0.77, 0.82, 0.19), 0.5)
				continue
			if _sand:
				# Jet de sable : grains fins lancés en cloche par la roue (plus haut quand elle patine), et
				# un nuage clair qui retombe (un sur trois, un sur huit en Low).
				fx.mud.emit(Vector3(p.x + randf_range(-0.15, 0.15), gy + 0.15, p.z + randf_range(-0.15, 0.15)),
					Vector3(vel.x * 1.15, randf_range(1.8, 3.6) + spin * 3.5, vel.z * 1.15),
					randf_range(0.7, 1.3), randf_range(0.04, 0.11), 0.0, Color(0.74 * c, 0.64 * c, 0.46 * c, 1.0), 9.8)
				if randf() < (0.34 if _lv > 0 else 0.12):
					fx.smoke.emit(Vector3(p.x, gy + 0.25, p.z), Vector3(vel.x * 0.3, randf_range(0.6, 1.4) + spin, vel.z * 0.3),
						randf_range(1.3, 2.1), randf_range(0.45, 0.75), 1.7, Color(1.0, 0.92, 0.75, 0.2), 0.55)
				continue
			var col := Color(0.27, 0.235, 0.23) if _ash else Color(0.5, 0.4, 0.26) if _dome else Color(0.34, 0.18, 0.11) if car.arena.kind == Arena.MAIS else (Color(0.2, 0.24, 0.1) if car.arena.mud_at(p.x, p.z) < 0.35 else Color(0.25, 0.18, 0.11))
			fx.mud.emit(Vector3(p.x + randf_range(-0.2, 0.2), gy + 0.2, p.z + randf_range(-0.2, 0.2)),
				Vector3(vel.x, randf_range(1.5, 3.5) + spin * 2.0, vel.z),
				randf_range(0.9, 1.6), randf_range(0.08, 0.2), 0.0, Color(col.r * c, col.g * c, col.b * c, 1.0), 9.8)
	if _e_acc > 3.0:
		_e_acc = 0.0

	# Alaska : traînée de neige soulevée derrière la voiture, claire dans les projecteurs, puis qui retombe
	# (rare en Low, presque rien sur la glace vive).
	if _snow:
		if fx.powder:
			_powder(fx.powder, dt, spd, fw, lx)
		elif not air and spd > 7.0 and randf() < dt * spd * (0.5 if _hq else 0.25 if _lv > 0 else 0.1) * (1.0 - 0.85 * car.ice):
			var dp := xf * Vector3(randf_range(-0.5, 0.5) * _W, 0.0, -_L * 0.5)
			fx.smoke.emit(Vector3(dp.x, gy + 0.3, dp.z),
				Vector3(v.x * 0.3 + randf_range(-0.6, 0.6), randf_range(0.4, 1.0), v.z * 0.3 + randf_range(-0.6, 0.6)),
				randf_range(1.1, 1.9), randf_range(0.55, 0.85), 2.0, Color(0.74, 0.77, 0.82, 0.2), 0.3)
	# Poussière du Dôme derrière la voiture.
	elif _sand:
		# Dôme : voile de sable clair qui prend la lumière des projecteurs puis retombe (rare en Low).
		# Pacific Fury : seulement sur le sable sec (le rivage tassé et la roche ne lèvent rien).
		if not air and spd > 7.0 and randf() < dt * spd * (0.5 if _hq else 0.25 if _lv > 0 else 0.1) * (smoothstep(0.25, 0.7, mud) * (1.0 - tar) * (0.0 if _wet else 1.0) if _coast else 1.0):
			var dp := xf * Vector3(randf_range(-0.5, 0.5) * _W, 0.0, -_L * 0.5)
			fx.smoke.emit(Vector3(dp.x, gy + 0.3, dp.z),
				Vector3(v.x * 0.3 + randf_range(-0.6, 0.6), randf_range(0.4, 1.1), v.z * 0.3 + randf_range(-0.6, 0.6)),
				randf_range(1.2, 2.0), randf_range(0.6, 0.9), 2.0, Color(1.0, 0.92, 0.75, 0.2), 0.3)
	elif _dome and not air and spd > 7.0 and randf() < dt * spd * (0.5 if _hq else 0.25):
		var dp := xf * Vector3(randf_range(-0.5, 0.5) * _W, 0.0, -_L * 0.5)
		fx.smoke.emit(Vector3(dp.x, gy + 0.3, dp.z),
			Vector3(v.x * 0.3 + randf_range(-0.6, 0.6), randf_range(0.3, 1.0), v.z * 0.3 + randf_range(-0.6, 0.6)),
			randf_range(1.2, 2.0), randf_range(0.6, 0.9), 2.2, Color(0.62, 0.52, 0.38, 0.22), -0.05)
	# Volcan : poussière de cendre et de scorie, plus rouge et plus dense là où le sol est meuble, presque rien sur les dalles.
	elif _ash and not air and spd > 7.0 and randf() < dt * spd * (1.1 if _hq else 0.5 if _lv > 0 else 0.16) * (0.35 + 0.9 * mud) * (1.0 - 0.8 * tar):
		var dp := xf * Vector3(randf_range(-0.5, 0.5) * _W, 0.0, -_L * 0.5)
		fx.smoke.emit(Vector3(dp.x, gy + 0.3, dp.z),
			Vector3(v.x * 0.3 + randf_range(-0.6, 0.6), randf_range(0.4, 1.1), v.z * 0.3 + randf_range(-0.6, 0.6)),
			randf_range(1.3, 2.3), randf_range(0.45, 0.85), 2.8, Color(0.68, 0.5, 0.45, 0.26), 0.05)
	# Clairière à l'aube : poussière sèche soulevée brièvement, chaude dans la lumière rasante ;
	# légère et vite retombée, elle ne cache ni le virage suivant ni l'adversaire.
	elif _dawn and not air and spd > 9.0 and randf() < dt * spd * (0.22 if _hq else 0.12):
		var dp := xf * Vector3(randf_range(-0.5, 0.5) * _W, 0.0, -_L * 0.5)
		fx.smoke.emit(Vector3(dp.x, gy + 0.25, dp.z),
			Vector3(v.x * 0.25 + randf_range(-0.5, 0.5), randf_range(0.3, 0.8), v.z * 0.25 + randf_range(-0.5, 0.5)),
			randf_range(0.8, 1.3), randf_range(0.45, 0.7), 1.8, Color(0.74, 0.6, 0.42, 0.16), -0.05)
	# Stade, Champ de maïs, Bois : voile de terre sèche à vive allure, hors goudron et hors boue ; rare et bref.
	elif _earth and not air and spd > 9.0 and randf() < dt * spd * (0.2 if _hq else 0.1) * (1.0 - tar) * (1.0 - smoothstep(0.12, 0.4, mud)) * (0.0 if _wet else 1.0 - smoothstep(0.1, 0.4, Weather.wet)):
		var dp := xf * Vector3(randf_range(-0.5, 0.5) * _W, 0.0, -_L * 0.5)
		fx.smoke.emit(Vector3(dp.x, gy + 0.25, dp.z),
			Vector3(v.x * 0.25 + randf_range(-0.5, 0.5), randf_range(0.3, 0.8), v.z * 0.25 + randf_range(-0.5, 0.5)),
			randf_range(0.8, 1.3), randf_range(0.45, 0.7), 1.8, Color(0.6, 0.5, 0.38, 0.14), -0.05)

	# Jantes à nu : elles raclent le sol (beaucoup plus sur le goudron).
	if spd > 3.0 and not air:
		for k in 4:
			if car.tf[k] != 2 or car.lost[k]:
				continue
			_r_acc[k] = float(_r_acc[k]) + spd * (2.2 if tar > 0.5 else 0.7) * dt
			while float(_r_acc[k]) >= 1.0:
				_r_acc[k] = float(_r_acc[k]) - 1.0
				var w: Dictionary = wheels[k]
				var p := xf * Vector3(w["x"], 0.0, w["z"])
				fx.spark.emit(Vector3(p.x, gy + 0.08, p.z),
					Vector3(-v.x * 0.15 + randf_range(-2.0, 2.0), randf_range(1.0, 3.5), -v.z * 0.15 + randf_range(-2.0, 2.0)),
					randf_range(0.2, 0.45), randf_range(0.06, 0.12), 0.0, Color(1.0, 0.62, 0.2, 1.0), 9.8)
			# La jante qui racle fait vibrer la caméra qui suit cette voiture.
			var cc := CarCamera.inst
			if cc and is_instance_valid(cc) and cc.target == car:
				cc.shake = maxf(cc.shake, minf(0.06, spd * 0.003))


func _process(_dt: float) -> void:
	# Lance-flammes : une lumière qui scintille dans la flamme, 3 m devant le pare-chocs.
	if car.fl_t > 0.0 and Fx.inst:
		var xf := car.get_global_transform_interpolated()
		var fw := Vector3(xf.basis.z.x, 0.0, xf.basis.z.z).normalized()
		Fx.inst.fire_light(xf.origin + fw * (_L * 0.5 + 3.0) + Vector3.UP, 2.0)


## Réception d'un saut : la boue gicle tout autour (Car.land du jeu web).
func land() -> void:
	var fx := Fx.inst
	if fx == null:
		return
	var o := car.global_position
	for i in 14:
		var a := randf() * TAU
		var s := randf_range(1.0, 3.0)
		fx.mud.emit(o + Vector3(cos(a) * 1.2, 0.15, sin(a) * 1.2), Vector3(cos(a) * s, randf_range(1.0, 3.0), sin(a) * s),
			randf_range(0.7, 1.2), randf_range(0.1, 0.2), 0.0, Color(0.25, 0.19, 0.12, 1.0), 9.8)


## La carrosserie tape le sol en wp : étincelles sur le goudron, mottes de terre ailleurs (bodyHit).
func body_hit(wp: Vector3) -> void:
	var fx := Fx.inst
	if fx == null:
		return
	var v := car.linear_velocity
	var tar := car.tar > 0.5
	for i in (10 if tar else 8):
		var a := randf() * TAU
		var k := randf_range(0.5, 2.2)
		if tar:
			fx.spark.emit(wp + Vector3.UP * 0.1, Vector3(cos(a) * k * 2.0 + v.x * 0.3, randf_range(1.0, 4.0), sin(a) * k * 2.0 + v.z * 0.3),
				randf_range(0.25, 0.5), randf_range(0.05, 0.09), 0.0, Color(1.0, 0.7, 0.3, 1.0), 9.8)
		else:
			fx.mud.emit(wp + Vector3.UP * 0.1, Vector3(cos(a) * k + v.x * 0.3, randf_range(1.0, 3.0), sin(a) * k + v.z * 0.3),
				randf_range(0.7, 1.2), randf_range(0.1, 0.2), 0.0, Color(0.25, 0.19, 0.12, 1.0), 9.8)


## La poudre sort du dernier essieu à passer sur la neige, y compris en marche arrière.
## Les grains lourds restent balistiques. Les fines ralentissent dans l’air et retombent.
func _powder(pool: ParticlePool, dt: float, speed: float, fw: Vector3, lx: Vector3) -> void:
	var slip := clampf(car.spin + absf(car.slip_r) * 0.08, 0.0, 1.0)
	if car.in_air or speed < 1.5 or car.tar > 0.5:
		_powder_acc = 0.0
		return
	var cam := get_viewport().get_camera_3d()
	if cam and cam.global_position.distance_squared_to(car.global_position) > 1024.0:
		return
	_powder_acc += dt * minf(24.0, speed * 1.35 + slip * 5.0)
	if _powder_acc < 1.0:
		return
	_powder_acc -= floorf(_powder_acc)
	var v := car.linear_velocity
	var first := 2 if v.dot(fw) >= 0.0 else 0
	var force := clampf(speed * 0.043 + slip * 0.42, 0.0, 1.0)
	var night := Weather.wants_night(car.arena.kind)
	var tint := Color(0.62, 0.73, 0.92) if night else Color(1.0, 1.0, 1.0)
	for i in range(first, first + 2):
		var w: Dictionary = car.wheels[i]
		if car.lost[i] or not w["contact"]:
			continue
		var p := car.global_transform * Vector3(w["x"], 0.0, w["z"])
		if car.arena.ice_at(p.x, p.z) > 0.5:
			continue
		var loose := clampf(car.arena.mud_at(p.x, p.z) + 0.52 * Weather.snow, 0.0, 1.0)
		var pulse := sin(p.x * 11.0 + p.z * 8.0 + 23.0 * i)
		var side := signf(float(w["x"]))
		p.y = car.arena.height_at(p.x, p.z) + 0.09
		var vel := v * 0.23 + lx * side * (1.2 + force * (2.5 + 0.9 * pulse)) + Vector3(0.5, 0.0, 0.15)
		vel.y = 0.75 + force * (1.85 + loose * 0.67 + 0.58 * pulse)
		tint.a = force * (0.64 + 0.65 * loose)
		pool.emit(p, vel, 0.75 + loose * 0.35, car.ww * 1.8, 1.1 + force * 0.9, tint, 5.4)
