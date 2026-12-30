class_name CarWreck
extends Node
## Version d'épave d'une voiture détruite, sur téléphone (Quality.mobile) : TRIS triangles au plus, roues comprises, contre
## 90 000 à 430 000 pour la voiture entière. Pendant de Lot.epv et epVue du jeu web (docs/index.html).
##
## La forme de départ est la version de loin la plus simple de chaque maillage (CarLod), gardée au chargement (prep) pour ne
## rien relire sur la carte graphique en partie. Sur la tôle telle qu'elle est froissée (CarDamage.disp_at), les faces qu'aucun
## des côtés ne montre sont retirées, puis les arêtes les moins utiles sont repliées une à une (lotQem du jeu web) : une bosse
## garde ses points, une tôle restée plane les perd. Les sommets gardés sont ceux d'origine : même matière, même shader, mêmes
## réglages de pièces (CarLot). Seul le dessin change (RenderingServer.instance_set_base) : les nœuds gardent leur maillage,
## que les dégâts et la vue cockpit continuent de lire.
##
## Deux passages, une épave à la fois : peu après l'élimination, puis une fois l'épave éteinte et figée (Car.figee), si elle a
## changé entre-temps. En attendant, la voiture prend sa version de loin. Le calcul se fait par tranches (slice µs par image)
## ou, dans l'application, sur un autre fil dès que les positions sont relevées.

## Triangles d'une épave (EPT du jeu web).
const TRIS := 4500
const WAIT := 2.8          # après l'élimination : pièces nées du choc dans leur lot (CarLot.LATE), vitres éclatées (CarDamage.on_die)
const SMALL := 150         # un maillage plus petit reste tel quel
const CELL := 25.0         # points par mètre où la déformation est calculée (4 cm)
const N := 88              # côté des vues (pixels)
const TOL := 0.03          # recul admis derrière la tôle vue (m)
## Vues : tour de la voiture (deux hauteurs), puis dessus.
const VIEWS: Array[Vector2] = [Vector2(0.0, 0.15), Vector2(0.785, 0.6), Vector2(1.571, 0.15), Vector2(2.356, 0.6), Vector2(3.142, 0.15),
	Vector2(3.927, 0.6), Vector2(4.712, 0.15), Vector2(5.498, 0.6), Vector2(0.4, 1.5)]

## Coupe tout (bancs de comparaison).
static var enabled := true
## Calcul par image (µs) ; les bancs l'allongent pour aller plus vite.
static var slice := 3000
static var fil := true             # bancs : faux, tout par tranches, comme dans le navigateur
static var _job: CarWreck
static var _calc: Calc             # en cours sur un autre fil
static var _task := -1

var car: Car
var done := false          # version de l'épave éteinte en place
var tris := 0              # triangles dessinés, roues comprises
var ms := 0.0              # calcul du dernier passage
var worst := 0.0           # plus longue tranche (ms)
var _run := false
var _wait := WAIT
var _key := []
var _late := 0
var _lim := 0
var _light := {}           # MeshInstance3D → maillage léger
var _on := true


## Écarts de forme admis tour à tour (m) : d'abord partout le plus petit, jusqu'à tenir dans TRIS.
const STEPS: Array[float] = [0.01, 0.02, 0.035, 0.055, 0.08, 0.12, 0.18, 0.27, 0.4]


## Une part de la voiture : un maillage (ou une pièce d'un lot) et de quoi placer ses sommets.
class Part:
	var mi: MeshInstance3D
	var s := 0                         # surface
	var a: Array                       # sommets et indices de départ (prep)
	var p := PackedVector3Array()      # positions sur l'épave
	var i := PackedInt32Array()        # triangles
	# Fusion d'arêtes : points (sommets réunis), triangles en rangs de points, plans de chaque point.
	var x := PackedVector3Array()
	var at: Array[PackedInt32Array] = []
	var t := PackedInt32Array()
	var nrm := PackedVector3Array()
	var dead := PackedByteArray()
	var n := 0                         # triangles restants
	var adj: Array[PackedInt32Array] = []
	var qa: Array[Basis] = []
	var qb := PackedVector3Array()
	var qc := PackedFloat64Array()
	var qw := PackedFloat64Array()
	var lot: CarLot.Lot
	var of: Part                       # le lot dont c'est une pièce
	var glass := false
	var tole := false                  # tôle peinte : on la voit d'abord, ses écarts comptent davantage
	var name := ""                      # celui du nœud, lu sur le fil principal


## Garde avec un maillage sa forme la plus simple : sommets utiles et indices. Au chargement seulement.
static func prep(m: Mesh) -> void:
	if not m is ArrayMesh or m.has_meta("epave"):
		return
	var am := m as ArrayMesh
	var n := 0
	for s in am.get_surface_count():
		if am.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES or am.surface_get_array_index_len(s) == 0:
			return
		n += am.surface_get_array_index_len(s) / 3
	if n < SMALL:
		return
	var o := []
	for s in am.get_surface_count():
		o.append(_far(am, s))
	m.set_meta("epave", o)


static func _far(m: ArrayMesh, s: int) -> Array:
	var a := m.surface_get_arrays(s)
	var ids: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var lods: Array = RenderingServer.mesh_get_surface(m.get_rid(), s).get("lods", [])
	if not lods.is_empty():
		var b: PackedByteArray = lods[-1]["index_data"]
		if m.surface_get_array_len(s) > 65535:
			ids = b.to_int32_array()
		else:
			ids = PackedInt32Array()
			ids.resize(b.size() / 2)
			for i in ids.size():
				ids[i] = b.decode_u16(i * 2)
	elif ids.size() > 3600:
		var u2: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2] if a[Mesh.ARRAY_TEX_UV2] != null else PackedVector2Array()
		var tag := PackedVector2Array()
		tag.resize(u2.size())
		for i in u2.size():
			tag[i] = Vector2(roundf(u2[i].x), 0.0)
		var l := CarLod.levels(a, tag)
		if not l.is_empty():
			ids = l[l.keys().max()]
	return pack(a, ids)


## Les sommets que ces triangles utilisent, et eux seuls.
static func pack(a: Array, ids: PackedInt32Array) -> Array:
	var n := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var to := PackedInt32Array()
	to.resize(n)
	to.fill(-1)
	var from := PackedInt32Array()
	var j := ids.duplicate()
	for i in j.size():
		var k := to[j[i]]
		if k < 0:
			k = from.size()
			to[j[i]] = k
			from.append(j[i])
		j[i] = k
	var o := []
	o.resize(Mesh.ARRAY_MAX)
	for c in Mesh.ARRAY_MAX:
		if a[c] == null or c == Mesh.ARRAY_INDEX or c == Mesh.ARRAY_BONES or c == Mesh.ARRAY_WEIGHTS:
			continue
		var s: Variant = a[c]
		var w: int = s.size() / n
		if w == 0:
			continue
		var d: Variant = s.duplicate()
		d.resize(from.size() * w)
		if w == 1:
			for i in from.size():
				d[i] = s[from[i]]
		else:
			for i in from.size():
				for q in w:
					d[i * w + q] = s[from[i] * w + q]
		o[c] = d
	o[Mesh.ARRAY_INDEX] = j
	return o


## Au chargement d'une voiture montée (CarLot.attach).
static func ready_car(c: Car) -> void:
	for mi: MeshInstance3D in c.model.find_children("*", "MeshInstance3D", true, false):
		if mi.get_parent() is CarLot or c.lot == null or not c.lot.holds(mi):
			prep(mi.mesh)


## Élimination.
static func start(c: Car) -> void:
	if not enabled or not Quality.mobile() or c.model == null or c.wreck != null:
		return
	var w := CarWreck.new()
	w.name = "Epave"
	w.car = c
	c.wreck = w
	c.add_child(w)
	for mi: MeshInstance3D in c.model.find_children("*", "MeshInstance3D", true, false):
		mi.lod_bias = 0.01                 # tout de suite : la version de loin


func _exit_tree() -> void:
	if _job == self:
		_job = null


## Vue cockpit de sa propre épave (on faux) : la voiture entière, puis de nouveau la version légère.
func swap(on: bool) -> void:
	if on == _on:
		return
	_on = on
	for mi: Variant in _light:
		if is_instance_valid(mi):
			_draw(mi, _light[mi] if on else (mi as MeshInstance3D).mesh)
	for mi: MeshInstance3D in car.model.find_children("*", "MeshInstance3D", true, false):
		mi.lod_bias = 0.01 if on else 1.0
	if on and shown() and car.corners:
		car.corners.visible = false


## La version légère est à l'écran.
func shown() -> bool:
	return _on and not _light.is_empty()


func _process(dt: float) -> void:
	if _run:
		return
	_wait -= dt
	if _wait > 0.0:
		return
	_wait = 0.25
	if car.drowned or car.sunk >= 0:
		set_process(false)                 # engloutie : plus rien à dessiner
		return
	if not _on or not car.visible:
		return
	if not _key.is_empty() and not car.asleep:
		return                             # second passage : une fois l'épave au repos pour de bon
	if _key.is_empty() and car.lot and car.lot.restless() and _late < 24:
		_late += 1                         # portière qui bat encore : 6 s au plus
		return
	var k := _state()
	if k == _key:
		done = true
		set_process(false)
		return
	if is_instance_valid(_job) or not _free():
		return
	_job = self
	_run = true
	_key = k
	await _make()
	_run = false
	_job = null


## Ce dont la forme dépend.
func _state() -> Array:
	var d := car.damage
	var k := [d._dc.duplicate(), d._dv.duplicate(), d._crush, d._roof_x, d._bend, d._core_r, d._pnl.duplicate(), d.pn.duplicate()]
	if car.lot:
		for l in car.lot._lots:
			k.append(l.node.mesh)
			k.append(l.q.duplicate())
	return k


func _tick() -> void:
	var t := Time.get_ticks_usec()
	if t > _lim:
		worst = maxf(worst, (t - _lim + slice) / 1000.0)
		ms += (t - _lim + slice) / 1000.0
		await get_tree().process_frame
		_lim = Time.get_ticks_usec() + slice


func _make() -> void:
	ms = 0.0
	worst = 0.0
	_lim = Time.get_ticks_usec() + slice
	var left := TRIS - _wheel_light()
	var ps: Array[Part] = []
	for mi: MeshInstance3D in _drawn():
		var l := _shape(mi.mesh)
		if not l.is_empty():
			for i in l.size():
				var q := Part.new()
				q.mi = mi
				q.s = i
				q.name = mi.name
				q.tole = q.name.begins_with("def__paint") or q.name.begins_with("def__cargo") or q.name.begins_with("lot_peint")
				q.a = l[i]
				ps.append(q)
		else:
			left -= _count(mi.mesh)
	for q in ps:
		await _place(q)
	var c := Calc.new()
	c.all = ps
	c.left = maxi(left, TRIS / 2)          # beaucoup de pièces hors des lots : la voiture ne fond pas pour autant
	if _threads():
		_calc = c
		_task = WorkerThreadPool.add_task(c.reduce)
		while not _free():
			await get_tree().process_frame
		_lim = Time.get_ticks_usec() + slice
	else:
		c.by = self
		await c.reduce()
	tris = TRIS - left + c.out
	var by := {}
	for q in ps:
		await _tick()
		if not is_instance_valid(q.mi) or q.mi.mesh == null or _shape(q.mi.mesh).size() <= q.s:
			continue
		if q.s == 0:
			by[q.mi] = ArrayMesh.new()
		var m: ArrayMesh = by.get(q.mi)
		if m == null:
			continue
		var a := pack(q.a, q.i if not q.i.is_empty() else PackedInt32Array([0, 0, 0]))
		if q.glass:
			# Les trous s'arrêtent à quelques centimètres du cadre, une distance que les triangles du bord ne portent plus.
			var g: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
			for k in g.size():
				g[k].y = maxf(g[k].y, 0.031 if int(g[k].x + 0.5) % 4 == 1 else 0.12)
			a[Mesh.ARRAY_TEX_UV2] = g
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		m.surface_set_material(q.s, q.mi.mesh.surface_get_material(q.s))
	for mi: MeshInstance3D in by:
		(by[mi] as ArrayMesh).custom_aabb = mi.mesh.get_aabb()
		_light[mi] = by[mi]
		if _on:
			_draw(mi, by[mi])
	if car.corners and _on:
		car.corners.visible = false        # trains roulants : cachés par la tôle et les roues (CarCorners.update)
	ms += maxf(0.0, (Time.get_ticks_usec() - _lim + slice) / 1000.0)


## Forme gardée au chargement d'un maillage, une par surface ; pour un phare sorti de son lot, ses sommets (CarLot._arrays).
static func _shape(m: Mesh) -> Array:
	if m.has_meta("epave"):
		return m.get_meta("epave")
	if m.has_meta("lot") and m.get_meta("lot")[Mesh.ARRAY_INDEX] != null:
		return [m.get_meta("lot")]
	return []


## Ce que la voiture dessine : lots, et maillages seuls (les pièces d'un lot n'ont plus de dessin à elles).
func _drawn() -> Array[MeshInstance3D]:
	var hid := {}
	if car.lot:
		for p in car.lot._p:
			if p.masked and is_instance_valid(p.mi):
				hid[p.mi] = true
	var o: Array[MeshInstance3D] = []
	for mi: MeshInstance3D in car.model.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh and mi.mesh.get_surface_count() > 0 and not hid.has(mi) and mi.is_visible_in_tree():
			o.append(mi)
	return o


static func _count(m: Mesh) -> int:
	var n := 0
	for s in m.get_surface_count():
		if m is ArrayMesh:
			var k := (m as ArrayMesh).surface_get_array_index_len(s)
			n += (k if k > 0 else (m as ArrayMesh).surface_get_array_len(s)) / 3
		else:
			n += 12
	return n


## Remplace le seul dessin d'un nœud ; matières posées sur ses surfaces comprises.
func _draw(mi: MeshInstance3D, m: Mesh) -> void:
	var r := mi.get_instance()
	RenderingServer.instance_set_base(r, m.get_rid())
	for i in mi.get_surface_override_material_count():
		if mi.get_surface_override_material(i):
			RenderingServer.instance_set_surface_override_material(r, i, mi.get_surface_override_material(i).get_rid())


## Roues : maillages allégés, partagés par toutes les voitures. Rend leur nombre de triangles.
func _wheel_light() -> int:
	var n := 0
	var seen := {}
	if car.lot:
		for mm in car.lot._wheels:
			mm.multimesh.mesh = WheelMesh.light(mm.multimesh.mesh)
		for k in car.lot._wm.size():
			var c := _count(car.lot._wheels[k].multimesh.mesh)
			for e: Array in car.lot._wm[k]:
				seen[e[1]] = true
				if e.size() > 2 and e[2]:
					n += c
				elif is_instance_valid(e[1]) and (e[1] as MeshInstance3D).is_visible_in_tree():
					n += _wheel(e[1])
	for w: Dictionary in car.wheels:
		for pivot: Node3D in w["nodes"]:
			for mi: MeshInstance3D in pivot.find_children("*", "MeshInstance3D", true, false):
				if not seen.has(mi) and mi.mesh and mi.is_visible_in_tree():
					n += _wheel(mi)
	return n


func _wheel(mi: MeshInstance3D) -> int:
	var m := WheelMesh.light(mi.mesh)
	if m != mi.mesh:
		_light[mi] = m
		if _on:
			_draw(mi, m)
	return _count(m)


## Positions des sommets sur l'épave, comme dans les shaders (car_paint, car_part, car_glass) ; les triangles partis (pièce
## tombée, trou d'un capot, vitre disparue) sont retirés.
func _place(q: Part) -> void:
	var d := car.damage
	var v: PackedVector3Array = q.a[Mesh.ARRAY_VERTEX]
	var n := v.size()
	q.p = v.duplicate()
	var off := PackedByteArray()
	off.resize(n)
	var u2: PackedVector2Array = q.a[Mesh.ARRAY_TEX_UV2] if q.a[Mesh.ARRAY_TEX_UV2] != null else PackedVector2Array()
	var col: PackedColorArray = q.a[Mesh.ARRAY_COLOR] if q.a[Mesh.ARRAY_COLOR] != null else PackedColorArray()
	if car.lot:
		for l in car.lot._lots:
			if l.node == q.mi:
				q.lot = l
	var lot := q.lot
	var mat := q.mi.material_override if q.mi.material_override else q.mi.mesh.surface_get_material(q.s)
	var paint := mat == d.paint
	var glass := q.mi.name.contains("glass") and u2.size() == n
	var o := Vector3.ZERO
	var dk := 0.0
	var pf := Vector4.ZERO
	var rel := car.model.global_transform.affine_inverse() * q.mi.global_transform
	if lot == null:
		o = _uni(q.mi, mat, "lpos_off", Vector3.ZERO)
		dk = float(_uni(q.mi, mat, "dent_k", 1.0)) if mat is ShaderMaterial and d._mats.has(mat) else 0.0
		pf = _uni(q.mi, mat, "pfold", Vector4.ZERO)
	q.glass = glass
	var vue := CarDamage.sees_in(car.type_id)      # sinon la vitre est opaque et porte l'habitacle : brisée, elle reste
	var wr := Vector3.ZERO                 # plis fins de la tôle
	if mat is ShaderMaterial and (mat as ShaderMaterial).get_shader_parameter("dent_wr") is Vector3:
		wr = (mat as ShaderMaterial).get_shader_parameter("dent_wr")
	var memo := {}
	var last := -1
	var ok := true
	var xf := rel
	for i in n:
		if i % 48 == 0:
			await _tick()
		if lot:
			var s := int(u2[i].y - 0.5)
			if s != last:
				last = s
				var b := s * lot.w
				var r0 := lot.q[b]
				var r1 := lot.q[b + 1]
				var r2 := lot.q[b + 2]
				xf = Transform3D(Vector3(r0.x, r1.x, r2.x), Vector3(r0.y, r1.y, r2.y), Vector3(r0.z, r1.z, r2.z), Vector3(r0.w, r1.w, r2.w))
				ok = xf.basis.x != Vector3.ZERO
				if lot.kind != CarLot.SOCKET:
					var l3 := lot.q[b + 3]
					o = Vector3(l3.x, l3.y, l3.z)
					dk = l3.w
					pf = lot.q[b + 4]
			if not ok:
				off[i] = 1
				continue
		var x := v[i]
		if fmod(dk, 2.0) > 0.5:
			var c := Vector3i(((x + o) * CELL).round())
			var g: Variant = memo.get(c)
			if g == null:
				g = d.disp_at(x + o, wr)
				memo[c] = g
			if pf.y != 0.0 or pf.w != 0.0:
				x = _fold(x, pf)
			x += g
		elif pf.y != 0.0 or pf.w != 0.0:
			x = _fold(x, pf)
		if paint and not col.is_empty():
			var pc := (1.0 - col[i].a) * 16.0
			var id := int(pc + 0.5)
			if id > 0 and id <= d._pnl.size():
				var pp := d._pnl[id - 1]
				if pp.w > 1.5:
					off[i] = 1
				elif pp.w > 0.0 and pc - id > -0.12:
					x += Vector3(pp.x, pp.y, pp.z) * pp.w
		elif lot and lot.kind == CarLot.PART and u2[i].x > 0.5 and u2[i].x < 2.5 and (d._crush.x if u2[i].x < 1.5 else d._crush.y) > 0.3:
			off[i] = 1
		elif glass:
			var g := int(u2[i].x + 0.5)
			if g % 4 != 3 and g / 4 < d.pn.size() and d.pn[g / 4].z > (1.5 if g % 4 == 1 or not vue else 0.85):
				off[i] = 1
		q.p[i] = xf * x
	var t: PackedInt32Array = q.a[Mesh.ARRAY_INDEX]
	q.i = PackedInt32Array()
	for k in range(0, t.size(), 3):
		if k % 768 == 0:
			await _tick()
		if off[t[k]] + off[t[k + 1]] + off[t[k + 2]] == 0:
			q.i.append(t[k])
			q.i.append(t[k + 1])
			q.i.append(t[k + 2])


static func _uni(mi: MeshInstance3D, m: Material, k: String, d: Variant) -> Variant:
	var v: Variant = mi.get_instance_shader_parameter(k)
	if v == null and m is ShaderMaterial:
		v = (m as ShaderMaterial).get_shader_parameter(k)
	return d if v == null else v


## fold_vertex (car_fold.gdshaderinc).
static func _fold(v: Vector3, pf: Vector4) -> Vector3:
	var sg := -1.0 if pf.x < 0.0 else 1.0
	var z0 := v.z
	for e: Vector2 in [Vector2(pf.x + sg * pf.z, pf.w), Vector2(pf.x, pf.y)]:
		var an := e.y * smoothstep(-0.05, 0.1, (z0 - e.x) * sg)
		var c := cos(an)
		var s := sin(an)
		var dz := (v.z - e.x) * sg
		v = Vector3(v.x, v.y * c + dz * s, e.x + sg * (dz * c - v.y * s))
	return v


## L'autre fil est libre (une voiture retirée du jeu a pu y laisser son calcul).
static func _free() -> bool:
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task):
			return false
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		_calc = null
	return true


static func _threads() -> bool:
	return fil and OS.has_feature("threads") and not OS.has_feature("web")

## Le calcul lui-même, sans rien lire de la voiture : il peut finir sur un autre fil après qu'elle a disparu.
class Calc:
	var all: Array[Part]
	var left := 0                      # triangles permis
	var out := 0                       # obtenus
	var by: CarWreck                   # qui rend la main entre deux tranches ; null sur un autre fil
	var dep := PackedFloat32Array()

	func tick() -> void:
		if by:
			await by._tick()

	## De la forme froissée aux triangles gardés (Part.i de chaque maillage).
	func reduce() -> void:
		var ps: Array[Part] = []
		for q in all:
			if q.lot == null:
				ps.append(q)
				continue
			# Pièce par pièce : chacune perd son détail avant de disparaître.
			var by_slot := {}
			var u2: PackedVector2Array = q.a[Mesh.ARRAY_TEX_UV2]
			for k in range(0, q.i.size(), 3):
				if k % 768 == 0:
					await tick()
				var s := int(u2[q.i[k]].y)
				var o: Part = by_slot.get(s)
				if o == null:
					o = Part.new()
					o.of = q
					o.name = q.name
					o.tole = q.tole
					o.a = q.a
					o.p = q.p
					by_slot[s] = o
					ps.append(o)
				o.i.append(q.i[k])
				o.i.append(q.i[k + 1])
				o.i.append(q.i[k + 2])
			q.i = PackedInt32Array()
		var sum := 0
		for q in ps:
			await _points(q)
			await _fold_edges(q, STEPS[0] * (0.6 if q.tole else 1.0), 0)
		await _hidden(ps)
		for q in ps:
			sum += q.n
		for h in STEPS:
			for q in ps:
				if sum <= left:
					break
				var n0 := q.n
				await _fold_edges(q, h * (0.6 if q.tole else 1.0), maxi(0, left - sum + n0))
				sum += q.n - n0
		# Rien ne se replie plus : les plus petites pièces s'en vont.
		if sum > left:
			ps.sort_custom(func(a: Part, b: Part) -> bool: return a.n < b.n)
			for q in ps:
				if sum > left and q.n < 60:
					sum -= q.n
					q.dead.fill(1)
					q.n = 0
		for q in ps:
			await _corners(q)
			if q.of:
				q.of.i.append_array(q.i)
		out = sum


	## Points d'une part (sommets d'un même endroit réunis) et plans de leurs triangles, plus un plan debout le long des bords.
	func _points(q: Part) -> void:
		var at := {}
		q.t.resize(q.i.size())
		for i in q.i.size():
			if i % 256 == 0:
				await tick()
			var v := q.i[i]
			var c := Vector3i((q.p[v] * 1000.0).round())
			var k: int = at.get(c, -1)
			if k < 0:
				k = q.x.size()
				at[c] = k
				q.x.append(q.p[v])
				q.at.append(PackedInt32Array([v]))
				q.adj.append(PackedInt32Array())
				q.qa.append(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO))
			elif not q.at[k].has(v):
				q.at[k].append(v)
			q.t[i] = k
		var np := q.x.size()
		q.qb.resize(np)
		q.qc.resize(np)
		q.qw.resize(np)
		q.nrm.resize(q.t.size() / 3)
		q.dead.resize(q.t.size() / 3)
		var ed := {}
		for f in q.nrm.size():
			if f % 64 == 0:
				await tick()
			var a := q.t[f * 3]
			var b := q.t[f * 3 + 1]
			var c := q.t[f * 3 + 2]
			if a == b or b == c or a == c:
				q.dead[f] = 1
				continue
			q.n += 1
			var u := (q.x[b] - q.x[a]).cross(q.x[c] - q.x[a])
			var l := u.length()
			u = u / l if l > 1e-9 else Vector3.ZERO
			q.nrm[f] = u
			for k in 3:
				var i := q.t[f * 3 + k]
				var j := q.t[f * 3 + (k + 1) % 3]
				_plane(q, i, u, -u.dot(q.x[a]), l)
				q.adj[i].append(f)
				var key := mini(i, j) * np + maxi(i, j)
				ed[key] = -1 if ed.has(key) else f
		var n := 0
		for key: int in ed:
			n += 1
			if n % 128 == 0:
				await tick()
			var f: int = ed[key]
			if f < 0:
				continue
			var i := key / np
			var j := key % np
			var e := q.x[j] - q.x[i]
			var u := e.cross(q.nrm[f])
			var l := u.length()
			if l > 1e-9:
				u /= l
				_plane(q, i, u, -u.dot(q.x[i]), 10.0 * l * l)
				_plane(q, j, u, -u.dot(q.x[i]), 10.0 * l * l)


	static func _plane(q: Part, i: int, u: Vector3, d: float, w: float) -> void:
		var m := q.qa[i]
		var v := u * w
		m.x += v * u.x
		m.y += v * u.y
		m.z += v * u.z
		q.qa[i] = m
		q.qb[i] += v * d
		q.qc[i] += w * d * d
		q.qw[i] += w


	## Replie les arêtes dont l'écart reste sous h, les moins coûteuses d'abord, tant qu'il reste plus de keep triangles. L'arête va
	## sur l'un de ses deux bouts ; refusé si un triangle se retourne.
	func _fold_edges(q: Part, h: float, keep: int) -> void:
		var h2 := h * h
		for turn in 12:
			if q.n <= keep:
				return
			var rank: Array[PackedInt32Array] = []
			for k in 16:
				rank.append(PackedInt32Array())
			for f in q.dead.size():
				if q.dead[f]:
					continue
				if f % 48 == 0:
					await tick()
				for k in 3:
					var i := q.t[f * 3 + k]
					var j := q.t[f * 3 + (k + 1) % 3]
					var v := q.x[j]
					var e := absf(v.dot(q.qa[i] * v) + 2.0 * q.qb[i].dot(v) + q.qc[i]) / maxf(q.qw[i], 1e-12)
					if e < h2:
						rank[int(sqrt(e) / h * 16.0)].append(f * 3 + k)
					v = q.x[i]
					e = absf(v.dot(q.qa[j] * v) + 2.0 * q.qb[j].dot(v) + q.qc[j]) / maxf(q.qw[j], 1e-12)
					if e < h2:
						rank[int(sqrt(e) / h * 16.0)].append(-(f * 3 + k) - 1)
			var used := PackedByteArray()
			used.resize(q.x.size())
			var n0 := q.n
			var step := 0
			for l in rank:
				for c in l:
					var inv := c < 0
					if inv:
						c = -c - 1
					var a := q.t[c]
					var b := q.t[c - c % 3 + (c + 1) % 3]
					if inv:
						var z := a
						a = b
						b = z
					if a == b or used[a] or used[b] or q.dead[c / 3]:
						continue
					step += 1
					if step % 24 == 0:
						await tick()
					var ok := true
					var xb := q.x[b]
					for f in q.adj[a]:
						if q.dead[f]:
							continue
						var p0 := q.t[f * 3]
						var p1 := q.t[f * 3 + 1]
						var p2 := q.t[f * 3 + 2]
						if p0 == b or p1 == b or p2 == b:
							continue
						var u := ((xb if p1 == a else q.x[p1]) - (xb if p0 == a else q.x[p0])).cross((xb if p2 == a else q.x[p2]) - (xb if p0 == a else q.x[p0]))
						if u.dot(q.nrm[f]) < 0.2 * u.length() or u.length_squared() < 1e-14:
							ok = false
							break
					if not ok:
						continue
					for f in q.adj[a]:
						if q.dead[f]:
							continue
						for k in 3:
							if q.t[f * 3 + k] == a:
								q.t[f * 3 + k] = b
						if q.t[f * 3] == q.t[f * 3 + 1] or q.t[f * 3 + 1] == q.t[f * 3 + 2] or q.t[f * 3] == q.t[f * 3 + 2]:
							q.dead[f] = 1
							q.n -= 1
						else:
							q.adj[b].append(f)
					var m := q.qa[b]
					var o := q.qa[a]
					q.qa[b] = Basis(m.x + o.x, m.y + o.y, m.z + o.z)
					q.qb[b] += q.qb[a]
					q.qc[b] += q.qc[a]
					q.qw[b] += q.qw[a]
					used[a] = 1
					used[b] = 1
					if q.n <= keep:
						return
			if (n0 - q.n) * 40 < n0:
				return


	## Triangles gardés, en rangs de sommets d'origine : de tous ceux d'un point, celui dont la normale convient le mieux, sur la
	## tôle neuve (le shader la froisse ensuite).
	func _corners(q: Part) -> void:
		var v: PackedVector3Array = q.a[Mesh.ARRAY_VERTEX]
		var nr: PackedVector3Array = q.a[Mesh.ARRAY_NORMAL]
		q.i = PackedInt32Array()
		for f in q.dead.size():
			if q.dead[f]:
				continue
			if f % 48 == 0:
				await tick()
			var a := v[q.at[q.t[f * 3]][0]]
			var u := (v[q.at[q.t[f * 3 + 2]][0]] - a).cross(v[q.at[q.t[f * 3 + 1]][0]] - a)
			for e in 3:
				var best := -1
				var bd := -INF
				for k in q.at[q.t[f * 3 + e]]:
					var d := nr[k].dot(u)
					if d > bd:
						bd = d
						best = k
				q.i.append(best)


	## Retire les triangles qu'aucune vue ne montre : tout est dessiné de chaque côté dans une petite image de profondeurs, puis
	## chaque point y est comparé (un point visible suffit à garder ses triangles).
	func _hidden(ps: Array[Part]) -> void:
		var lo := Vector3.INF
		var hi := -Vector3.INF
		var see: Array[PackedByteArray] = []
		for q in ps:
			var s := PackedByteArray()
			s.resize(q.x.size())
			s.fill(2)                          # 2 : inutilisé, 0 : pas encore vu, 1 : vu
			for f in q.dead.size():
				if q.dead[f]:
					continue
				for k in 3:
					var i := q.t[f * 3 + k]
					s[i] = 0
					lo = lo.min(q.x[i])
					hi = hi.max(q.x[i])
			see.append(s)
			await tick()
		var mid := (lo + hi) * 0.5
		var h := (hi - lo) * 0.5 + Vector3.ONE * 0.02
		for vw in VIEWS:
			var w := Vector3(sin(vw.x) * cos(vw.y), sin(vw.y), cos(vw.x) * cos(vw.y))
			var u := Vector3.UP.cross(w).normalized()
			var t := w.cross(u)
			u *= (N - 4) * 0.5 / (absf(u.x) * h.x + absf(u.y) * h.y + absf(u.z) * h.z)
			t *= (N - 4) * 0.5 / (absf(t.x) * h.x + absf(t.y) * h.y + absf(t.z) * h.z)
			var o := Vector3(N * 0.5 - mid.dot(u), N * 0.5 - mid.dot(t), 0.0)
			var m := Transform3D(Basis(Vector3(u.x, t.x, w.x), Vector3(u.y, t.y, w.y), Vector3(u.z, t.z, w.z)), o)
			dep.resize(N * N)
			dep.fill(-1e9)
			var pr: Array[PackedVector3Array] = []
			for q in ps:
				await tick()
				pr.append(m * q.x)
				if not q.name.contains("glass"):
					await _raster(q, pr[-1])
			for r in ps.size():
				var s := see[r]
				var v := pr[r]
				for i in s.size():
					if s[i] != 0:
						continue
					if i % 96 == 0:
						await tick()
					var p := v[i]
					var e := int(p.y) * N + int(p.x)
					if p.z + TOL > minf(minf(dep[e], dep[e + 1]), minf(dep[e - 1], minf(dep[e + N], dep[e - N]))):
						s[i] = 1
				see[r] = s
		for r in ps.size():
			var q := ps[r]
			var s := see[r]
			for f in q.dead.size():
				if f % 128 == 0:
					await tick()
				if not q.dead[f] and s[q.t[f * 3]] != 1 and s[q.t[f * 3 + 1]] != 1 and s[q.t[f * 3 + 2]] != 1:
					q.dead[f] = 1
					q.n -= 1


	func _raster(q: Part, v: PackedVector3Array) -> void:
		for f in q.dead.size():
			if q.dead[f]:
				continue
			if f % 48 == 0:
				await tick()
			var a := v[q.t[f * 3]]
			var b := v[q.t[f * 3 + 1]]
			var c := v[q.t[f * 3 + 2]]
			var l := a.min(b).min(c)
			var g := a.max(b).max(c)
			var x0 := ceili(l.x - 0.5)
			var x1 := floori(g.x - 0.5)
			var y0 := ceili(l.y - 0.5)
			var y1 := floori(g.y - 0.5)
			if x1 < x0 or y1 < y0:
				continue
			b -= a
			c -= a
			var ar := b.x * c.y - c.x * b.y
			if absf(ar) < 1e-4:
				continue
			for yy in range(y0, y1 + 1):
				var fy := yy + 0.5 - a.y
				for xx in range(x0, x1 + 1):
					var fx := xx + 0.5 - a.x
					var wb := (fx * c.y - c.x * fy) / ar
					var wc := (b.x * fy - fx * b.y) / ar
					if wb >= 0.0 and wc >= 0.0 and wb + wc <= 1.0:
						var z := a.z + b.z * wb + c.z * wc
						if z > dep[yy * N + xx]:
							dep[yy * N + xx] = z
