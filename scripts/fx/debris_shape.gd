class_name DebrisShape
extends RefCounted
## Forme d'une pièce arrachée, pour sa chute (dbHull et dbFlat du jeu web) : ses points extrêmes, bosses et plis compris,
## autour de son centre. Elle tourne autour de ce centre, touche le sol par ces points et finit posée sur une face stable.
##
## Les sommets sont relus une seule fois par maillage, au montage de la voiture (prepare) : en pleine partie, les relire sur
## la carte graphique arrêterait l'image. Les points sont ensuite déplacés avec la tôle par petites tranches pendant que la
## pièce vole (work) ; en attendant, sa boîte sert de forme.

const SMALL := 0.2         # taille (m) sous laquelle une pièce ne tombe pas : elle part en éclats
const SMALL_LAMP := 0.25   # de même pour un feu
const MID := 48            # points relevés au milieu d'une tôle, là où une bosse peut ressortir

static var _dirs := PackedVector3Array()

var c := Vector3.ZERO                 # centre, dans les axes de la pièce, depuis son origine
var pts := PackedVector3Array()       # points extrêmes autour du centre
var rad := 0.1
var face := Vector3.ZERO              # direction de la pièce qui finira vers le bas (nulle : à choisir)
var thin := Vector3.UP                # axe le plus mince
var ready := false
var _todo: Array[Array] = []          # par maillage : points, matrice vers la pièce, décalage, déformé, plis, pli de panneau
var _got := PackedVector3Array()
var _dmg: CarDamage
var _st := {}


## Relit les sommets de mesh et en garde les plus écartés, puis quelques autres au milieu : [extrêmes, milieu].
static func sample(mesh: Mesh) -> Array:
	if mesh.has_meta(&"forme"):
		return mesh.get_meta(&"forme")
	var out := [PackedVector3Array(), PackedVector3Array()]
	if mesh is ArrayMesh and mesh.get_surface_count() == 1 and (mesh as ArrayMesh).surface_get_primitive_type(0) == Mesh.PRIMITIVE_TRIANGLES:
		var cs := mesh.create_convex_shape(true, false)
		if cs and cs.points.size() > 3:
			out[0] = extremes(cs.points)
		var v: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var k := mini(MID, v.size())
		for i in k:
			out[1].append(v[i * v.size() / k])
	if out[0].is_empty():
		var b := mesh.get_aabb()
		for i in 8:
			out[0].append(b.get_endpoint(i))
	mesh.set_meta(&"forme", out)
	return out


## Prépare tous les maillages sous n (montage de la voiture).
static func prepare(n: Node) -> void:
	for q: Node in [n] + n.find_children("*", "MeshInstance3D", true, false):
		var mi := q as MeshInstance3D
		if mi and mi.mesh:
			sample(mi.mesh)


## Points extrêmes de p : dans 26 directions, et plus serré autour des deux faces larges, où la pièce se posera.
static func extremes(p: PackedVector3Array) -> PackedVector3Array:
	if _dirs.is_empty():
		for x in [-1.0, 0.0, 1.0]:
			for y in [-1.0, 0.0, 1.0]:
				for z in [-1.0, 0.0, 1.0]:
					if x != 0.0 or y != 0.0 or z != 0.0:
						_dirs.append(Vector3(x, y, z).normalized())
	var on := {}
	for d in _dirs:
		on[_far(p, d)] = true
	var t := _thin(p, on)
	var a := t.cross(Vector3.RIGHT if absf(t.x) < 0.6 else Vector3.UP).normalized()
	var b := t.cross(a)
	for r: float in [0.08, 0.24]:
		for i in 8:
			var q := (a * cos(i * PI / 4.0) + b * sin(i * PI / 4.0)) * r
			on[_far(p, t + q)] = true
			on[_far(p, q - t)] = true
	var out := PackedVector3Array()
	for i: int in on:
		out.append(p[i])
	return out


static func _far(p: PackedVector3Array, d: Vector3) -> int:
	var best := -1e9
	var k := 0
	for i in p.size():
		var s := p[i].dot(d)
		if s > best:
			best = s
			k = i
	return k


## Axe le plus mince du nuage p, parmi 26 ; on : rangs des points à regarder.
static func _thin(p: PackedVector3Array, on: Dictionary) -> Vector3:
	var w := 1e9
	var t := Vector3.UP
	for d in _dirs:
		var lo := 1e9
		var hi := -1e9
		for i: int in on:
			var s := p[i].dot(d)
			lo = minf(lo, s)
			hi = maxf(hi, s)
		if hi - lo < w:
			w = hi - lo
			t = d
	return t


## Boîte de tout ce que porte node, dans ses axes, à la taille du monde.
static func box(node: Node3D) -> AABB:
	var inv := Transform3D(node.global_basis.orthonormalized(), node.global_position).affine_inverse()
	var out := AABB()
	var first := true
	for q: Node in [node] + node.find_children("*", "MeshInstance3D", true, false):
		var mi := q as MeshInstance3D
		if mi == null or mi.mesh == null or not mi.visible:
			continue
		var b := (inv * mi.global_transform) * mi.mesh.get_aabb()
		out = b if first else out.merge(b)
		first = false
	return out


## Taille d'une boîte vue sur sa plus grande face (m).
static func size_of(b: AABB) -> float:
	var s := b.size
	return sqrt(maxf(s.x * s.y, maxf(s.y * s.z, s.x * s.z)))


func _init(node: Node3D, dmg: CarDamage, st: Dictionary) -> void:
	_dmg = dmg
	_st = st
	var inv := Transform3D(node.global_basis.orthonormalized(), node.global_position).affine_inverse()
	var bx := AABB()
	for q: Node in [node] + node.find_children("*", "MeshInstance3D", true, false):
		var mi := q as MeshInstance3D
		if mi == null or mi.mesh == null or not mi.visible:
			continue
		var m := mi.material_override as ShaderMaterial
		var off := Vector3.ZERO
		var dk := 0.0
		var pf := Vector4.ZERO
		var wr := Vector3.ZERO
		if m and dmg:
			var own := m.shader == preload("res://shaders/car_paint.gdshader")
			var v: Variant = m.get_shader_parameter("dent_wr")
			if v != null:
				wr = v
			v = mi.get_instance_shader_parameter("dent_k") if own else m.get_shader_parameter("dent_k")
			dk = 1.0 if v == null and m.get_shader_parameter("dent_c") != null else (0.0 if v == null else fmod(float(v), 4.0))      # + 4 : tôle de structure
			v = mi.get_instance_shader_parameter("lpos_off") if own else m.get_shader_parameter("lpos_off")
			if v != null:
				off = v
			v = mi.get_instance_shader_parameter("pfold") if own else m.get_shader_parameter("pfold")
			if v != null:
				pf = v
		var xf := inv * mi.global_transform
		# Un maillage né du choc n'a pas été préparé : sa boîte suffit.
		var s: Array = mi.mesh.get_meta(&"forme", [])
		if s.is_empty():
			var b := mi.mesh.get_aabb()
			var e := PackedVector3Array()
			for i in 8:
				e.append(b.get_endpoint(i))
			s = [e, PackedVector3Array()]
		var p: PackedVector3Array = s[0].duplicate()
		if dk > 0.5:
			p.append_array(s[1])
		_todo.append([p, xf, off, dk > 0.5, wr, pf])
		var bb := mi.mesh.get_aabb()
		if dk > 0.5:
			bb.position += dmg.disp_in(st, bb.get_center() + off)
		bx = xf * bb if _todo.size() == 1 else bx.merge(xf * bb)
	# En attendant : la boîte.
	c = bx.get_center()
	rad = maxf(0.05, bx.size.length() * 0.5)
	for i in 8:
		pts.append(bx.get_endpoint(i) - c)
	thin = Vector3.ZERO
	thin[bx.size.min_axis_index()] = 1.0


func _shape(p: PackedVector3Array) -> void:
	if p.is_empty():
		p.append(Vector3.ZERO)
	pts = extremes(p)
	c = Vector3.ZERO
	for q in pts:
		c += q / pts.size()
	rad = 0.05
	var on := {}
	for i in pts.size():
		pts[i] -= c
		rad = maxf(rad, pts[i].length())
		on[i] = true
	thin = _thin(pts, on)
	face = Vector3.ZERO


## Déplace les points restants avec la tôle, jusqu'à la date limite end (µs) ; la forme est à jour à l'image d'après.
func work(end: int) -> void:
	if _todo.is_empty():
		ready = true
		_shape(_got)
		_got = PackedVector3Array()
		_dmg = null
		_st = {}
		return
	while not _todo.is_empty():
		var t: Array = _todo[-1]
		var p: PackedVector3Array = t[0]
		while not p.is_empty():
			if Time.get_ticks_usec() > end:
				return
			var v := p[-1]
			p.remove_at(p.size() - 1)
			var w := v
			var pf: Vector4 = t[5]
			if pf.y != 0.0 or pf.w != 0.0:
				var f := CarDamage._fold_pt(v, v.z, pf)
				w = Vector3(f.x, f.y, f.z)
			if t[3] and is_instance_valid(_dmg):
				w += _dmg.disp_in(_st, v + (t[2] as Vector3), t[4])
			_got.append((t[1] as Transform3D) * w)
		_todo.pop_back()


## Hauteur du centre au-dessus d'un plan quand la direction d de la pièce est vers le bas.
func low(d: Vector3) -> float:
	var b := -1e9
	for q in pts:
		b = maxf(b, q.dot(d))
	return b


## Choisit la face sur laquelle la pièce se pose : le centre descend au plus bas, depuis le côté u qui touche et depuis ses
## deux faces les plus larges ; la plus proche de u parmi les bonnes.
func choose(u: Vector3) -> void:
	var fs: Array[Vector3] = []
	var hs := PackedFloat32Array()
	for d: Vector3 in [u, thin, -thin]:
		var s := 0.35
		for k in 40:
			var q := pts[_far(pts, d)]
			var g := q - d * q.dot(d)
			var l := g.length()
			if l < 1e-4:
				break
			d = (d - g * (s / l)).normalized()
			s *= 0.88
		fs.append(d)
		hs.append(low(d))
	var m := minf(hs[0], minf(hs[1], hs[2])) * 1.3 + 0.02
	var best := -2.0
	for i in 3:
		if hs[i] <= m and fs[i].dot(u) > best:
			best = fs[i].dot(u)
			face = fs[i]
