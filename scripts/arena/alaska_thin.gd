class_name AlaskaThin
extends Node3D
## Alaska : la limite de la glace sûre et ce qui se passe derrière (tracé : AlaskaData.TAPE_Z, tools/alaska_plan.py).
##  - rubalise rouge et blanche « Attention glace fragile » sur piquets, quatre panneaux : elle n'arrête personne ; un
##    brin traversé se rompt, un piquet ou un panneau heurté se couche ;
##  - glace fragile (dessinée par le lointain, matière 7) : des fissures s'ouvrent sous la voiture à mesure que son
##    compte à rebours avance (Car.thin, main.gd _rules) et restent sur la glace ;
##  - rupture : trous le long de l'erre, plaques qui basculent et flottent, gerbe d'eau, bulles ; la voiture coule
##    (Car.drown).
## Mêmes éléments et mêmes formules que AKT dans docs/index.html. Identique à tous les niveaux de qualité.

const TEX := "res://assets/arenas/alaska_rubalise.webp"
const H := [0.60, 1.0]            # hauteur des deux bandes
const W := 0.15                   # largeur de la bande
const POST_H := 1.15
const COLS := 6                   # colonnes par morceau de brin (deux morceaux par brin, un accroché à chaque piquet)
const MARKS := 72                 # fissures et trous gardés (les plus vieux laissent leur place)
const SLABS := 96                 # plaques flottantes gardées
const STAMP := 2.6                # une nouvelle fissure tous les STAMP mètres

var decor: AlaskaDecor
var arena: Arena
var _p: PackedVector3Array = []   # pied des piquets
var _fall: Array[float] = []      # date de la chute, -1 debout
var _fdir: PackedVector3Array = []
var _cut: Array[float] = []       # par intervalle : place de la rupture (0 à 1), -1 intact
var _ct: Array[float] = []        # date de la rupture
var _cdir: PackedVector3Array = []
var _now := 0.0
var _anim := 0.0                  # tant que now < _anim, piquets et bandes bougent
var _posts: MultiMesh
var _signs: MultiMesh
var _tape := ArrayMesh.new()
var _tape_mi: MeshInstance3D
var _tape_mat: ShaderMaterial
var _tape_idx := PackedInt32Array()
var _marks: MultiMesh
var _mark_n := 0
var _mark_i := 0
var _thin_mat: ShaderMaterial
var _slabs: MultiMesh
var _slab_i := 0
var _sl: Array[Dictionary] = []   # plaques en mouvement
var _st := {}                     # par voiture : marque en cours, dernier craquement, dernier trou


func _init(p_decor: AlaskaDecor) -> void:
	decor = p_decor
	arena = p_decor.decor.arena
	name = "GlaceFragile"


func _ready() -> void:
	for i in AlaskaData.TAPE_Z.size():
		var x: float = AlaskaData.TAPE_X + AlaskaData.TAPE_D * i
		var z: float = AlaskaData.TAPE_Z[i]
		_p.append(Vector3(x, arena.height_at(x, z), z))
	_build_posts()
	_build_tape()
	_build_marks()
	reset()


# ---------------------------------------------------------------- construction

func _build_posts() -> void:
	# Un piquet de bois à tête rouge, planté dans un petit tas de neige.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_tube(st, 0.0, POST_H - 0.16, 0.05, 0.045, Color8(120, 88, 62), Color8(120, 88, 62), 6)
	_tube(st, POST_H - 0.16, POST_H, 0.046, 0.046, Color8(196, 40, 32), Color8(196, 40, 32), 6)
	_tube(st, POST_H, POST_H + 0.02, 0.046, 0.0, Color8(196, 40, 32), Color8(196, 40, 32), 6)
	var post := st.commit()
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_tube(st, -0.03, 0.17, 0.46, 0.08, Color8(128, 139, 162), Color8(138, 149, 170), 8)
	var mat := ArenaDecor.std()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.9
	mat.metallic_specular = 0.3
	_posts = _multi(post, mat, _p.size(), true)
	var mounds := _multi(st.commit(), mat, _p.size(), false)
	for i in _p.size():
		mounds.set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 1.7).scaled(Vector3(1.0, 0.8 + 0.3 * sin(i * 2.3), 1.0)), _p[i]))
	# Panneaux : face lisible depuis l'arène, dos en planches, deux montants.
	_tape_mat = ShaderMaterial.new()
	_tape_mat.shader = preload("res://shaders/alaska_tape.gdshader")
	_tape_mat.set_shader_parameter("tape_tex", load(TEX))
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hw := 0.75
	var y0 := 1.2
	var y1 := 2.1
	_face(st, [Vector3(hw, y0, -0.06), Vector3(-hw, y0, -0.06), Vector3(-hw, y1, -0.06), Vector3(hw, y1, -0.06)], Rect2(0.0, 66.0 / 256.0, 319.0 / 512.0, 189.0 / 256.0), Vector3.FORWARD)
	_face(st, [Vector3(-hw, y0, -0.02), Vector3(hw, y0, -0.02), Vector3(hw, y1, -0.02), Vector3(-hw, y1, -0.02)], Rect2(340.0 / 512.0, 70.0 / 256.0, 168.0 / 512.0, 180.0 / 256.0), Vector3.BACK)
	var wood := Rect2(340.0 / 512.0, 74.0 / 256.0, 20.0 / 512.0, 30.0 / 256.0)
	for sx: float in [-0.52, 0.52]:
		for q: Array in [[Vector3(sx + 0.05, 0.0, -0.04), Vector3(sx - 0.05, 0.0, -0.04), Vector3.FORWARD], [Vector3(sx - 0.05, 0.0, 0.05), Vector3(sx + 0.05, 0.0, 0.05), Vector3.BACK],
				[Vector3(sx - 0.05, 0.0, -0.04), Vector3(sx - 0.05, 0.0, 0.05), Vector3.LEFT], [Vector3(sx + 0.05, 0.0, 0.05), Vector3(sx + 0.05, 0.0, -0.04), Vector3.RIGHT]]:
			var up := Vector3(0.0, y1 - 0.1, 0.0)
			_face(st, [q[0], q[1], q[1] + up, q[0] + up], wood, q[2])
	_signs = _multi(st.commit(), _tape_mat, AlaskaData.SIGNS.size(), true)


## Tronc de cône vertical, facettes lissées.
func _tube(st: SurfaceTool, y0: float, y1: float, r0: float, r1: float, c0: Color, c1: Color, n: int) -> void:
	for i in n:
		var a := TAU * i / n
		var b := TAU * (i + 1) / n
		var da := Vector3(cos(a), 0.0, sin(a))
		var db := Vector3(cos(b), 0.0, sin(b))
		var sl := Vector3(0.0, (r0 - r1) / maxf(y1 - y0, 0.001), 0.0)
		for q: Array in [[da * r0 + Vector3(0, y0, 0), da, c0], [db * r1 + Vector3(0, y1, 0), db, c1], [da * r1 + Vector3(0, y1, 0), da, c1],
				[da * r0 + Vector3(0, y0, 0), da, c0], [db * r0 + Vector3(0, y0, 0), db, c0], [db * r1 + Vector3(0, y1, 0), db, c1]]:
			st.set_color((q[2] as Color).srgb_to_linear())
			st.set_normal(((q[1] as Vector3) + sl).normalized())
			st.add_vertex(q[0])


## Rectangle texturé (a, b, c, d dans le sens de lecture, en bas à gauche d'abord) : région r de la texture.
func _face(st: SurfaceTool, p: Array, r: Rect2, n: Vector3) -> void:
	var uv := [Vector2(r.position.x, r.end.y), Vector2(r.end.x, r.end.y), Vector2(r.end.x, r.position.y), Vector2(r.position.x, r.position.y)]
	for k: int in [0, 2, 1, 0, 3, 2]:
		st.set_uv(uv[k])
		st.set_uv2(Vector2.ZERO)
		st.set_normal(n)
		st.add_vertex(p[k])


func _multi(mesh: Mesh, mat: Material, n: int, shadow: bool, custom := false) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = custom
	mm.mesh = mesh
	mm.instance_count = n
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.custom_aabb = AABB(Vector3(-100.0, -4.0, 50.0), Vector3(200.0, 12.0, 80.0))
	add_child(mi)
	return mm


func _build_tape() -> void:
	var v := 0
	for i in (_p.size() - 1) * H.size() * 2:
		for j in COLS - 1:
			# Les deux morceaux d'un brin partent de piquets opposés : même face vers l'arène.
			_tape_idx.append_array(PackedInt32Array([v, v + 2, v + 1, v + 1, v + 2, v + 3]) if i % 2 == 0 else PackedInt32Array([v, v + 1, v + 2, v + 1, v + 3, v + 2]))
			v += 2
		v += 2
	_tape_mi = MeshInstance3D.new()
	_tape_mi.mesh = _tape
	_tape_mi.material_override = _tape_mat
	_tape_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_tape_mi.custom_aabb = AABB(Vector3(-100.0, -4.0, 50.0), Vector3(200.0, 12.0, 40.0))
	add_child(_tape_mi)


func _build_marks() -> void:
	var pm := PlaneMesh.new()
	pm.size = Vector2.ONE
	_thin_mat = ShaderMaterial.new()
	_thin_mat.shader = preload("res://shaders/alaska_thin.gdshader")
	decor.add_far_mat(_thin_mat)
	_marks = _multi(pm, _thin_mat, MARKS, false, true)
	_marks.visible_instance_count = 0
	# Plaque de glace : hexagone irrégulier de 12 cm d'épaisseur, neige dessus, tranche bleutée.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var q := [Vector2(0.95, 0.1), Vector2(0.35, 0.8), Vector2(-0.6, 0.75), Vector2(-1.0, -0.2), Vector2(-0.1, -0.85), Vector2(0.7, -0.6)]
	st.set_uv(Vector2(0.0, 5.0))                 # matière 5 du lointain
	for i in q.size():
		var a: Vector2 = q[i]
		var b: Vector2 = q[(i + 1) % q.size()]
		st.set_normal(Vector3.UP)
		for t: Vector3 in [Vector3(0, 0.05, 0), Vector3(a.x, 0.05, a.y), Vector3(b.x, 0.05, b.y)]:
			# Le cœur de la tranche laisse voir le bleu de l'eau, les bords sont givrés.
			st.set_color(Color(0.39, 0.68, 0.8) if t.x == 0.0 and t.z == 0.0 else Color(0.89, 0.96, 1.0))
			st.add_vertex(t)
		var m := (a + b).normalized()
		st.set_normal(Vector3(m.x, 0.0, m.y))
		for t: Vector3 in [Vector3(a.x, 0.05, a.y), Vector3(a.x, -0.07, a.y), Vector3(b.x, -0.07, b.y), Vector3(a.x, 0.05, a.y), Vector3(b.x, -0.07, b.y), Vector3(b.x, 0.05, b.y)]:
			st.set_color(Color(0.59, 0.81, 0.91) if t.y > 0 else Color(0.1, 0.32, 0.46))
			st.add_vertex(t)
	var fm := ShaderMaterial.new()
	fm.shader = preload("res://shaders/alaska_far.gdshader")
	fm.set_shader_parameter("sway", 0.0)
	decor.add_far_mat(fm)
	_slabs = _multi(st.commit(), fm, SLABS, false)


# ---------------------------------------------------------------- état

## Tout est remis en place : début de match.
func reset() -> void:
	var n := _p.size()
	_fall.resize(n)
	_fall.fill(-1.0)
	_fdir.resize(n)
	_cut.resize(n - 1)
	_cut.fill(-1.0)
	_ct.resize(n - 1)
	_cdir.resize(n - 1)
	_mark_n = 0
	_mark_i = 0
	_marks.visible_instance_count = 0
	_sl.clear()
	_slab_i = 0
	_st.clear()
	for i in SLABS:
		_slabs.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * 0.001), Vector3(0.0, -30.0, 90.0)))
	_place()


static func _ease(t: float) -> float:
	t = clampf(t, 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


## Repère d'un piquet : debout, ou couché dans la direction du choc.
func _post_xf(i: int) -> Transform3D:
	if _fall[i] < 0.0:
		return Transform3D(Basis(), _p[i])
	var ax := Vector3.UP.cross(_fdir[i]).normalized()
	return Transform3D(Basis(ax, 1.46 * _ease((_now - _fall[i]) / 0.35)), _p[i] + Vector3(0.0, 0.04, 0.0))


func _place() -> void:
	for i in _p.size():
		_posts.set_instance_transform(i, _post_xf(i))
	for k in AlaskaData.SIGNS.size():
		_signs.set_instance_transform(k, _post_xf(AlaskaData.SIGNS[k]))
	var vs := PackedVector3Array()
	var ns := PackedVector3Array()
	var uv := PackedVector2Array()
	var u2 := PackedVector2Array()
	for i in _cut.size():
		var xa := _post_xf(i)
		var xb := _post_xf(i + 1)
		for h: float in H:
			var a := xa * Vector3(0.0, h, 0.0)
			var b := xb * Vector3(0.0, h, 0.0)
			var ln := a.distance_to(b)
			var cut := _cut[i]
			var c := cut if cut >= 0.0 else 0.5
			var k := _ease((_now - _ct[i]) / 0.55) if cut >= 0.0 else 0.0
			for side in 2:
				var o := a if side == 0 else b
				var e := b if side == 0 else a
				var lp := ln * (c if side == 0 else 1.0 - c)
				# Morceau rompu : il pend du piquet, puis traîne sur la glace du côté où la voiture est partie.
				var dir := ((e - o).normalized() * 0.5 + _cdir[i] * 0.9)
				dir.y = 0.0
				dir = dir.normalized()
				var gy := _p[i].y + 0.03
				var hang := maxf(o.y - gy, 0.02)
				for j in COLS:
					var s := lp * j / (COLS - 1)
					var t := s / ln
					var p0 := o.lerp(e, t)
					var sag := 4.0 * t * (1.0 - t)
					p0.y -= 0.07 * sag
					var up0 := Vector3.UP
					var p := p0
					var up := up0
					if k > 0.0:
						var p1 := o + dir * (s * 0.30 if s < hang else hang * 0.30 + (s - hang))
						p1.y = maxf(o.y - s * 0.95, gy) + 0.02 * sin(s * 9.0 + i)
						p1 += dir.cross(Vector3.UP) * 0.16 * sin(s * 2.6 + i * 1.3 + side)
						p = p0.lerp(p1, k)
						var lie := _ease((s - hang * 0.6) / 0.5)
						up = up0.lerp(dir.cross(Vector3.UP), lie * k).normalized()
					var u := (o.x if side == 0 else o.x) + (e.x - o.x) * t
					for w: float in [-0.5, 0.5]:
						vs.append(p + up * W * w)
						ns.append(Vector3(0.0, 0.0, -1.0))
						uv.append(Vector2(-u + h * 1.7, 0.246 * (0.5 - w)))
						u2.append(Vector2(sag * (1.0 - k), 1.0))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = vs
	arr[Mesh.ARRAY_NORMAL] = ns
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = u2
	arr[Mesh.ARRAY_INDEX] = _tape_idx
	_tape.clear_surfaces()
	_tape.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)


# ---------------------------------------------------------------- vie

func _cars() -> Array:
	var m := arena.get_parent()
	var cs: Variant = m.get("cars") if m else null
	return cs if cs is Array else []


func _process(dt: float) -> void:
	_now += dt
	if _now < _anim:
		_place()
	if _mark_n > 0:
		_thin_mat.set_shader_parameter("now", _now)
	var k := 0
	while k < _sl.size():
		var s := _sl[k]
		var t: float = _now - float(s["t"])
		var e := exp(-t * 0.5)
		# Projetée, elle retombe, bascule et flotte de moins en moins fort.
		var fly := maxf(0.0, 1.0 - t / 0.55)
		var p: Vector3 = s["p"] + (s["v"] as Vector3) * (1.0 - exp(-t * 2.2))
		p.y = -0.5 + float(s["h"]) * 4.0 * fly * (1.0 - fly) + 0.05 * sin(t * 3.1 + float(s["a"])) * e
		var tilt := (float(s["r"]) * fly + 0.32 * sin(t * 2.3 + float(s["a"]) * 2.0) * e + 0.03)
		var size := float(s["z"])
		var shape := Vector3(size, size, size * (0.75 + 0.32 * sin(float(s["a"]))))
		var rot := Basis(s["x"], tilt) * Basis(Vector3.UP, float(s["a"]))
		_slabs.set_instance_transform(int(s["i"]), Transform3D(rot.scaled_local(shape), p))
		if t > 8.0:
			_sl.remove_at(k)
		else:
			k += 1


func _physics_process(dt: float) -> void:
	for o in _cars():
		var c := o as Car
		if not is_instance_valid(c):
			continue
		var p := c.global_position
		if p.z < 50.0:
			continue
		var d := AlaskaData.thin_d(p.x, p.z)
		if absf(d) < 4.5 and not c.drowned:
			_touch(c, p)
		if d > 0.0 or c.thin > 0.0:
			_ice(c, p, d, dt)


## Rubalise : la voiture rompt les brins qu'elle traverse et couche les piquets qu'elle heurte.
func _touch(c: Car, p: Vector3) -> void:
	var inv := c.global_transform.affine_inverse()
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var hw := float(t["W"]) * 0.5 + 0.05
	var hl := float(t["L"]) * 0.5 + 0.05
	var dir := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
	dir = dir.normalized() if dir.length() > 0.3 else Vector3(0.0, 0.0, 1.0)
	var i0 := int((p.x - AlaskaData.TAPE_X) / AlaskaData.TAPE_D)
	for i in range(maxi(i0 - 1, 0), mini(i0 + 3, _p.size())):
		var a := inv * (_p[i] + Vector3(0.0, 0.5, 0.0))
		if absf(a.y - 0.5) > 1.1:      # la voiture passe au-dessus
			continue
		if _fall[i] < 0.0 and absf(a.x) < hw and absf(a.z) < hl:
			_fall[i] = _now
			_fdir[i] = dir
			_anim = _now + 0.7
			Sound.play_at("toss", _p[i], 0.9, 0.7)
		if i < _cut.size() and _cut[i] < 0.0:
			var b := inv * (_p[i + 1] + Vector3(0.0, 0.5, 0.0))
			# Partie du brin prise dans l'emprise de la voiture (découpe du segment par le rectangle).
			var t0 := 0.0
			var t1 := 1.0
			for q: Vector3 in [Vector3(a.x, b.x - a.x, hw), Vector3(a.z, b.z - a.z, hl)]:
				if absf(q.y) < 1e-5:
					if absf(q.x) > q.z:
						t1 = -1.0
					continue
				var u0 := (-q.z - q.x) / q.y
				var u1 := (q.z - q.x) / q.y
				t0 = maxf(t0, minf(u0, u1))
				t1 = minf(t1, maxf(u0, u1))
			if t1 - t0 > 0.08:
				_cut[i] = clampf((t0 + t1) * 0.5, 0.12, 0.88)
				_ct[i] = _now
				_cdir[i] = dir
				_anim = _now + 0.7
				Sound.play_at("toss", p, 1.0, 1.5)


## Fissures sous la voiture, puis trous, plaques, eau et bulles.
func _ice(c: Car, p: Vector3, d: float, dt: float) -> void:
	var id := c.get_instance_id()
	if not _st.has(id):
		_st[id] = {"i": -1, "p": Vector3.INF, "k": 0.0, "s": 0.0, "h": Vector3.INF, "b": 0.0, "z": 0.0}
	var s: Dictionary = _st[id]
	var g := Vector3(p.x, -0.5, p.z)
	if not c.drowned:
		if c.thin < 0.03:
			s["i"] = -1
			s["s"] = 0.0
			return
		if d < 0.6:
			return
		var far := (s["p"] as Vector3).distance_to(g) > STAMP
		if int(s["i"]) < 0 or far:
			s["i"] = _mark(g, 0.0, c.thin)
			s["p"] = g
			s["z"] = randf()
			s["k"] = 0.0
		if c.thin > float(s["k"]):
			s["k"] = c.thin
			var i: int = s["i"]
			var sz := 2.0 * (1.6 + 3.2 * c.thin)
			_marks.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(sz, 1.0, sz)), Vector3((s["p"] as Vector3).x, -0.488 + i * 0.0001, (s["p"] as Vector3).z)))
			_marks.set_instance_custom_data(i, Color(0.0, c.thin, s["z"], _now))
		# Un craquement par cinquième du compte à rebours, plus grave et plus fort à la fin.
		if c.thin > float(s["s"]) + 0.2 or (float(s["s"]) == 0.0 and c.thin > 0.03):
			s["s"] = maxf(c.thin, 0.04)
			Sound.play_at("ice_crack", g, 0.7 + 0.9 * c.thin, randf_range(1.05, 1.25) - 0.35 * c.thin)
		elif c.thin < float(s["s"]) - 0.25:
			s["s"] = c.thin
		return
	# La glace a cédé : un trou à chaque pas de l'erre tant que la voiture dépasse de l'eau.
	var t := c.drown_time()
	g += Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * 0.12      # le trou s'ouvre devant elle
	if t < 1.5 and (s["h"] as Vector3).distance_to(g) > 2.0:
		var first: bool = s["h"] == Vector3.INF
		s["h"] = g
		var r := 4.6 if first else 3.8
		var i := _mark(g, 1.0, 1.0)
		_marks.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(r * 2.0, 1.0, r * 2.0)), Vector3(g.x, -0.482 + i * 0.0001, g.z)))
		_slabs_at(g, r, c.linear_velocity, 15 if first else 7)
		_splash(g, c.linear_velocity, 34 if first else 14)
		Sound.play_at("ice_break" if first else "splash", g, 2.0 if first else 1.0, randf_range(0.92, 1.08))
	if Fx.inst and t > 0.4 and t < 6.5:
		s["b"] = float(s["b"]) + dt * (16.0 if t < 3.5 else 7.0)
		while float(s["b"]) >= 1.0:
			s["b"] = float(s["b"]) - 1.0
			Fx.inst.smoke.emit(Vector3(p.x, -0.44, p.z) + Vector3(randf_range(-1.1, 1.1), 0.0, randf_range(-1.1, 1.1)), Vector3(0.0, randf_range(0.3, 0.9), 0.0),
				randf_range(0.3, 0.6), randf_range(0.16, 0.34), 0.5, Color(0.80, 0.88, 0.94, 0.45), 0.0)


## Nouvelle marque (0 fissure, 1 trou) : numéro d'instance.
func _mark(g: Vector3, kind: float, k: float) -> int:
	var i := _mark_i
	_mark_i = (_mark_i + 1) % MARKS
	_mark_n = mini(_mark_n + 1, MARKS)
	_marks.visible_instance_count = _mark_n
	for s: Dictionary in _st.values():
		if int(s["i"]) == i:
			s["i"] = -1
	_marks.set_instance_custom_data(i, Color(kind, k, randf(), _now))
	_marks.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(0.01, 1.0, 0.01)), g))
	return i


func _slabs_at(g: Vector3, r: float, v: Vector3, n: int) -> void:
	for k in n:
		var i := _slab_i
		_slab_i = (_slab_i + 1) % SLABS
		for q in range(_sl.size() - 1, -1, -1):
			if int(_sl[q]["i"]) == i:
				_sl.remove_at(q)
		var a := TAU * (k + randf() * 0.7) / n
		var out := Vector3(cos(a), 0.0, sin(a))
		var x := Vector3(-out.z, 0.0, out.x)
		_sl.append({"i": i, "t": _now, "p": g + out * r * randf_range(0.25, 0.55), "v": out * randf_range(0.3, 0.9) + Vector3(v.x, 0.0, v.z).limit_length(4.0) * 0.08,
			"h": randf_range(0.15, 0.6), "r": randf_range(-1.2, 1.2), "a": randf() * TAU, "x": x, "z": randf_range(0.28, 0.8)})


func _splash(g: Vector3, v: Vector3, n: int) -> void:
	if Fx.inst == null:
		return
	for k in n:
		var a := randf() * TAU
		var o := Vector3(cos(a), 0.0, sin(a))
		# Embruns, puis gouttes et éclats de glace qui retombent.
		var q := g + o * randf_range(0.8, 2.2) + Vector3(0.0, 0.1, 0.0)
		Fx.inst.smoke.emit(q, o * randf_range(0.6, 2.4) + Vector3(v.x * 0.3, randf_range(2.6, 6.4), v.z * 0.3),
			randf_range(0.7, 1.25), randf_range(0.3, 0.7), 1.7, Color(0.74, 0.82, 0.92, 0.42), 9.0)
		if k % 2 == 0:
			Fx.inst.mud.emit(q, o * randf_range(1.0, 4.2) + Vector3(v.x * 0.3, randf_range(2.4, 6.0), v.z * 0.3),
				randf_range(1.0, 1.8), randf_range(0.05, 0.16), 0.0, Color(0.66, 0.78, 0.92, 1.0), 9.8)
