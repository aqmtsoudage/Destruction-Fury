class_name VolcanPits
extends Node
## « Le réveil du volcan » : effondrements. À 30 s de match, puis quatre fois encore, le sol de la caldeira se fissure,
## s'écroule et la lave remonte au fond du trou, ouvert jusqu'à la fin. Une voiture qui s'y trouve est engloutie : elle est
## éliminée, s'enfonce dans la lave et disparaît (Main._rules).
## Lieux et instants : VolcanData.PITS, tirés du seul temps de match, donc les mêmes pour tous les joueurs d'une partie en
## ligne. Les hauteurs de l'arène (Arena.height_at) et la collision du sol suivent la forme dessinée par ground_volcan.
## Derrière les menus rien ne s'ouvre : la surprise est gardée pour le match. Mêmes règles que VOP dans docs/index.html.

signal message(text: String)

const IN := 0.93                 # part du trou où le milieu d'une voiture est pris
const EDGE := 1.02               # la même, pour une voiture arrêtée en équilibre sur le bord : elle bascule
const EVERY := 0.03              # lave qui monte : la collision suit par pas de 3 cm

var arena: Arena
var st: Array[Vector4] = []      # état de chaque effondrement (VolcanData.pit_state)
var _h: PackedFloat32Array       # hauteurs courantes, celles que lit Arena.height_at
var _h0: PackedFloat32Array      # sol d'origine
var _rc: Array[Vector3i] = []    # carré de points de chaque trou : colonne, rangée, côté
var _w: Array[PackedFloat32Array] = []      # part de la profondeur en chaque point du carré
var _map: Array[HeightMapShape3D] = []
var _dug: Array[Vector2] = []    # chute et lave déjà appliquées
var _was: Array[float] = []      # secondes depuis la chute au pas précédent
var _sunk: Array[Dictionary] = []
var _main: Main


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Effondrements"
	_h0 = arena.data.height.duplicate()
	_h = arena.data.height.duplicate()
	arena.data.height = _h
	var res: int = arena.data.height_res
	for i in VolcanData.PITS.size():
		var p: Array = VolcanData.PITS[i]
		var half := ceili(float(p[2]) * 1.22 * res) + 2
		var i0 := roundi((float(p[0]) + arena.data.origin_x) * res) - half
		var j0 := roundi((float(p[1]) + arena.data.origin_z) * res) - half
		var n := half * 2 + 1
		_rc.append(Vector3i(i0, j0, n))
		var w := PackedFloat32Array()
		w.resize(n * n)
		for j in n:
			for k in n:
				w[j * n + k] = 1.0 - smoothstep(float(VolcanData.PIT[1]), 1.0,
					VolcanData.pit_r(i, float(i0 + k) / res - arena.data.origin_x, float(j0 + j) / res - arena.data.origin_z))
		_w.append(w)
		_dug.append(Vector2.ZERO)
		_was.append(-1e3)
		st.append(VolcanData.pit_state(i, -1.0))


## Grande collision du sol (hauteurs en points) : trouée sous chaque carré, que build() referme par une petite collision
## refaite pendant la chute sans toucher à la grande.
func pierce(map: PackedFloat32Array) -> void:
	for r in _rc:
		for j in range(1, r.z - 1):
			for k in range(1, r.z - 1):
				map[(r.y + j) * arena.data.height_x + r.x + k] = NAN


func build(body: StaticBody3D) -> void:
	var sc := 1.0 / arena.data.height_res
	for i in _rc.size():
		var r := _rc[i]
		var hm := HeightMapShape3D.new()
		hm.map_width = r.z
		hm.map_depth = r.z
		_map.append(hm)
		_fill(i)
		var cs := CollisionShape3D.new()
		cs.shape = hm
		cs.scale = Vector3(sc, sc, sc)
		cs.position = Vector3((r.x + (r.z - 1) * 0.5) * sc - arena.data.origin_x, 0.0, (r.y + (r.z - 1) * 0.5) * sc - arena.data.origin_z)
		body.add_child(cs)


func _fill(i: int) -> void:
	var r := _rc[i]
	var res := float(arena.data.height_res)
	var m := PackedFloat32Array()
	m.resize(r.z * r.z)
	for j in r.z:
		var o := (r.y + j) * arena.data.height_x + r.x
		for k in r.z:
			m[j * r.z + k] = _h[o + k] * res
	_map[i].map_data = m


## Creuse le trou i dans l'état s : hauteurs de l'arène, puis collision.
func _dig(i: int, s: Vector4) -> void:
	var r := _rc[i]
	var w := _w[i]
	var dk: float = float(VolcanData.PIT[0]) * s.x
	for j in r.z:
		var o := (r.y + j) * arena.data.height_x + r.x
		for k in r.z:
			var q := w[j * r.z + k]
			_h[o + k] = maxf(_h0[o + k] - dk * q, s.z) if q > 0.0 else _h0[o + k]
	arena.data.height = _h
	_fill(i)
	_dug[i] = Vector2(s.x, s.z)


## Instant du match (s) ; négatif derrière les menus, où le sol reste entier.
func clock() -> float:
	if arena.decor and arena.decor.volcan and arena.decor.volcan.force >= 0.0:
		return arena.decor.volcan.force
	if _main == null:
		_main = arena.get_parent() as Main
	return -1.0 if _main == null or _main.state == Main.State.MENU else Car.sim_t


func _physics_process(dt: float) -> void:
	var t := clock()
	for i in st.size():
		var s := VolcanData.pit_state(i, t)
		st[i] = s
		if s.x != _dug[i].x or (s.x > 0.0 and absf(s.z - _dug[i].y) > (EVERY if s.w < 5.5 else 1e-4)):
			_dig(i, s)
		var was := _was[i]
		_was[i] = s.w
		if s.w < was or s.w - was > 1.0:
			continue                   # premier pas, ou instant figé par un essai : ni bruit ni message
		var p: Array = VolcanData.PITS[i]
		var c := Vector3(p[0], p[5], p[1])
		if was < -float(VolcanData.PIT[2]) and s.w >= -float(VolcanData.PIT[2]):
			message.emit("Le sol se fissure !")
			Sound.play_at("thunder", c, 0.7, 0.62)
		elif was < 0.0 and s.w >= 0.0:
			if i == 0:
				message.emit("Le sol s'effondre !")
			Sound.play_at("crash_heavy_3", c, 1.7, 0.5)
			Sound.play_at("boom", c, 1.5, 0.6)
			_wake(i)
		if s.x > 0.35:
			_burn_loose(i)
	_sink(dt)


## Objets posés sur le sol qui s'ouvre : ils tombent avec lui.
func _wake(i: int) -> void:
	if arena.props == null:
		return
	for b in arena.props.get_children():
		var r := b as RigidBody3D
		if r and VolcanData.pit_r(i, r.global_position.x, r.global_position.z) < 1.3:
			r.sleeping = false


## Objets et débris tombés dans la lave : ils y brûlent.
func _burn_loose(i: int) -> void:
	if arena.props:
		for b in arena.props.get_children():
			var r := b as RigidBody3D
			if r and VolcanData.pit_r(i, r.global_position.x, r.global_position.z) < IN and r.global_position.y < float(VolcanData.PITS[i][5]) - 0.5:
				_flare(r.global_position, 5)
				r.queue_free()
	if Fx.inst:
		Fx.inst.drop_debris(func(p: Vector3) -> bool: return VolcanData.pit_r(i, p.x, p.z) < IN)


## Effondrement où se trouve la voiture, -1 si aucun : son milieu est au-dessus du trou et elle ne le survole pas.
func at(c: Car) -> int:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var hh := float(t["ride"]) + float(t["H"]) * 0.5
	var p := c.global_transform * Vector3(0.0, hh, 0.0)
	var lim := EDGE if c.linear_velocity.length() < 0.5 else IN
	for i in st.size():
		if st[i].x > 0.35 and VolcanData.pit_r(i, p.x, p.z) < lim and p.y < _ground0(p.x, p.z) + hh + 0.35:
			return i
	return -1


## Hauteur du sol d'origine.
func _ground0(x: float, z: float) -> float:
	var res := float(arena.data.height_res)
	var i := clampi(roundi((x + arena.data.origin_x) * res), 0, arena.data.height_x - 1)
	var j := clampi(roundi((z + arena.data.origin_z) * res), 0, arena.data.height_z - 1)
	return _h0[j * arena.data.height_x + i]


## La lave prend la voiture : elle quitte la physique du jeu, tombe, s'enfonce et disparaît (même suite que voSink dans
## docs/index.html).
func swallow(c: Car, i: int) -> void:
	if c.sunk >= 0:
		return
	c._sleep(false)                  # une épave endormie coule aussi
	c.sunk = i
	c.fell = true
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var v := c.linear_velocity
	c.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
	c.freeze = true
	c.collision_layer = 0
	c.collision_mask = 0
	c.contacts.clear()               # le dernier choc ne doit pas être rejoué à chaque pas
	_sunk.append({"c": c, "v": v, "top": float(t["ride"]) + float(t["H"]) + float(t.get("cabH", 0.0)), "ax": Vector3(randf_range(0.6, 1.0), 0.0, randf_range(-0.6, 0.6)).normalized(), "hit": false, "a": 0.0, "t": 0.0})


func _sink(dt: float) -> void:
	for q in _sunk.duplicate():
		if not is_instance_valid(q["c"]):
			_sunk.erase(q)
			continue
		var c: Car = q["c"]
		c.rpm *= exp(-4.0 * dt)
		var i := c.sunk
		var p: Array = VolcanData.PITS[i]
		var v: Vector3 = q["v"]
		var xf := c.global_transform
		var o := xf.origin
		var top: float = q["top"]
		var ly := st[i].z
		if o.y > ly:
			v.y = maxf(v.y, -14.0) - 9.8 * dt
		else:
			if not q["hit"]:
				q["hit"] = true
				_flare(Vector3(o.x, ly + 0.1, o.z), 26)
				Sound.play_at("splash", Vector3(o.x, ly, o.z), 1.6, 0.6)
				Sound.play_at("flame", Vector3(o.x, ly, o.z), 1.2, 0.7)
			v.y += (-(top + 0.5) / 2.3 - v.y) * (1.0 - exp(-7.0 * dt))      # la lave est épaisse : même durée pour tous
			v.x *= exp(-3.2 * dt)
			v.z *= exp(-3.2 * dt)
			var ang := minf(0.42 - float(q["a"]), 0.3 * dt)
			q["a"] = float(q["a"]) + ang
			xf.basis = xf.basis.rotated((xf.basis * (q["ax"] as Vector3)).normalized(), ang).orthonormalized()
			if randf() < dt * 22.0:
				_flare(Vector3(o.x + randf_range(-1.0, 1.0), ly + 0.1, o.z + randf_range(-1.6, 1.6)), 1)
		o += v * dt
		# La paroi d'en face l'arrête, puis elle glisse vers le milieu du trou.
		var w := Vector3(o.x - float(p[0]), 0.0, o.z - float(p[1])).normalized()
		if VolcanData.pit_r(i, o.x, o.z) > 0.8 and v.dot(w) > 0.0 and float(q["t"]) > 0.15:
			v -= w * v.dot(w) * 1.25
		q["t"] = float(q["t"]) + dt
		var k := 1.0 - exp(-1.5 * minf(1.0, float(q["t"])) * dt)
		o.x += (float(p[0]) - o.x) * k
		o.z += (float(p[1]) - o.z) * k
		xf.origin = o
		c.global_transform = xf
		q["v"] = v
		if o.y < ly - top - 0.35:
			_flare(Vector3(o.x, ly + 0.1, o.z), 14)
			c.visible = false
			c.process_mode = Node.PROCESS_MODE_DISABLED
			_sunk.erase(q)


## Gerbe de lave et de fumée.
func _flare(p: Vector3, n: int) -> void:
	var fx := Fx.inst
	if fx == null:
		return
	for k in n:
		var a := randf() * TAU
		var s := randf_range(0.6, 3.4)
		fx.spark.emit(p, Vector3(cos(a) * s, randf_range(2.5, 8.0), sin(a) * s), randf_range(0.5, 1.2), randf_range(0.12, 0.3), 0.0, Color(1.0, randf_range(0.35, 0.62), 0.1, 1.0), 9.8)
		if k % 2 == 0:
			fx.fire.emit(p, Vector3(cos(a) * s * 0.3, randf_range(0.8, 2.2), sin(a) * s * 0.3), randf_range(0.4, 0.8), randf_range(0.5, 0.9), 1.4, Color(1.0, 0.55, 0.16, 0.8), 0.0)
			fx.smoke.emit(p, Vector3(cos(a) * s * 0.3, randf_range(1.0, 2.2), sin(a) * s * 0.3), randf_range(1.2, 2.2), 0.7, 1.8, Color(0.20, 0.17, 0.18, 0.34), -0.3)


## Distance (m) au trou le plus proche dont un pilote d'IA a vu les fissures ; react : secondes qu'il met à les voir.
## 99 si aucun. Les lueurs des bombes de lave comptent aussi (VolcanBombs). Même calcul que voGap dans docs/index.html.
func gap(x: float, z: float, react: float) -> float:
	var g := _hole(x, z, react)
	for b in arena.bombs.seen(react):
		g = minf(g, Vector2(b.x - x, b.y - z).length() - b.z)
	return g


func _hole(x: float, z: float, react: float) -> float:
	var g := 99.0
	if st.is_empty() or st[0].w <= -float(VolcanData.PIT[2]):
		return g
	for i in st.size():
		if st[i].w >= react - float(VolcanData.PIT[2]):
			var q: Array = VolcanData.PITS[i]
			g = minf(g, Vector2(float(q[0]) - x, float(q[1]) - z).length() - float(q[2]) * 1.12)
	return g


## Pilote d'IA surpris sur un sol qui se fissure ou sous une bombe de lave (même calcul que voFlee dans docs/index.html). p : place ; sp : vitesse ;
## h : cap. Rend x : cap à prendre ; y : 0 rien à fuir, 1 pleins gaz, 2 en marche arrière.
func flee(p: Vector2, sp: float, h: float, react: float) -> Vector2:
	for i in st.size():
		var a := st[i].w
		if a < react - float(VolcanData.PIT[2]) or a >= 0.0:
			continue
		var q: Array = VolcanData.PITS[i]
		var o := _out(p, sp, h, Vector2(q[0], q[1]), float(q[2]) * 1.12, -a)
		if o != Vector2.ZERO:
			return o
	for b in arena.bombs.seen(react):
		var o := _out(p, sp, h, Vector2(b.x, b.y), b.z, b.w)
		# Fuir une bombe pour tomber dans un effondrement serait pire : le pilote garde alors sa route.
		if o != Vector2.ZERO and _hole(p.x + sin(o.x) * 8.0, p.y + cos(o.x) * 8.0, react) > 2.0:
			return o
	return Vector2.ZERO


## Sortie d'un cercle dangereux (centre c, rayon r) dans left secondes ; zéro si la voiture n'y est pas.
func _out(p: Vector2, sp: float, h: float, c: Vector2, r: float, left: float) -> Vector2:
	var d := c - p
	var l := d.length()
	if l > r + 1.2:
		return Vector2.ZERO
	# Tout droit si la voiture sort à temps, sinon par le bord le plus proche.
	var b := d.dot(Vector2(sin(h), cos(h)))
	if b + sqrt(maxf(0.0, r * r - l * l + b * b)) < maxf(sp, 5.0) * left:
		return Vector2(h, 1.0)
	var away := atan2(-d.x, -d.y)
	return Vector2(away, 2.0 if absf(angle_difference(h, away)) > 1.9 and sp < 7.0 else 1.0)
