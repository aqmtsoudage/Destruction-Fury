class_name AIDriver
extends RefCounted
## Pilote automatique d'un adversaire, repris de Car.think du jeu web :
## choisit une cible (de préférence proche, plus ou moins le joueur selon la difficulté),
## fonce dessus en anticipant sa trajectoire, évite les murs, prend de l'élan en reculant
## quand il est collé à quelqu'un, et se dégage quand il est coincé.
## Il écrit les mêmes commandes que le joueur : in_steer, in_thr, in_brk, in_hb.

var car: Car
var arena: Arena

var t := 0.0              # temps avant de rechoisir une cible
var tgt: Car = null
var stuck := 0.0
var un_t := 0.0           # manœuvre de dégagement en cours
var un_rev := false
var un_st := 0.0
var cd := 0.0
var glue := 0.0
var bo := 0.0             # prise d'élan en cours
var bo_rev := false
var bo_d := 15.0
# Caractère, tiré au hasard selon la difficulté.
var gain := 2.0
var lead := 0.7
var pl := 1.0
var hb := false
var rev_at := 40.0
var rev := false
var thr := 1.0
var ih := 0.0             # temps depuis que l'objet Nawak est en réserve
var _wp := Vector2.ZERO   # City : point visé par les rues (la cible si elle est en vue)
var _wp_t := 0.0          # temps avant de recalculer l'itinéraire
var _wp_on := false       # vrai si la cible est cachée par un îlot


func _init(p_car: Car, p_arena: Arena, diff: String) -> void:
	car = p_car
	arena = p_arena
	var df: Dictionary = VehicleTypes.DIFFS[diff]
	gain = randf_range(1.8, 2.8) * float(df["g"])
	lead = randf_range(0.5, 1.0) * float(df["l"])
	pl = randf_range(0.75, 1.1) * float(df["pl"])
	hb = randf() < float(df["hb"])
	rev_at = randf_range(25.0, 55.0)
	rev = randf() < 0.3
	thr = df["thr"]


static func _wrap(a: float) -> float:
	return wrapf(a, -PI, PI)


static func _heading(c: Car) -> float:
	var f := c.global_basis.z
	return atan2(f.x, f.z)


func _cmd(st: float, th: float, br: float, h: bool) -> void:
	car.in_steer = st
	car.in_thr = th
	car.in_brk = br
	car.in_hb = h


func think(cars: Array[Car], dt: float) -> void:
	if not car.alive or car.hold or car.global_basis.y.y < 0.35:
		_cmd(0.0, 0.0, 0.0, false)
		return
	t -= dt
	cd = maxf(0.0, cd - dt)
	var x := car.global_position.x
	var z := car.global_position.z
	var h := _heading(car)
	var vx := car.linear_velocity.x
	var vz := car.linear_velocity.z

	if tgt == null or not tgt.alive or t <= 0.0:
		var best: Car = null
		var bs := 1e9
		for c in cars:
			if c == car or not c.alive:
				continue
			var sc := Vector2(c.global_position.x - x, c.global_position.z - z).length() * (pl if c.is_player else 1.0) + randf() * 25.0
			if sc < bs:
				bs = sc
				best = c
		tgt = best
		t = randf_range(3.0, 7.0)
	if tgt == null:
		_cmd(0.0, 0.0, 0.0, false)
		return

	if un_t > 0.0:
		un_t -= dt
		_cmd(un_st, 0.0 if un_rev else 1.0, 1.0 if un_rev else 0.0, false)
		return

	var spd := Vector2(vx, vz).length()
	var tx := tgt.global_position.x
	var tz := tgt.global_position.z
	var dx := tx - x
	var dz := tz - z
	var d := Vector2(dx, dz).length()
	var nose := _wrap(atan2(dx, dz) - h)
	if car.item != "" and Nawak.inst:
		_use_item(cars, d, nose, h, dt)

	# Regard en avant (s) : sur la glace, la voiture lancée vers le large met bien plus longtemps à s'arrêter.
	var look := 0.9 + (1.7 * car.ice * clampf(vz / 12.0, 0.0, 1.0) if arena.kind == Arena.ALASKA else 0.0)

	# Temps passé collé à une autre voiture à basse vitesse.
	var nd := 1e9
	for c in cars:
		if c == car or c.drowned:
			continue
		var q := Vector2(c.global_position.x - x, c.global_position.z - z).length() - c.rad - car.rad
		nd = minf(nd, q)
	if nd < 1.3 and spd < 4.5:
		glue += dt
	else:
		glue = maxf(0.0, glue - dt * 2.0)

	# Prendre de l'élan : après être resté collé, ou quand la cible est trop près pour un vrai choc.
	if not (bo > 0.0) and (glue > 0.5 or (cd <= 0.0 and d < 11.0 and spd < 6.0)):
		bo = randf_range(2.4, 3.4)
		cd = bo + randf_range(1.5, 3.0)
		bo_rev = absf(nose) < 1.9
		glue = 0.0
		bo_d = randf_range(14.0, 18.0)
	if bo > 0.0:
		bo -= dt
		var L: float = VehicleTypes.TYPES[car.type_id]["L"]
		if bo_rev:
			var bx := x - sin(h) * (L * 0.5 + 3.0) + vx * 0.5
			var bz := z - cos(h) * (L * 0.5 + 3.0) + vz * 0.5
			if arena.asdf(bx, bz) > -2.0:
				bo = 0.0
			_cmd(clampf(nose * gain * 0.8, -1.0, 1.0), 0.0, 1.0, false)
		else:
			var ax := x + vx * look
			var az := z + vz * look
			var st := clampf(-nose * 0.25, -0.45, 0.45)
			if arena.asdf(ax, az) > -4.0:
				st = clampf(-_wrap((atan2(-x, -z) if (arena.blocks.is_empty() and not _near_rail(ax, az)) else _inward(ax, az)) - h) * 1.5, -1.0, 1.0)
			_cmd(st, 0.9, 0.0, false)
		if d > bo_d and absf(nose) < (0.6 if bo_rev else 1.2):
			bo = 0.0
		if spd < 1.1:
			stuck += dt
		else:
			stuck = maxf(0.0, stuck - dt * 2.0)
		if stuck > 1.2:
			stuck = 0.0
			bo = 0.0
			_unstick()
		return

	# Charge : vise là où sera la cible, s'écarte des murs, plein gaz.
	var ld := clampf(d / maxf(spd, 6.0), 0.0, 1.4) * lead
	var des := atan2(tx + tgt.linear_velocity.x * ld - x, tz + tgt.linear_velocity.z * ld - z)
	# City : la cible est derrière un îlot, on la rejoint par les rues, de carrefour en carrefour.
	if not arena.blocks.is_empty():
		_wp_t -= dt
		if _wp_t <= 0.0:
			_wp_t = randf_range(0.18, 0.3)
			_wp = arena.route(Vector2(x, z), Vector2(tx, tz))
			_wp_on = _wp.distance_squared_to(Vector2(tx, tz)) > 0.01
		if _wp_on:
			des = atan2(_wp.x - x, _wp.y - z)
	# Champ de maïs : une cible de l'autre côté d'une bande de maïs se rejoint par la cuvette.
	elif arena.kind == Arena.MAIS and d > 16.0:
		var m := MaisData.via_bowl((x + tx) * 0.5, (z + tz) * 0.5, arena.sdf((x + tx) * 0.5, (z + tz) * 0.5))
		if m != Vector2.INF:
			des = atan2(m.x - x, m.y - z)
	# De temps en temps, un coup de cul pour ménager un moteur fatigué, si la cible est juste derrière.
	var go_rev := rev and car.hp < rev_at and d < 9.0 and absf(nose) > 2.5
	var ax2 := x + vx * look
	var az2 := z + vz * look
	# Glace fragile (Alaska) : elle ne s'y engage pas, même pour finir une cible proche, et en sort au plus court.
	var off := AlaskaData.thin_d(ax2, az2) if arena.kind == Arena.ALASKA else -1e9
	if off > -3.0:
		go_rev = false
	if off > 1.0:
		des = _inward(ax2, az2)
	elif not go_rev and arena.asdf(ax2, az2) > -3.5 and (d > 10.0 or _wp_on):
		var to_c := atan2(-x * 0.6, -z) if (arena.blocks.is_empty() and not _near_rail(ax2, az2)) else _inward(ax2, az2)
		des += _wrap(to_c - des) * (0.7 if arena.blocks.is_empty() else 0.45)
	# Casse auto, Parking : contourne l'obstacle fixe le plus proche sur la route (épaves, piliers).
	if not go_rev and not arena.obstacles.is_empty():
		var sh := sin(h)
		var chh := cos(h)
		var reach := 10.0 + spd * 0.6
		var near := minf(reach, d if not _wp_on else reach)
		var turn := 0.0
		for o in arena.obstacles:
			var ox := o.x - x
			var oz := o.y - z
			var al := ox * sh + oz * chh
			if al <= 0.0 or al >= near:
				continue
			var lat := ox * chh - oz * sh
			var clr := o.z + 1.9
			if absf(lat) < clr:
				near = al
				turn = (-1.3 if lat >= 0.0 else 1.3) * (1.0 - absf(lat) / clr * 0.5) * (1.0 - al / reach)
		des += turn
	var diff := _wrap(des - (h + PI if go_rev else h))
	if (car.in_thr > 0.5 or car.in_brk > 0.5) and spd < 1.1:
		stuck += dt
	else:
		stuck = maxf(0.0, stuck - dt * 2.0)
	if stuck > 1.4:
		stuck = 0.0
		_unstick()
		return
	if not go_rev:
		var brk := 0.7 if (absf(diff) > 1.9 and spd > 11.0) else 0.0
		var th := (0.0 if brk > 0.0 else (1.0 if absf(diff) < 1.3 else 0.55)) * thr
		_cmd(clampf(-diff * gain, -1.0, 1.0), th, brk, hb and absf(diff) > 1.2 and spd > 9.0)
	else:
		_cmd(clampf(diff * gain, -1.0, 1.0), 0.0, 1.0, false)


## City : cap qui éloigne de la façade la plus proche du point (ax, az).
## Skatepark : vrai à moins de 6 m du garde-corps de la grande rampe. On s'en écarte alors selon sa normale, comme
## d'un îlot de City : viser le centre de l'aire ramènerait dessus une voiture qui roule sur la rampe.
func _near_rail(ax: float, az: float) -> bool:
	if arena.kind == Arena.ALASKA:      # bord irrégulier et gouffre : s'en écarter selon la pente de la distance, pas vers le centre
		return true
	return arena.kind == Arena.SKATEPARK and SkateData.rail_sd(ax, az) < 6.0


func _inward(ax: float, az: float) -> float:
	var n := arena.asdf_normal(ax, az)
	return atan2(-n.x, -n.y)


func _unstick() -> void:
	un_t = randf_range(0.9, 1.6)
	un_rev = car.gear > 0
	un_st = -1.0 if randf() < 0.5 else 1.0


## Mode Nawak : utilise l'objet au bon moment (Car.think du jeu web).
func _use_item(cars: Array[Car], d: float, nose: float, h: float, dt: float) -> void:
	ih += dt
	var use := false
	match car.item:
		"fl":
			use = d < 10.0 and absf(nose) < 0.4
		"gr":
			use = d > 9.0 and d < 30.0 and absf(nose) < 0.3
		"tb":
			use = d > 16.0 and absf(nose) < 0.35
		"rp":
			use = car.hp < 65.0
		"ms":
			use = d > 6.0 and d < 38.0 and absf(nose) < 0.1
		"mt":
			use = d > 8.0 and d < 48.0 and absf(nose) < 1.2
		"sh":
			use = _near(cars, 13.0).x < 13.0 or ih > 8.0
		"sw":
			var q := _near(cars, 9.0)
			use = q.y >= 2.0 or q.x < 5.5 or ih > 10.0
		"zp":
			use = d < 65.0 or ih > 5.0
		"jm":
			use = glue > 0.3 or (car.hp < 35.0 and _near(cars, 8.0).x < 8.0) or ih > 7.0
		"mg":
			use = (d < 32.0 and absf(nose) < 0.2) or ih > 9.0
		_:
			# Huile et TNT : lâchées quand quelqu'un suit de près, ou au bout de 6 s.
			for c in cars:
				if c == car or not c.alive:
					continue
				var ddx := c.global_position.x - car.global_position.x
				var ddz := c.global_position.z - car.global_position.z
				if ddx * ddx + ddz * ddz < 225.0 and absf(_wrap(atan2(ddx, ddz) - h)) > 2.4:
					use = true
					break
			if ih > 6.0:
				use = true
	if use and ih > 0.6:
		ih = 0.0
		Nawak.inst.use_item(car)


## Voiture vivante la plus proche : x = sa distance, y = nombre de voitures à moins de r mètres.
func _near(cars: Array[Car], r: float) -> Vector2:
	var m := 1e9
	var n := 0
	var p := car.global_position
	for c in cars:
		if c == car or not c.alive:
			continue
		var d := Vector2(c.global_position.x - p.x, c.global_position.z - p.z).length()
		m = minf(m, d)
		if d < r:
			n += 1
	return Vector2(m, n)
