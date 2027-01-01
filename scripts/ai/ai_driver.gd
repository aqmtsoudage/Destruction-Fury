class_name AIDriver
extends RefCounted
## Pilote automatique d'un adversaire, la même loi que Car.think du jeu web. Trois allures :
## - charge : fonce sur une cible choisie (proche, devant, qui arrive ou à l'arrêt, de flanc, hors de la mêlée) ;
## - large (wide) : suit un circuit par l'extérieur (Arena.rings) pour prendre de la vitesse, se dégager ou souffler,
##   jusqu'à ce qu'une occasion se présente ;
## - esquive (ev) : s'écarte d'une voiture qui lui arrive dessus.
## _look regarde et décide dix fois par seconde ; think conduit à chaque pas, et s'écarte des murs, des obstacles et
## des épaves d'après la courbe que les pneus permettent (_free, _way).
## Il écrit les mêmes commandes que le joueur : in_steer, in_thr, in_brk, in_hb.

## Écarts de cap essayés, dans l'ordre, quand la route est barrée (rad).
const WAYS: Array[float] = [0.35, -0.35, 0.7, -0.7, 1.1, -1.1, 1.6, -1.6, 2.3, -2.3]

## Alaska : portée (m) de l'attrait du ravin et de la glace fragile.
const HZ_GORGE := 42.0
const HZ_ICE := 26.0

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
var bo := 0.0             # prise de champ en cours
var bo_rev := false
var bo_d := 15.0
var bo_from: Car = null   # voiture dont on se dégage
var bo_wide := false      # partira au large ensuite
# Au large.
var started := false      # première décision prise
var wide := false
var wide_t := 0.0         # temps avant de charger la meilleure cible, occasion ou pas
var ring := PackedVector3Array()
var ring_i := 0           # point le plus proche sur le circuit
var ring_s := 1           # sens de parcours
var ring_p := Vector2.ZERO    # point visé
var ring_v := 40.0        # vitesse permise par les prochaines courbes
var hit_t := 0.0          # dernier choc déjà pris en compte
# Esquive.
var ev := 0.0
var ev_s := 1.0           # côté
var ev_brk := false
var ev_from: Car = null
var ev_next := 0.0        # pas de nouvelle esquive de la même voiture avant
# Ce que voit _look.
var look_t := 0.0
var near_d := 9.0         # écart à la voiture la plus proche, épaves comprises
var near_car: Car = null
var left := 9             # voitures en course
var roam := 0.0           # goût du large à cet instant
var grip := 1.0           # adhérence sur laquelle compter, ici ou dans une seconde (glace d'Alaska ; 1 ailleurs)
var wrecks: Array[Car] = []
var lead_ok := 1.0        # 0 quand le point anticipé sort de l'aire
var way_new := false      # route à revérifier
var way_a := 0.0          # écart au cap voulu
var way_s := 0.0          # côté du dernier écart
var way_brk := false
# Caractère, tiré au hasard selon la difficulté.
var gain := 2.0
var lead := 0.7
var pl := 1.0
var hb := false
var rev_at := 40.0
var rev := false
var thr := 1.0
var ro := 0.6             # goût du large
var es := 0.5             # esquives réussies à voir venir
var vg := 12.0            # vitesse à prendre avant de charger (m/s)
var op := 55.0            # exigence sur l'occasion
var pa := 14.0            # patience sans choc (s)
var side := 1             # sens préféré autour de l'arène
var lane := 0.0           # couloir : écart au circuit, vers l'intérieur (m)
var ih := 0.0             # temps depuis que l'objet Nawak est en réserve
var _wp := Vector2.ZERO   # City : point visé par les rues (le but s'il est en vue)
var _wp_t := 0.0          # temps avant de recalculer l'itinéraire
var _wp_on := false       # vrai si le but est caché par un îlot
var dare := 0.8           # Alaska : goût du risque près du ravin et de la glace fragile
var hz := Vector4.ZERO    # Alaska : danger proche de la cible (_hazard), w = 0 s'il n'y en a pas
var hz_a := 0.0           # alignement moi, cible, danger (1 : elle est juste entre les deux)
var push := false         # cible proche et bien placée : on pousse jusqu'au bout
var ice_out := 0.0        # mètres qu'il ose faire derrière la rubalise
var pit_t := randf_range(0.8, 3.4)      # volcan : retard du pilote (s) à comprendre que le sol se fissure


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
	ro = randf_range(0.35, 0.9)
	es = randf_range(0.7, 1.2) * float(df["ex"])
	vg = randf_range(10.0, 15.0)
	op = randf_range(45.0, 65.0)
	pa = randf_range(10.0, 18.0)
	dare = randf_range(0.6, 1.2) * (0.6 + 0.8 * float(df["ex"]))
	side = -1 if randf() < 0.5 else 1
	lane = randf_range(-1.0, 1.5) if arena.kind == Arena.CITY or arena.kind == Arena.MAIS or arena.kind == Arena.ALASKA else randf_range(-1.5, 4.5)
	look_t = randf() * 0.1


static func _wrap(a: float) -> float:
	return wrapf(a, -PI, PI)


static func _heading(c: Car) -> float:
	var f := c.global_basis.z
	return atan2(f.x, f.z)


static func _pos(c: Car) -> Vector2:
	return Vector2(c.global_position.x, c.global_position.z)


static func _vel(c: Car) -> Vector2:
	return Vector2(c.linear_velocity.x, c.linear_velocity.z)


func _cmd(st: float, th: float, br: float, h: bool) -> void:
	car.in_steer = st
	car.in_thr = th
	car.in_brk = br
	car.in_hb = h


## Part au large : rejoint le circuit, dans le sens où la voiture pointe déjà, pour un moment.
func _go_wide() -> void:
	var p := _pos(car)
	var h := _heading(car)
	# Champ de maïs : depuis la cuvette, son tour plutôt que celui des murs.
	var bowl := arena.rings.size() > 1 and _bowl(p) < 1.0 and randf() < 0.75
	ring = arena.rings[1 if bowl else 0]
	var n := ring.size()
	var b := 1e9
	ring_i = 0
	for i in n:
		var q := ring[i]
		var d := (q.x - p.x) * (q.x - p.x) + (q.y - p.y) * (q.y - p.y)
		if d < b:
			b = d
			ring_i = i
	# City : y entrer par la rue la plus facile parmi celles en vue.
	if not arena.blocks.is_empty() and b > 144.0:
		b = 1e9
		for i in range(0, n, 6):
			var q := Vector2(ring[i].x, ring[i].y)
			var e := absf(_wrap(atan2(q.x - p.x, q.y - p.y) - h)) * 14.0 + q.distance_to(p) * 0.3
			if e < b and arena.sight(p, q):
				b = e
				ring_i = i
	var a := ring[ring_i]
	var c := ring[(ring_i + 1) % n]
	var f := ((c.x - a.x) * sin(h) + (c.y - a.y) * cos(h)) / Arena.RING_STEP
	ring_s = side if absf(f) <= 0.2 else (-1 if f < 0.0 else 1)
	wide = true
	bo = 0.0
	look_t = 0.0
	ring_p = Vector2(a.x, a.y)
	ring_v = 40.0
	wide_t = (randf_range(2.5, 6.0) + (2.0 if car.hp < 35.0 else 0.0)) * (0.6 if left < 4 else 1.0)


static func _bowl(p: Vector2) -> float:
	return Vector2(p.x / MaisData.BOWL[0], p.y / MaisData.BOWL[1]).length()


## Meilleure cible : proche, devant, qui se rapproche ou à l'arrêt, de flanc, hors de la mêlée. Un joueur à l'arrêt n'est
## pas plus visé qu'un autre : sans cela, un joueur coincé recevait trois fois plus de chocs qu'avant.
## any faux : seulement une vraie occasion (en vue, assez de champ, peu à tourner), sinon null.
func _pick(cars: Array[Car], spd: float, any: bool) -> Car:
	var best: Car = null
	var bs := 1e9 if any else op
	var p := _pos(car)
	var h := _heading(car)
	for c in cars:
		if c == car or not c.alive:
			continue
		var q := _pos(c)
		var r := q - p
		var d := maxf(r.length(), 0.01)
		var a := absf(_wrap(atan2(r.x, r.y) - h))
		if not any and (a > 1.25 or d < 12.0 or d > 65.0):
			continue
		var k := 0
		for o in cars:
			if o != c and o != car and o.alive and _pos(o).distance_squared_to(q) < 144.0:
				k += 1
		var v := _vel(c)
		var f := c.global_basis.z
		var sc := d * (pl if c.is_player else 1.0) + randf() * 14.0 + a * 12.0 + maxi(0, k - 1) * 9.0 - absf(r.x * f.z - r.y * f.x) / d * 9.0 + v.dot(r) / d * 2.0
		if d < 13.0 and spd < 7.0:
			sc += 16.0
		if v.length_squared() < 6.0 and not c.is_player and not c.remote:
			sc -= 12.0
		if arena.kind == Arena.ALASKA:
			sc -= _lure(q, r / d)
		elif CoteZone.inst and q.x > CoteZone.LINE:      # en zone militaire : plutôt une autre
			sc += 40.0
		if sc < bs and (any or arena.blocks.is_empty() or arena.sight(p, q)):
			bs = sc
			best = c
	return best


## Alaska : danger le plus proche d'un point. x : distance (m) au bord du gouffre ou à la rubalise, (y, z) : direction qui y
## mène, w : 1 pour le gouffre, 2 pour la glace fragile, 0 si les deux sont loin.
static func _hazard(x: float, z: float) -> Vector4:
	var g := AlaskaData.gorge_d(x, z)
	var i := -AlaskaData.thin_d(x, z)
	if g > HZ_GORGE and i > HZ_ICE:
		return Vector4.ZERO
	var n: Vector2
	if i < g:
		n = Vector2(AlaskaData.thin_d(x + 0.4, z) - AlaskaData.thin_d(x - 0.4, z), AlaskaData.thin_d(x, z + 0.4) - AlaskaData.thin_d(x, z - 0.4))
	else:
		n = Vector2(AlaskaData.gorge_d(x - 0.4, z) - AlaskaData.gorge_d(x + 0.4, z), AlaskaData.gorge_d(x, z - 0.4) - AlaskaData.gorge_d(x, z + 0.4))
	n = n.normalized()
	return Vector4(minf(g, i), n.x, n.y, 2.0 if i < g else 1.0)


## Alaska : intérêt d'une cible proche du ravin ou de la rubalise, bien plus fort si je suis du bon côté pour l'y pousser
## (u : direction de moi vers elle).
func _lure(q: Vector2, u: Vector2) -> float:
	var k := _hazard(q.x, q.y)
	if k.w == 0.0:
		return 0.0
	var ice := k.w > 1.5
	return dare * (0.8 if ice else 2.4) * (1.0 - maxf(k.x, 0.0) / (HZ_ICE if ice else HZ_GORGE)) * (14.0 + 34.0 * maxf(0.0, u.x * k.y + u.y * k.z))


## Distance libre en un point (m) : murs et obstacles et, au volcan, les trous dont le pilote a vu les fissures.
func _clear(x: float, z: float) -> float:
	var d := arena.clearance(x, z)
	if ice_out > 0.0:
		var o := AlaskaData.thin_d(x, z)
		if o > -4.0:
			return maxf(d, minf(ice_out - o, -arena.psdf(x, z)))
	return minf(d, arena.pits.gap(x, z, pit_t)) if arena.pits else d


## Longueur libre (m, au plus m) en prenant le cap a à cette vitesse, sur la courbe que les pneus permettent
## (8 m/s² de côté, 1,2 rad/s) : murs, obstacles fixes et épaves.
func _free(a: float, spd: float, m: float) -> float:
	var v := maxf(spd, 5.0)
	var e := maxf(2.5, v * 0.22)
	var w := minf(1.2, 8.0 * grip / v) * e / v
	var hw := float(VehicleTypes.TYPES[car.type_id]["W"]) * 0.5 + 0.7
	var x := car.global_position.x
	var z := car.global_position.z
	var h := atan2(car.linear_velocity.x, car.linear_velocity.z) if spd > 3.0 else _heading(car)
	var p := _clear(x, z)
	var l := 0.0
	while l < m:
		h += clampf(_wrap(a - h), -w, w)
		var sh := sin(h)
		var ch := cos(h)
		x += sh * e
		z += ch * e
		var q := _clear(x, z)
		if q < hw and q < p:
			return l
		p = q
		for c in wrecks:
			var ox := c.global_position.x - x
			var oz := c.global_position.z - z
			var r := c.rad * 0.7 + hw
			var d := ox * ox + oz * oz
			if d < r * r:
				var g := ox * sh + oz * ch
				if g > 0.0 and g * g > 0.25 * d:
					return l
		l += e
	return m


## Cap à tenir : a si la route est libre, sinon le cap libre le plus proche, sinon le plus long, en freinant
## (way_brk). Revu dix fois par seconde.
func _way(a: float, spd: float, m: float) -> float:
	if way_new:
		way_new = false
		way_a = 0.0
		way_brk = false
		if m > 3.0:
			var b := _free(a, spd, m)
			if b < m:
				var k := way_s
				if k == 0.0:
					k = -1.0 if _wrap((atan2(car.linear_velocity.x, car.linear_velocity.z) if spd > 3.0 else _heading(car)) - a) < 0.0 else 1.0
				for q in WAYS:
					var l := _free(a + q * k, spd, m)
					if l > b + 2.0:
						b = l
						way_a = q * k
						if l >= m:
							break
				way_brk = b < m and b < (spd * spd - 25.0) / (14.0 * grip)
			way_s = signf(way_a)
	return a + way_a


## Regarde autour et décide : voisins, épaves, menace, occasion, départ au large.
func _look(cars: Array[Car], spd: float) -> void:
	var p := _pos(car)
	var h := _heading(car)
	var sh := sin(h)
	var ch := cos(h)
	var me := _vel(car)
	var idle := Car.sim_t - car.last_hit_t
	near_d = 1e9
	left = 1
	wrecks.clear()
	grip = minf(1.0 - 0.45 * car.ice, arena.grip_at(p.x + me.x, p.y + me.y))
	var flee := Tsunami.inst != null and Tsunami.inst.threat(p, me)
	var th: Car = null
	var tt := 1.25
	var qx := 0.0
	var qz := 0.0
	for c in cars:
		if c == car or c.drowned or c.sunk >= 0:
			continue
		var r := _pos(c) - p
		var d := r.length()
		var gap := d - c.rad - car.rad
		if gap < near_d:
			near_d = gap
			near_car = c
		if flee and c.alive and d < 12.0 + spd * 1.5 and _vel(c).length_squared() < 9.0:
			wrecks.append(c)           # en fuite devant la vague : une voiture arrêtée se contourne
		if not c.alive:
			if d < 12.0 + spd * 1.5:
				wrecks.append(c)
			continue
		left += 1
		# Vient-elle sur moi : contact prévu dans moins de 1,25 s ? Sauf la cible que je charge de face.
		if d > 36.0:
			continue
		var cv := _vel(c)
		var v := cv - me
		var a := v.length_squared()
		if a < 49.0 or -cv.dot(r) < 4.0 * d:
			continue
		var ti := -r.dot(v) / a
		if ti < 0.08 or ti > tt:
			continue
		var m := r + v * ti
		if m.length_squared() > 0.5 * (c.rad + car.rad) * (c.rad + car.rad):
			continue
		if not wide and c == tgt and spd > 6.0 and absf(_wrap(atan2(r.x, r.y) - h)) < 0.5:
			continue
		th = c
		tt = ti
		qx = m.x * ch - m.y * sh
		qz = m.x * sh + m.y * ch
	# Pas de large pour les deux derniers, ni après trop de temps sans choc (disqualification à 60 s).
	roam = 0.0 if idle > pa or left < 3 else ro * (0.25 if left < 4 else (0.5 if left < 5 else 1.0))
	if left < 3 and wide:
		wide_t = 0.0
	if tgt != null:
		var q := _pos(tgt)
		var l := clampf(q.distance_to(p) / maxf(spd, 6.0), 0.0, 1.4) * lead
		q += _vel(tgt) * l
		lead_ok = 0.0 if _clear(q.x, q.y) < 2.5 else 1.0
	# Alaska : la cible est près du ravin ou de la rubalise. Alignée et proche, on la pousse jusqu'au bout ; vers la glace
	# fragile, on ose la suivre quelques mètres au-delà.
	if arena.kind == Arena.ALASKA:
		hz = Vector4.ZERO
		push = false
		ice_out = 0.0
		if not wide and tgt != null and tgt.alive:
			var q := _pos(tgt)
			hz = _hazard(q.x, q.y)
			if hz.w > 0.0:
				var r := q - p
				var d := maxf(r.length(), 0.01)
				var ice := hz.w > 1.5
				hz_a = (r.x * hz.y + r.y * hz.z) / d
				if d < (15.0 if ice else 20.0) and hz.x < (18.0 if ice else 26.0) and hz_a > 0.45:
					push = true
					t = maxf(t, 0.5)
				if ice and hz.x < 14.0 and car.thin < 0.4:
					ice_out = 9.0 * dare
	# Esquive : vue à temps ou non, une fois par menace ; du côté libre, en freinant si elle passe devant.
	if th != null and ev <= 0.0 and not push and idle < pa and (th != ev_from or Car.sim_t > ev_next):
		ev_from = th
		ev_next = Car.sim_t + 1.6
		if randf() < es:
			var r := _pos(th) - p
			var b := _wrap(atan2(r.x, r.y) - h)
			var flank := absf(b) > 0.7 and absf(b) < 2.3
			var m := 5.0 + spd * 0.8
			ev = randf_range(0.45, 0.75)
			ev_brk = flank and qz > 0.5 and spd < 14.0
			ev_s = (0.5 if b < 0.0 else -0.5) if flank else (-1.0 if qx > 0.0 else 1.0)
			if _free(h + ev_s * 0.9, spd, m) < m and _free(h - ev_s * 0.9, spd, m) >= m:
				ev_s = -ev_s
	if not started:
		started = true
		hit_t = car.last_hit_t
		if randf() < ro * 0.8:
			_go_wide()
	if wide:
		_look_wide(cars, spd, idle, p)
	elif bo <= 0.0:
		# Après un choc s'il reste de l'élan, ou une cible manquée : au large plutôt que de tourner sur place.
		if car.last_hit_t > hit_t:
			hit_t = car.last_hit_t
			if not push and spd > 3.5 and randf() < roam:
				_go_wide()
		elif tgt != null and tgt.alive and spd > 5.0:
			var r := _pos(tgt) - p
			if r.length_squared() < 256.0 and absf(_wrap(atan2(r.x, r.y) - h)) > 1.7:
				if randf() < roam:
					_go_wide()
				else:
					t = 0.0


## Au large : où j'en suis sur le circuit, point à viser, vitesse des prochaines courbes, et le moment de charger.
func _look_wide(cars: Array[Car], spd: float, idle: float, p: Vector2) -> void:
	var n := ring.size()
	var b := 1e9
	var k := ring_i
	var far := not arena.blocks.is_empty() and Vector2(ring[k].x, ring[k].y).distance_squared_to(p) > 200.0
	if far:
		b = 36.0
	else:
		for j in range(-2, 6):
			var i := (ring_i + j * ring_s + n * 2) % n
			var d := Vector2(ring[i].x, ring[i].y).distance_squared_to(p)
			if d < b:
				b = d
				k = i
	ring_i = k
	var i := k
	if not far:
		i = (k + roundi((9.0 + spd * 0.6 + maxf(0.0, sqrt(b) - 6.0) * 0.8) / Arena.RING_STEP) * ring_s + n * 9) % n
	var a := ring[i]
	var c := ring[(i + 1) % n]
	ring_p = Vector2(a.x - (c.y - a.y) / Arena.RING_STEP * lane, a.y + (c.x - a.x) / Arena.RING_STEP * lane)
	if arena.clearance(ring_p.x, ring_p.y) < 4.0:
		ring_p = Vector2(a.x, a.y)
	ring_v = 40.0
	for j in 8:
		var v := ring[(k + j * ring_s + n * 2) % n].z
		ring_v = minf(ring_v, sqrt(v * v + 10.0 * j * Arena.RING_STEP))
	# Charge : assez vite et une occasion, ou temps écoulé (pas depuis le couloir de la grande rampe).
	var hard := idle > pa or wide_t <= 0.0
	if (hard or spd > vg) and not (arena.kind == Arena.SKATEPARK and p.y < -49.0 and absf(p.x) < 42.0 and spd > 4.0):
		var q := _pick(cars, spd, hard)
		if q != null:
			wide = false
			tgt = q
			t = randf_range(3.5, 7.0)
			hit_t = car.last_hit_t
	if tgt == null or not tgt.alive:
		tgt = _pick(cars, spd, true)


func think(cars: Array[Car], dt: float) -> void:
	if not car.alive or car.hold or car.global_basis.y.y < 0.35:
		_cmd(0.0, 0.0, 0.0, false)
		return
	var x := car.global_position.x
	var z := car.global_position.z
	var h := _heading(car)
	var vx := car.linear_velocity.x
	var vz := car.linear_velocity.z
	var spd := Vector2(vx, vz).length()
	t -= dt
	cd = maxf(0.0, cd - dt)
	wide_t -= dt
	ev -= dt
	look_t -= dt
	if look_t <= 0.0:
		look_t = 0.1
		way_new = true
		_look(cars, spd)
	# Volcan : le sol se fissure sous la voiture, en sortir passe avant tout.
	if arena.pits:
		var e := arena.pits.flee(Vector2(x, z), spd, h, pit_t)
		if e.y > 0.5:
			_cmd(0.0 if e.y > 1.5 else clampf(-_wrap(e.x - h) * gain, -1.0, 1.0), 0.0 if e.y > 1.5 else 1.0, 1.0 if e.y > 1.5 else 0.0, false)
			return

	if tgt == null or not tgt.alive or (t <= 0.0 and not wide):
		tgt = _pick(cars, spd, true)
		t = randf_range(3.0, 7.0)
	if tgt == null:
		_cmd(0.0, 0.0, 0.0, false)
		return

	if un_t > 0.0 and CoteZone.inst and CoteZone.inst.backs_in(car):      # jamais dans la zone militaire en se dégageant
		un_t = 0.0
	if un_t > 0.0:
		un_t -= dt
		_cmd(un_st, 0.0 if un_rev else 1.0, 1.0 if un_rev else 0.0, false)
		return

	# Pacific Fury : poussée au-delà des barrières, elle ressort au plus court ; sur le talus sous l'hôtel, elle descend à la plage.
	# En marche arrière si le nez pointe de l'autre côté.
	if CoteZone.inst:
		var o := CoteZone.inst.way_out(car)
		if o != INF:
			var e := _wrap(o - h)
			var rv := absf(e) > 1.7
			_cmd(clampf((_wrap(e + PI) if rv else -e) * gain, -1.0, 1.0), 0.0 if rv else 1.0, 1.0 if rv else 0.0, false)
			bo = 0.0
			if spd < 1.1:
				stuck += dt
			else:
				stuck = maxf(0.0, stuck - dt * 2.0)
			if stuck > 1.0:
				stuck = 0.0
				un_t = 0.7
				un_rev = not rv
				un_st = -1.0 if randf() < 0.5 else 1.0
			return

	# Pacific Fury, alerte au tsunami : cap sur le sec le plus proche, et on n'en sort pas avant le reflux.
	if Tsunami.inst and Tsunami.inst.threat(Vector2(x, z), _vel(car)):
		var dr := Tsunami.away(x, z)
		var a := _way(atan2(dr.x, dr.y), spd, 10.0 + spd * 1.4)
		var st := clampf(-_wrap(a - h) * gain, -1.0, 1.0)
		if Tsunami.edge(x, z) <= 0.0 and sin(h) * dr.x + cos(h) * dr.y < 0.1:
			# Au sec, le nez vers l'eau : on freine, puis on recule en se retournant.
			var va := _vel(car)
			_cmd(st if va.x * sin(h) + va.y * cos(h) > 1.5 else -st, 0.0, 1.0, false)
			stuck = 0.0
			return
		_cmd(st, 0.0 if way_brk else 1.0, 0.7 if way_brk else 0.0, false)
		if spd < 1.1:
			stuck += dt
		else:
			stuck = maxf(0.0, stuck - dt * 2.0)
		if stuck > 1.2:
			stuck = 0.0
			_unstick(1.0 if randf() < 0.5 else -1.0)
		return

	var tx := tgt.global_position.x
	var tz := tgt.global_position.z
	var dx := tx - x
	var dz := tz - z
	var d := Vector2(dx, dz).length()
	var nose := _wrap(atan2(dx, dz) - h)
	if car.item != "" and Nawak.inst:
		_use_item(cars, d, nose, h, dt)

	# Temps passé collé à une autre voiture à basse vitesse.
	if near_d < 1.3 and spd < 4.5:
		glue += dt
	else:
		glue = maxf(0.0, glue - dt * 2.0)

	# Prendre du champ : après être resté collé, ou quand la cible est trop près pour un vrai choc.
	# Ensuite le large (bo_wide), ou un court élan.
	if not (bo > 0.0) and (glue > (2.5 if push else 0.5) or (not wide and not push and cd <= 0.0 and d < 11.0 and spd < 6.0)):
		bo_from = near_car if glue > 0.5 else tgt
		bo = randf_range(2.4, 3.4)
		cd = bo + randf_range(1.5, 3.0)
		bo_wide = wide or randf() < roam
		bo_d = randf_range(7.0, 11.0) if bo_wide else randf_range(14.0, 18.0)
		bo_rev = absf(_wrap(atan2(bo_from.global_position.x - x, bo_from.global_position.z - z) - h)) < 1.9
		glue = 0.0
		if not bo_rev and bo_wide:
			_go_wide()
	if bo > 0.0:
		bo -= dt
		var b := Vector2(bo_from.global_position.x - x, bo_from.global_position.z - z)
		var bn := _wrap(atan2(b.x, b.y) - h)
		if bo_rev:
			var r: float = float(VehicleTypes.TYPES[car.type_id]["L"]) * 0.5 + 3.0
			if _clear(x - sin(h) * r + vx * 0.5, z - cos(h) * r + vz * 0.5) < 2.0:
				bo = 0.0
			_cmd(clampf(bn * gain * 0.8, -1.0, 1.0), 0.0, 1.0, false)
		else:
			var a := _way(h + clampf(bn * 0.12, -0.2, 0.2), spd, 10.0 + spd * 1.4 / grip)
			_cmd(clampf(-_wrap(a - h) * gain, -1.0, 1.0), 0.0 if way_brk else 0.9, 0.7 if way_brk else 0.0, false)
		if b.length() > bo_d and (bo_wide or absf(bn) < (0.6 if bo_rev else 1.2)):
			bo = 0.0
		if bo <= 0.0 and bo_wide:
			_go_wide()
		if spd < 1.1:
			stuck += dt
		else:
			stuck = maxf(0.0, stuck - dt * 2.0)
		if stuck > 1.2:
			stuck = 0.0
			bo = 0.0
			_unstick(1.0 if randf() < 0.5 else -1.0)
		return

	# Charge : vise là où sera la cible, plein gaz. Au large : un point du circuit, plus loin.
	var ld := clampf(d / maxf(spd, 6.0), 0.0, 1.4) * lead * lead_ok
	var goal := ring_p if wide else Vector2(tx + tgt.linear_velocity.x * ld, tz + tgt.linear_velocity.z * ld)
	if Tsunami.inst:
		goal = Tsunami.inst.dry(goal)        # la cible est dans l'eau : on l'attend au bord
	elif hz.w > 0.0 and not wide and not push and d > 7.0:
		# Alaska : passe du côté d'où le choc l'enverra dans le ravin ou au large.
		goal -= Vector2(hz.y, hz.z) * minf(d * 0.45, 12.0) * (1.0 - maxf(0.0, hz_a))
	var des := atan2(goal.x - x, goal.y - z)
	var m := goal.distance_to(Vector2(x, z)) if wide else d - 3.0
	# City : but caché par un îlot, on le rejoint par les rues, de carrefour en carrefour.
	if not arena.blocks.is_empty():
		_wp_t -= dt
		if _wp_t <= 0.0:
			_wp_t = randf_range(0.18, 0.3)
			_wp = arena.route(Vector2(x, z), goal)
			_wp_on = _wp.distance_squared_to(goal) > 0.01
		if _wp_on:
			des = atan2(_wp.x - x, _wp.y - z)
			m = _wp.distance_to(Vector2(x, z))
	# Champ de maïs : une cible de l'autre côté d'une bande de maïs se rejoint par la cuvette.
	elif arena.kind == Arena.MAIS and d > 16.0 and not wide and _bowl(Vector2(x, z)) > 1.02:
		var v := MaisData.via_bowl((x + tx) * 0.5, (z + tz) * 0.5, arena.sdf((x + tx) * 0.5, (z + tz) * 0.5))
		if v != Vector2.INF:
			des = atan2(v.x - x, v.y - z)
	# De temps en temps, un coup de cul pour ménager un moteur fatigué, si la cible est juste derrière.
	# Glace fragile (Alaska) : elle en sort au plus court, en marche arrière si le nez pointe au large.
	var off := AlaskaData.thin_d(x + vx * 0.6, z + vz * 0.6) if arena.kind == Arena.ALASKA else -9.0
	var go_rev := not wide and rev and off < -3.0 and car.hp < rev_at and d < 9.0 and absf(nose) > 2.5
	if off > ice_out:
		var n := arena.asdf_normal(x, z)
		des = atan2(-n.x, -n.y)
		go_rev = absf(_wrap(des - h)) > 1.5
		way_brk = false
		ev = 0.0
	elif not go_rev:
		# Alaska : regarde aussi derrière une cible proche, sur ce qu'il lui faut pour ralentir à 14 m/s, sauf s'il la charge
		# vers le ravin : elle est entre le vide et lui.
		if arena.kind == Arena.ALASKA and not (hz.w == 1.0 and hz_a > 0.6):
			m = maxf(m, (spd * spd - 196.0) / (14.0 * grip))
		des = h + ev_s * 0.9 if ev > 0.0 else _way(des, spd, minf(m, 10.0 + spd * 1.4 / grip))
	var diff := _wrap(des - (h + PI if go_rev else h))
	if (car.in_thr > 0.5 or car.in_brk > 0.5) and spd < 1.1:
		stuck += dt
	else:
		stuck = maxf(0.0, stuck - dt * 2.0)
	if stuck > 1.4:
		stuck = 0.0
		_unstick(-1.0 if (diff < 0.0) == (randf() < 0.8) else 1.0)
		return
	if go_rev:
		_cmd(clampf(diff * gain, -1.0, 1.0), 0.0, 1.0, false)
		return
	# Vitesse que permet le virage : courbes du circuit, ou cible lointaine sur le côté.
	var a := absf(diff)
	var vmax := 99.0
	if wide:
		vmax = ring_v
	elif a > 0.35 and d > 14.0:
		vmax = maxf(8.0, sqrt(5.0 * grip * d / sin(minf(a, 1.57))))
	var brk := 0.0
	if ev > 0.0:
		brk = 1.0 if ev_brk else 0.0
	elif way_brk or spd > vmax + (2.0 if wide else 4.0):
		brk = 0.7
	var th := 0.0 if brk > 0.0 or spd > vmax + (0.0 if wide else 1.0) else (1.0 if a < 1.3 else 0.55) * thr
	# Vers le ravin : à fond jusqu'au choc ; ensuite, ou si la cible s'échappe, il freine au dernier moment, plus tard s'il
	# est joueur (il lui arrive d'y tomber aussi).
	if push and hz.w == 1.0 and (Car.sim_t - car.last_hit_t < 1.5 or absf(nose) > 0.5):
		var v := vx * hz.y + vz * hz.z
		if v > 0.0 and AlaskaData.gorge_d(x, z) - float(VehicleTypes.TYPES[car.type_id]["L"]) * 0.5 < v * v / (22.0 + 10.0 * dare):
			th = 0.0
			brk = 1.0
	_cmd(clampf(-diff * gain, -1.0, 1.0), th, brk, hb and a > 1.2 and spd > 9.0 and ev <= 0.0)


## Se dégage : repart dans l'autre sens, roues braquées pour ramener le nez du côté s du cap (demi-tour en trois temps).
func _unstick(s: float) -> void:
	un_t = randf_range(0.9, 1.6)
	un_rev = car.gear > 0
	un_st = s if un_rev else -s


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
