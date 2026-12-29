class_name VolcanBombs
extends Node3D
## « Le réveil du volcan » : grand spectacle. Après 50 s de jeu, le volcan projette de la lave sans pause jusqu'à la fin du
## match, avec une reprise toutes les RAIN[0] secondes ; ses bombes retombent au hasard sur la carte. Une lueur au sol annonce chaque impact ; les véhicules
## proches prennent des dégâts selon leur distance.
## Le tirage vient d'une graine tirée à chaque match ; en ligne, elle vient de la description du match, donc tous les joueurs
## voient les mêmes bombes aux mêmes endroits et chacun calcule les dégâts de sa voiture (Car.hurt). Rien ne tombe derrière
## les menus. Mêmes règles que VOB dans docs/index.html.

signal message(text: String)

const REAL := 16                 # emplacements des bombes de l'arène, puis de celles qui retombent sur les pentes du volcan
const SLOTS := 32
const MARKS := 8                 # lueurs au sol en même temps
const COOL := 6.0                # temps que met l'impact à refroidir (s)
const M32 := 0xFFFFFFFF

var arena: Arena
var list: Array[Dictionary] = []      # bombes en cours : t instant d'impact, p place, s taille (m), r souffle (m), k 0 en vol, 1 annoncée, 2 tombée
var draw_seed := 1
var _main: Main
var _last := 1e9
var _next := 0                   # prochaine éruption à tirer
var _n := 0                      # bombes déjà tirées (emplacement suivant)
var _shots: Array[Dictionary] = []    # tirs à venir : at départ, i emplacement, to, fly ; un emplacement ne resert qu'après l'impact
var _a := 0
var _to := PackedVector4Array()       # place et instant d'impact
var _fly := PackedVector4Array()      # durée du vol, taille
var _streak: ShaderMaterial
var _rocks: MultiMesh
var _marks: Array[MeshInstance3D] = []
var _mark_i := 0
var _chunk: ArrayMesh
var _chunk_mat: StandardMaterial3D


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Bombes de lave"


func _ready() -> void:
	_to.resize(SLOTS)
	_fly.resize(SLOTS)
	_build_streaks()
	var rock := _rock(1, 7)
	_rocks = MultiMesh.new()
	_rocks.transform_format = MultiMesh.TRANSFORM_3D
	_rocks.mesh = rock
	_rocks.instance_count = REAL
	_rocks.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = _rocks
	var rm := ShaderMaterial.new()
	rm.shader = preload("res://shaders/volcan_roche.gdshader")
	mi.material_override = rm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-500.0, -50.0, -500.0), Vector3(1000.0, 500.0, 2000.0))
	add_child(mi)
	_chunk = _rock(0, 3)
	_chunk_mat = StandardMaterial3D.new()
	_chunk_mat.albedo_color = Color(0.20, 0.17, 0.175)
	_chunk_mat.roughness = 0.92
	for i in MARKS:
		var m := MeshInstance3D.new()
		var sm := ShaderMaterial.new()
		sm.shader = preload("res://shaders/volcan_impact.gdshader")
		sm.set_shader_parameter("mat_tex", VolcanDecor.tex("mat"))
		sm.render_priority = 2
		m.material_override = sm
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.visible = false
		add_child(m)
		_marks.append(m)


## Traînées et têtes incandescentes : tout le vol est calculé par le shader à partir de l'instant d'impact.
func _build_streaks() -> void:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	for i in SLOTS * 2:
		for q: Vector2 in [Vector2(-1, 0), Vector2(1, 0), Vector2(1, 1), Vector2(-1, 1)]:
			v.append(Vector3.ZERO)
			uv.append(q)
			uv2.append(Vector2(i % SLOTS, i / SLOTS))
		idx.append_array([i * 4, i * 4 + 2, i * 4 + 1, i * 4, i * 4 + 3, i * 4 + 2])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_streak = ShaderMaterial.new()
	_streak.shader = preload("res://shaders/volcan_bombe.gdshader")
	_streak.render_priority = 3
	_streak.set_shader_parameter("g", VolcanData.RAIN[2])
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _streak
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-5000.0, -5000.0, -5000.0), Vector3(10000.0, 10000.0, 10000.0))
	add_child(mi)


## Bloc de lave anguleux de rayon 1 : croûte sombre et creux incandescents (couleurs affichées).
func _rock(sub: int, sd: int) -> ArrayMesh:
	var f := (1.0 + sqrt(5.0)) * 0.5
	var p: Array[Vector3] = [Vector3(-1, f, 0), Vector3(1, f, 0), Vector3(-1, -f, 0), Vector3(1, -f, 0), Vector3(0, -1, f), Vector3(0, 1, f),
		Vector3(0, -1, -f), Vector3(0, 1, -f), Vector3(f, 0, -1), Vector3(f, 0, 1), Vector3(-f, 0, -1), Vector3(-f, 0, 1)]
	var t: Array = [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
		3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1]
	for it in sub:
		var o: Array = []
		for i in range(0, t.size(), 3):
			var a: int = t[i]
			var b: int = t[i + 1]
			var c: int = t[i + 2]
			var n := p.size()
			p.append_array([(p[a] + p[b]).normalized(), (p[b] + p[c]).normalized(), (p[c] + p[a]).normalized()])
			o.append_array([a, n, n + 2, n, b, n + 1, n + 2, n + 1, c, n, n + 1, n + 2])
		t = o
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for i in range(0, t.size(), 3):
		for k: int in [i, i + 2, i + 1]:
			var q := p[t[k]].normalized()
			var h := sin(q.x * 5.1 + sd) * sin(q.y * 4.3 + sd * 2.0) + 0.6 * sin(q.z * 7.7 + sd * 3.0)
			var hot := smoothstep(-0.1, -0.9, h)
			st.set_color(Color(0.13, 0.10, 0.11).lerp(Color(1.0, 0.46, 0.10), hot))
			st.add_vertex(q * (1.0 + 0.17 * h))
	st.generate_normals()
	return st.commit()


# ---------------------------------------------------------------- tirage

## Nombre suivant du tirage, 0 à 1 (mulberry32, comme dans docs/index.html).
func _r() -> float:
	_a = (_a + 0x6D2B79F5) & M32
	var t := ((_a ^ (_a >> 15)) * (1 | _a)) & M32
	t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32) ^ t
	return float((t ^ (t >> 14)) & M32) / 4294967296.0


## Bombes de l'éruption k.
func _shoot(k: int) -> void:
	var rn: Array = VolcanData.RAIN
	var ra: Array = VolcanData.RAIN_AT
	var t0: float = VolcanData.PHASE[3] + k * float(rn[0])
	var n := mini(int(rn[6]), int(rn[5]) + k)
	for j in n:
		_a = (draw_seed + k * 7919 + j * 104729) & M32
		_r()
		var at := Vector2.ZERO
		for i in 40:
			if _r() < float(ra[4]):
				var an := _r() * TAU
				var q := sqrt(_r())
				at = Vector2(float(ra[0]) + cos(an) * q * float(ra[2]), float(ra[1]) + sin(an) * q * float(ra[3]))
			else:
				at = Vector2((_r() * 2.0 - 1.0) * float(ra[5]), (_r() * 2.0 - 1.0) * float(ra[6]))
			if open(at.x, at.y):
				break
		var s := 0.5 + 0.65 * pow(_r(), 2.0)
		var b := {"t": t0 + float(rn[1]) + float(rn[4]) * (j + _r()) / n, "p": Vector3(at.x, arena.height_at(at.x, at.y), at.y), "s": s,
			"r": float(VolcanData.BLAST[0]) + float(VolcanData.BLAST[1]) * s, "k": 0}
		list.append(b)
		var p: Vector3 = b["p"]
		_shots.append({"at": float(b["t"]) - float(rn[1]), "i": _n % REAL, "to": Vector4(p.x, p.y, p.z, b["t"]), "fly": Vector4(rn[1], s, 0.0, 0.0)})
		_n += 1
	# Gerbe du cratère : des bombes qui retombent sur les pentes du volcan, serrées au début puis jusqu'à la reprise suivante.
	for j in SLOTS - REAL:
		_a = (draw_seed + k * 7919 + j * 15485863 + 13) & M32
		_r()
		var an := _r() * TAU
		var l := 110.0 + 330.0 * _r()
		var d := 7.5 + 4.5 * _r()
		var c := VolcanData.CRATER
		var at := t0 + float(rn[0]) * pow((j + _r()) / (SLOTS - REAL), 1.6)
		_shots.append({"at": at, "i": REAL + j, "to": Vector4(c.x + cos(an) * l, c.y - l * 0.6, c.z + sin(an) * l, at + d), "fly": Vector4(d, 4.0 + 4.0 * _r(), 0.0, 0.0)})


## Confie au shader les tirs qui partent.
func _launch(t: float) -> void:
	var some := false
	for i in range(_shots.size()):
		var q := _shots[i]
		if float(q["at"]) <= t:
			_to[q["i"]] = q["to"]
			_fly[q["i"]] = q["fly"]
			some = true
	if some:
		_shots = _shots.filter(func(q: Dictionary) -> bool: return float(q["at"]) > t)
		_streak.set_shader_parameter("bomb", _to)
		_streak.set_shader_parameter("fly", _fly)


## Une bombe peut tomber ici : sur l'aire, hors du tunnel, de son îlot et des effondrements.
func open(x: float, z: float) -> bool:
	if arena.clearance(x, z) < 2.5 or VolcanData.roof(x, z) < 100.0:
		return false
	for i in VolcanData.PITS.size():
		if VolcanData.pit_r(i, x, z) < 1.3:
			return false
	return true


func _reset() -> void:
	list.clear()
	_shots.clear()
	_next = 0
	_n = 0
	for i in SLOTS:
		_to[i] = Vector4(0.0, 0.0, 0.0, -1e4)
		_fly[i] = Vector4(1.0, 0.0, 0.0, 0.0)
	_streak.set_shader_parameter("bomb", _to)
	_streak.set_shader_parameter("fly", _fly)
	for m in _marks:
		m.visible = false
	draw_seed = int((Net.game as Dictionary).get("id", 1)) & M32 if Net.game != null else randi()


# ---------------------------------------------------------------- match

func _physics_process(_dt: float) -> void:
	var t := arena.pits.clock()
	if t < _last - 0.5:
		_reset()
	var was := _last
	_last = t
	var t0: float = VolcanData.PHASE[3]
	if t < t0 - 1.0:
		return
	var every: float = VolcanData.RAIN[0]
	var k := int((t + 1.0 - t0) / every)
	_next = maxi(_next, k - 1)             # instant choisi par un essai : les deux dernières éruptions suffisent
	while _next <= k:
		_shoot(_next)
		_next += 1
	_launch(t + 0.1)
	var live := t - was < 1.0 and t > was      # ni bruit ni dégâts à un instant figé
	if live and t >= t0 and floori((t - t0) / every) != floori((was - t0) / every):
		Sound.play_flat("thunder", 1.0)
		Sound.play_flat("boom", 0.5)
		if was < t0:
			message.emit("Le volcan se réveille !")
	var warn: float = VolcanData.RAIN[3]
	for i in range(list.size() - 1, -1, -1):
		var b := list[i]
		var a: float = t - float(b["t"])
		if a > COOL:
			list.remove_at(i)
			continue
		if int(b["k"]) == 0 and a >= -warn:
			b["k"] = 1
			_mark(b)
			if live and _n <= int(VolcanData.RAIN[5]) and b == list[0]:
				message.emit("Bombes de lave : fuis les lueurs au sol !")
		if int(b["k"]) == 1 and a >= 0.0:
			b["k"] = 2
			if live:
				_impact(b)


## Zones annoncées qu'un pilote d'IA a eu le temps de voir : x, z, rayon à éviter, secondes avant l'impact.
## react : retard du pilote devant une fissure ; une lueur se voit deux fois et demie plus vite.
func seen(react: float) -> Array[Vector4]:
	var o: Array[Vector4] = []
	for b in list:
		if int(b["k"]) == 1:
			var left: float = float(b["t"]) - _last
			if left < float(VolcanData.RAIN[3]) - react * 0.4:
				var p: Vector3 = b["p"]
				o.append(Vector4(p.x, p.z, float(b["r"]) + 1.0, left))
	return o


## Lueur posée sur le sol autour du point d'impact : disque de 3 anneaux qui suit le relief.
func _mark(b: Dictionary) -> void:
	var m := _marks[_mark_i]
	_mark_i = (_mark_i + 1) % MARKS
	var p: Vector3 = b["p"]
	var r: float = float(b["r"]) * 1.06
	var v := PackedVector3Array([Vector3(0.0, 0.06, 0.0)])
	var uv := PackedVector2Array([Vector2.ZERO])
	var idx := PackedInt32Array()
	for q in 4:
		for i in 24:
			var a := i * TAU / 24.0
			var c := Vector2(cos(a), sin(a)) * (q + 1) / 4.0
			v.append(Vector3(c.x * r, arena.height_at(p.x + c.x * r, p.z + c.y * r) - p.y + 0.06, c.y * r))
			uv.append(c)
			var i1 := (i + 1) % 24
			if q == 0:
				idx.append_array([0, 1 + i, 1 + i1])
			else:
				var o := 1 + (q - 1) * 24
				idx.append_array([o + i, o + 24 + i, o + 24 + i1, o + i, o + 24 + i1, o + i1])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	m.mesh = mesh
	m.position = p
	m.set_meta("t", b["t"])
	m.visible = true


## La bombe éclate au sol : dégâts autour d'elle, objets soufflés, gerbe, éclats, brûlure.
func _impact(b: Dictionary) -> void:
	var p: Vector3 = b["p"]
	var r: float = b["r"]
	var s: float = b["s"]
	if _main == null:
		_main = arena.get_parent() as Main
	if _main:
		for c in _main.cars:
			hit(c, p, r)
	if arena.props:
		for q in arena.props.get_children():
			var rb := q as RigidBody3D
			if rb == null:
				continue
			var d := rb.global_position - p
			d.y = 0.0
			var f := 1.0 - d.length() / r
			if f > 0.0:
				rb.apply_central_impulse((d.normalized() * 7.0 + Vector3.UP * 4.0) * f * rb.mass)
	Sound.play_at("boom", p, 1.8, randf_range(0.72, 0.95))
	Sound.play_at("crash_heavy_%d" % randi_range(1, 3), p, 0.9, 0.55)
	arena.scorch(p, r * 0.5)
	var fx := Fx.inst
	if fx == null:
		return
	var low := 0.5 if Quality.level() == 0 else 1.0
	for i in int(40 * (0.5 + 0.5 * low)):
		var a := randf() * TAU
		var v := randf_range(2.0, 8.0)
		fx.fire.emit(p + Vector3.UP * 0.3, Vector3(cos(a) * v, randf_range(2.0, 8.0), sin(a) * v), randf_range(0.4, 0.95), randf_range(0.7, 1.5) * (0.7 + s * 0.6), 1.4, Color(1.0, randf_range(0.42, 0.7), 0.12, 1.0), -0.5)
	for i in 24:
		var a := randf() * TAU
		var v := randf_range(1.5, 6.0)
		fx.smoke.emit(p + Vector3.UP * 0.4, Vector3(cos(a) * v, randf_range(0.8, 4.0), sin(a) * v), randf_range(1.6, 3.0), randf_range(1.0, 1.8), 3.4, Color(0.27, 0.22, 0.23, 0.6), -0.25)
	for i in int(46 * low):
		var a := randf() * TAU
		var v := randf_range(2.0, 9.0)
		fx.spark.emit(p + Vector3.UP * 0.3, Vector3(cos(a) * v, randf_range(3.0, 10.0), sin(a) * v), randf_range(0.6, 1.3), randf_range(0.10, 0.22), 0.0, Color(1.0, randf_range(0.4, 0.7), 0.12, 1.0), 9.8)
	fx.fw.emit(p + Vector3.UP * 0.7, Vector3.ZERO, 0.26, r * 0.9, 1.8, Color(1.0, 0.62, 0.28, 0.9), 0.0, true)      # boule de lumière
	fx.flash_light(p + Vector3.UP * 1.6, 7.0, 0.5)
	for i in 3 if low < 1.0 else 6:
		var mi := MeshInstance3D.new()
		mi.mesh = _chunk
		mi.material_override = _chunk_mat
		fx.add_child(mi)
		var q := s * randf_range(0.16, 0.42)
		mi.global_position = p + Vector3(randf_range(-0.5, 0.5), 0.6, randf_range(-0.5, 0.5))
		mi.scale = Vector3(q, q * randf_range(0.6, 1.0), q)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var a := randf() * TAU
		var v := randf_range(2.0, 7.0)
		fx.throw(mi, q * 0.6, Vector3(cos(a) * v, randf_range(3.0, 7.0), sin(a) * v))


## Dégâts d'un impact en p (souffle de rayon r) sur la voiture c, selon la distance à sa carrosserie. Rend la part reçue, 0 à 1.
func hit(c: Car, p: Vector3, r: float) -> float:
	if c.sunk >= 0 or c.remote:
		return 0.0
	var ty: Dictionary = VehicleTypes.TYPES[c.type_id]
	var lp := c.to_new(p)
	var hw := float(ty["W"]) * 0.5
	var hl := float(ty["L"]) * 0.5
	var d := Vector2(maxf(absf(lp.x) - hw, 0.0), maxf(absf(lp.z) - hl, 0.0)).length()
	if d >= r or absf(c.global_position.y - p.y) > 4.0:
		return 0.0
	var f := pow(1.0 - d / r, 1.3)
	var cp := c.global_position
	var n := Vector3(cp.x - p.x, 0.0, cp.z - p.z)
	n = n.normalized() if n.length() > 0.2 else c.global_basis.z
	c.linear_velocity += n * float(VolcanData.BLAST[3]) * f
	# Le vainqueur déjà désigné ne risque plus rien.
	if _main == null or (_main.state != Main.State.END and _main.state != Main.State.OVER):
		c.hurt(cp - n * hw + Vector3.UP * 0.6, float(VolcanData.BLAST[2]) * f, null, false, c.mass_kg * 2.5 * f, n)
	return f


# ---------------------------------------------------------------- image

func _process(_dt: float) -> void:
	if _last < VolcanData.PHASE[3] - 1.0 or _last > 1e8:
		_rocks.visible_instance_count = 0
		return
	var fixed: bool = arena.decor.volcan.force >= 0.0
	var t := _last if fixed else _last + Engine.get_physics_interpolation_fraction() / Engine.physics_ticks_per_second
	_streak.set_shader_parameter("now", t)
	var post := 1.0 if get_viewport().scaling_3d_scale < 0.999 else 0.0
	_streak.set_shader_parameter("post", post)
	for m in _marks:
		if not m.visible:
			continue
		var a: float = t - float(m.get_meta("t"))
		if a > COOL:
			m.visible = false
			continue
		var sm := m.material_override as ShaderMaterial
		sm.set_shader_parameter("a", a)
		sm.set_shader_parameter("post", post)
	# Blocs : seulement quand ils arrivent sur l'arène, assez près pour qu'on en voie la forme.
	var n := 0
	var d: float = VolcanData.RAIN[1]
	for b in list:
		var a: float = t - float(b["t"])
		if a >= 0.0 or a < -1.6 or n >= REAL:
			continue
		var s: float = b["s"]
		var bs := Basis(Vector3(0.6, 0.48, 0.64), t * 9.0 + s * 50.0).scaled(Vector3.ONE * s)
		_rocks.set_instance_transform(n, Transform3D(bs, VolcanData.bomb_at(b["p"], d, d + a)))
		n += 1
		if Fx.inst and not fixed and randf() < 0.6:
			var q := VolcanData.bomb_at(b["p"], d, d + a - 0.05)
			Fx.inst.smoke.emit(q, Vector3(randf_range(-1.0, 1.0), 0.5, randf_range(-1.0, 1.0)), randf_range(0.8, 1.5), s * 1.6, 2.4, Color(0.24, 0.19, 0.20, 0.42), -0.1)
	_rocks.visible_instance_count = n
