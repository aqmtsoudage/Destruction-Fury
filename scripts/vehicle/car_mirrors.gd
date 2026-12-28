class_name CarMirrors
extends Node3D
## Miroirs vivants de la vue cockpit (rétroviseur intérieur et deux extérieurs) : mêmes lois et mêmes constantes que
## ckMiroir, ckGlace et ckMirUpd du jeu web (docs/index.html). Enfant de CarCockpit, donc seulement pour la voiture suivie.
##
## Une petite image par miroir (PX : pixels selon la qualité, bien moins que la vue directe), une seule refaite par image
## affichée, à tour de rôle parmi ceux qui sont dans le champ (Low : une image sur deux). Aucun coût hors de la vue cockpit.
## Entre deux, le shader relit l'image selon la direction réfléchie (cockpit_mirror.gdshader).
## La normale est celle d'un miroir réglé par son pilote (vers l'arrière), bombé pour couvrir l'angle voulu.
## Glace extérieure : _glace prend les triangles tournés vers l'arrière de la pièce mirL ou mirR ; la plaque est fille de la
## pièce : elle plie, tombe et disparaît avec elle.

const L_CKPIT := 1 << 17                 # calque 18 : habitacle et glaces, que les miroirs ne dessinent pas
const L_FIN := 1 << 16                   # calque 17 : cailloux, moins d'un point dans un miroir et jusqu'au quart de ses triangles
const PX := [Vector2(256.0, 14e3), Vector2(320.0, 22e3), Vector2(448.0, 40e3), Vector2(512.0, 56e3)]   # largeur de l'intérieur, surface d'un extérieur
const WX := 0.56                         # intérieur : angle couvert en largeur (rad)
const VY := 1.15                         # extérieurs : angle couvert en hauteur, au plus (rad)
const RAD := 1.2                         # extérieurs : rayon de la glace (m)
const NAMED := ["glac", "mirg", "mirr", "reflec", "trmir", "lensc"]

static var _glaces := {}

var car: Car
var list: Array[Dictionary] = []         # {vp, cam, mat, par, c, n, s, me}
var _i := 0
var _n := 0
var _warm := false


func _init(p_car: Car) -> void:
	car = p_car
	name = "Miroirs"
	process_priority = 100               # après la caméra du match : l'image et la vue sont de la même image
	set_process(false)


## eye : œil au repos ; inner : pièce qui porte la glace intérieure, surface ck_mirror (rétroviseur du kit ou habitacle modelé).
func setup(eye: Vector3, inner: MeshInstance3D) -> void:
	var e := inner.transform.basis.x.length()
	for s in inner.mesh.get_surface_count():
		if inner.mesh.surface_get_material(s).resource_name.get_slice(".", 0) == "ck_mirror":
			var b := _box(inner.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX])
			var c := b.get_center()
			var o := inner.transform * c
			# Devant l'arrière de la voiture, rien n'est dessiné : ni habitacle, ni coffre, ni pilote.
			var u := _add(eye, inner, c, o, b.size.x * e, b.size.y * e, 0.0, o.z + float(VehicleTypes.TYPES[car.type_id]["L"]) * 0.5 + 0.08)
			inner.set_surface_override_material(s, u["mat"])
	if car.damage == null:
		return
	for p: Dictionary in car.damage._parts:
		var key := String(p["key"]).to_lower()
		if key != "mirl" and key != "mirr":
			continue
		var g := _glace(car.type_id + ("_xq" if Quality.xq() else "") + key, p["m"])
		if g.is_empty():
			continue
		var bb: AABB = g["bb"]
		var cc := bb.get_center()
		var oo := cc + (p["p0"] as Vector3)
		var x := _add(eye, p["m"], cc, oo, bb.size.x, bb.size.y, 1.0 if oo.x > 0.0 else -1.0, 0.07)
		var me := MeshInstance3D.new()
		me.mesh = g["mesh"]
		me.material_override = x["mat"]
		me.layers = L_CKPIT
		me.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		me.visible = false
		(p["m"] as Node3D).add_child(me)
		x["me"] = me


## Un miroir : par porte la glace, c = centre dans son repère, o = place au repos dans la voiture, w x h = taille (m),
## s = côté (0 : intérieur).
func _add(eye: Vector3, par: Node3D, c: Vector3, o: Vector3, w: float, h: float, s: float, near: float) -> Dictionary:
	var v := o - eye
	var dist := v.length()
	v /= dist
	var r := RAD if s != 0.0 else 2.0 * w / maxf(0.2, WX - w / dist)
	var rv := maxf(r, 2.0 * h / maxf(0.1, VY - h / dist)) if s != 0.0 else r      # grande glace de camion : presque plate en hauteur
	var ax := s * 0.25 * (w / dist + 2.0 * w / r)
	var ay := (-0.1 if s != 0.0 else -0.35) * (h / dist + 2.0 * h / rv)
	var d := Vector3(sin(ax) * cos(ay), sin(ay), -cos(ax) * cos(ay))
	var n0 := (d - v).normalized()
	var bx := Vector3.UP.cross(d).normalized()
	var by := d.cross(bx)
	var tn := Vector2.ZERO
	for i in [-1.0, 0.0, 1.0]:
		for j in [-1.0, 0.0, 1.0]:
			var q := Vector3(i * w * 0.5, j * h * 0.5, 0.0)
			var n := (n0 + Vector3(q.x / r, q.y / rv, 0.0)).normalized()
			var k := _reflect((q + o - eye).normalized(), n)
			var z := k.dot(d)
			tn = tn.max(Vector2(absf(k.dot(bx) / z), absf(k.dot(by) / z)))
	tn *= 1.15
	var px: Vector2 = PX[clampi(Quality.level(), 0, 3)]
	var pw := sqrt(px.y * tn.x / tn.y) if s != 0.0 else px.x
	var vp := SubViewport.new()
	vp.size = Vector2i(roundi(pw / 4.0) * 4, roundi(pw * tn.y / tn.x / 4.0) * 4)
	vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	vp.gui_disable_input = true
	vp.mesh_lod_threshold = 3.0
	add_child(vp)
	# Même anticrénelage que la vue directe : mêmes programmes de rendu, rien à compiler en partie.
	vp.msaa_3d = get_viewport().msaa_3d
	vp.anisotropic_filtering_level = get_viewport().anisotropic_filtering_level
	var cam := Camera3D.new()
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.fov = rad_to_deg(2.0 * atan(tn.y))
	cam.near = near
	cam.cull_mask = 0xFFFFF & ~(L_CKPIT | L_FIN | Reflections.L_ENV)
	vp.add_child(cam)
	cam.current = true
	tn.x = tn.y * float(vp.size.x) / float(vp.size.y)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/cockpit_mirror.gdshader")
	m.set_shader_parameter("tex", vp.get_texture())
	m.set_shader_parameter("ctr", c)
	m.set_shader_parameter("nrm", n0)
	m.set_shader_parameter("bomb", Vector2(1.0 / r, 1.0 / rv))
	m.set_shader_parameter("tn", tn)
	var u := {"vp": vp, "cam": cam, "mat": m, "par": par, "c": c, "n": n0, "s": s, "me": null, "ok": false, "r": Vector2(r, rv)}
	list.append(u)
	return u


static func _reflect(v: Vector3, n: Vector3) -> Vector3:
	return v - n * (2.0 * v.dot(n))


## Montre ou cache les miroirs (CarCockpit.set_shown) : la première image de chacun est refaite.
func set_shown(v: bool) -> void:
	for u in list:
		u["ok"] = false
		(u["mat"] as ShaderMaterial).set_shader_parameter("ok", 0.0)
		(u["vp"] as SubViewport).render_target_update_mode = SubViewport.UPDATE_DISABLED
		if is_instance_valid(u["me"]):
			(u["me"] as Node3D).visible = v
	set_process(v)


## Sous l'écran de chargement (Warmup) : un miroir par image, même hors du champ.
func warm(v: bool) -> void:
	_warm = v


func _process(_dt: float) -> void:
	var view := get_viewport().get_camera_3d()
	if view == null or not is_instance_valid(car) or car.model == null:
		return
	var see: Array[Dictionary] = []
	var fresh: Array[Dictionary] = []
	var tn := tan(deg_to_rad(view.fov) * 0.5)
	var vr := get_viewport().get_visible_rect().size
	var inv := view.global_transform.affine_inverse()
	for u in list:
		if not is_instance_valid(u["par"]):
			continue
		var par: Node3D = u["par"]
		if u["me"] != null:
			# Rétroviseur arraché : sa glace est en éclats.
			var held := car.model.is_ancestor_of(par)
			(u["me"] as Node3D).visible = held
			if not held:
				continue
		if not _warm:
			var q := inv * (_xf(par) * (u["c"] as Vector3))
			if q.z > -0.05 or absf(q.y / q.z) > tn * 1.15 or absf(q.x / q.z) > tn * vr.x / maxf(vr.y, 1.0) * 1.12:
				continue
		see.append(u)
		if not u["ok"]:
			fresh.append(u)
	if see.is_empty():
		return
	_n += 1
	if Quality.level() == 0 and not _warm and _n % 2 == 1:
		return
	for k in see.size():
		var u := fresh[k % fresh.size()] if not fresh.is_empty() else see[_i % see.size()]
		_i += 1
		if _go(u, view):
			return


## Place affichée d'un nœud (voiture interpolée entre deux pas de physique).
func _xf(n: Node3D) -> Transform3D:
	return n.get_global_transform_interpolated() if n.is_inside_tree() else n.global_transform


## Place la caméra d'un miroir et demande son image ; faux s'il tourne le dos à l'œil.
func _go(u: Dictionary, view: Camera3D) -> bool:
	var x := _xf(u["par"])
	var c := x * (u["c"] as Vector3)
	var n := (x.basis * (u["n"] as Vector3)).normalized()
	var v := (c - view.global_position).normalized()
	if v.dot(n) > -0.05:
		return false
	var d := _reflect(v, n)
	var cam: Camera3D = u["cam"]
	cam.far = view.far
	cam.look_at_from_position(c + n * (0.03 if u["s"] != 0.0 else 0.0), c + d * 10.0, _xf(car.model).basis.y)
	var m: ShaderMaterial = u["mat"]
	m.set_shader_parameter("to_cam", cam.global_basis.transposed())
	m.set_shader_parameter("ok", 1.0)
	u["ok"] = true
	(u["vp"] as SubViewport).render_target_update_mode = SubViewport.UPDATE_ONCE
	return true


# ================================================================ glace d'un rétroviseur extérieur

## Triangles de la glace d'une pièce mirL ou mirR, avancés de 1,5 mm : {mesh, bb}, {} s'il n'y en a pas. Matière de verre
## nommée ; sinon garniture sombre ; sinon le plus grand morceau plat tourné vers l'arrière, hors tôle. Une fois par modèle.
static func _glace(ck: String, piv: Node3D) -> Dictionary:
	if _glaces.has(ck):
		return _glaces[ck]
	var rows := []                       # [matière, sommets par trois, normales x 2 aires]
	var named := 0
	for nd in piv.get_children():
		var mi := nd as MeshInstance3D
		var bits := String(nd.name).split("__")
		if mi == null or mi.mesh == null or bits.size() < 3:
			continue
		var f := mi.mesh.get_faces()
		var nn := PackedVector3Array()
		nn.resize(f.size() / 3)
		var back := 0.0
		for t in nn.size():
			# Godot tourne les faces dans l'autre sens que le glTF.
			nn[t] = (f[t * 3 + 2] - f[t * 3]).cross(f[t * 3 + 1] - f[t * 3])
			if nn[t].z < 0.0:
				back += nn[t].length() * 0.5
		if NAMED.any(func(s: String) -> bool: return bits[2].contains(s)):
			named = 1
		elif bits[2] == "dark" and back > 0.008 and named == 0:
			named = 2
		rows.append([bits[2], f, nn])
	var best := []                       # morceaux : [note, aire, triangles, normale, sommets]
	for r: Array in rows:
		var k: String = r[0]
		if named == 1 and not NAMED.any(func(s: String) -> bool: return k.contains(s)) or named == 2 and k != "dark" or named == 0 and k == "paint" and rows.size() > 1:
			continue
		var nn: PackedVector3Array = r[2]
		var sel := PackedInt32Array()
		for lim: bool in [false, true]:
			for t in nn.size():
				var a := nn[t].length()
				if a > 1e-9 and (absf(nn[t].z) if lim else -nn[t].z) / a > 0.55:
					sel.append(t)
			if not sel.is_empty() or named != 1:
				break
		best.append_array(_pieces(r[1], nn, sel, named == 1, 2.0 if k == "chrome" else 1.0))
	if best.is_empty():
		_glaces[ck] = {}
		return {}
	best.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var big: float = best[0][1]
	best = best.filter(func(b: Array) -> bool: return b[1] > big * 0.25) if named == 1 else best.slice(0, 1)
	var gl := PackedVector3Array()
	for b: Array in best:
		for t: int in b[2]:
			for i in 3:
				gl.append((b[4] as PackedVector3Array)[t * 3 + i])
	var bb := _box(gl)
	# Coque un peu bombée devant la glace (a6, u8, w2 : 2 à 13 mm) : la plaque passe devant. Neuf points : face la plus en
	# arrière de la pièce contre celle de la glace.
	var nf := 0
	var front := 0.0
	for i: float in [0.2, 0.5, 0.8]:
		for j: float in [0.2, 0.5, 0.8]:
			var x := bb.position.x + bb.size.x * i
			var y := bb.position.y + bb.size.y * j
			var g := _z_at(gl, x, y)
			var q := -9.0
			for r: Array in rows:
				q = maxf(q, g - _z_at(r[1], x, y))
			if g < 9.0 and q > 0.001 and q < 0.015:
				nf += 1
				front = maxf(front, q)
	front = 0.0015 + (front if nf > 3 else 0.0)
	var out := PackedVector3Array()
	for b: Array in best:
		var n: Vector3 = b[3]
		var off := n * (-front if n.z > 0.0 else front)
		for t: int in b[2]:
			for i in 3:
				out.append((b[4] as PackedVector3Array)[t * 3 + i] + off)
	bb = _box(out)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = out
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_glaces[ck] = {"mesh": mesh, "bb": bb}
	return _glaces[ck]


static func _box(p: PackedVector3Array) -> AABB:
	var bb := AABB(p[0], Vector3.ZERO)
	for v in p:
		bb = bb.expand(v)
	return bb


## z de la face la plus en arrière des triangles f à l'aplomb du point (x, y) de la glace ; 9 s'il n'y en a pas.
static func _z_at(f: PackedVector3Array, x: float, y: float) -> float:
	var z := 9.0
	for t in range(0, f.size(), 3):
		var a := f[t]
		var b := f[t + 1] - a
		var c := f[t + 2] - a
		var d := b.x * c.y - b.y * c.x
		if absf(d) < 1e-10:
			continue
		var u := ((x - a.x) * c.y - (y - a.y) * c.x) / d
		var v := (b.x * (y - a.y) - b.y * (x - a.x)) / d
		if u >= 0.0 and v >= 0.0 and u + v <= 1.0:
			z = minf(z, a.z + u * b.z + v * c.z)
	return z


## Morceaux d'un seul tenant (sommets communs) des triangles sel, notés par leur aire et leur planéité.
static func _pieces(f: PackedVector3Array, nn: PackedVector3Array, sel: PackedInt32Array, glass: bool, w: float) -> Array:
	var ids := {}
	var pa := PackedInt32Array()
	var own := PackedInt32Array()
	for t in sel:
		var first := -1
		for i in 3:
			var k := Vector3i((f[t * 3 + i] * 5000.0).round())
			var id: int = ids.get(k, -1)
			if id < 0:
				id = pa.size()
				ids[k] = id
				pa.append(id)
			if first < 0:
				first = id
			var a := first
			while pa[a] != a:
				a = pa[a]
			while pa[id] != id:
				id = pa[id]
			pa[id] = a
		own.append(first)
	var grp := {}
	for i in sel.size():
		var a := own[i]
		while pa[a] != a:
			a = pa[a]
		if not grp.has(a):
			grp[a] = []
		(grp[a] as Array).append(sel[i])
	var out := []
	for g: Array in grp.values():
		var n := Vector3.ZERO
		var c := Vector3.ZERO
		var ar := 0.0
		for t: int in g:
			var a := nn[t].length()
			ar += a
			n += nn[t]
			c += (f[t * 3] + f[t * 3 + 1] + f[t * 3 + 2]) / 3.0 * a
		n = n.normalized()
		c /= ar
		var s := 0.0
		for t: int in g:
			for i in 3:
				s += pow((f[t * 3 + i] - c).dot(n), 2.0)
		out.append([ar * w * (1.0 if glass else exp(-s / (g.size() * 3.0) / 1.44e-4)), ar * 0.5, g, n, f])
	return out
