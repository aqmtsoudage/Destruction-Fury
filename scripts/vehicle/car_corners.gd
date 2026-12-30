class_name CarCorners
extends MeshInstance3D
## Trains roulants visibles aux roues (jeu web : cornAx, cornGeo, corners et cornUp de docs/index.html) :
## un seul maillage par voiture, un coin par roue. Selon la transmission du modèle : arbre de roue à soufflets,
## bras, biellette et combiné ressort-amortisseur, ou essieu (rigide s'il est moteur) avec tambour, lames ou ressort.
## Deux matrices par coin (shaders/car_corners.gdshader) : la jambe va du moyeu à son accroche sous la caisse, le
## moyeu suit la roue. Roue arrachée : elle emporte son disque ou son tambour ; le bras descend jusqu'à ce que le
## moyeu nu porte par terre, où il racle.

const MAX := 6                       # coins au plus (camions à double essieu arrière)
const FAR := 40.0                    # au-delà : caché (24 m en Low)
const DARK_SPRING := {"g1": true}    # ressorts noirs d'origine, visibles entre le pneu et l'aile (web : SPRN)
const ARM_PIVOT := {"g1": Vector2(0.405, 0.5)}    # bras arrière : hauteur et distance de son accroche, quand le passage de roue descend plus bas que le plancher (web : ARMP)

static var _geo := {}
static var _discs := {}

var car: Car
var _l: Array[Dictionary] = []
var _r := PackedVector4Array()
var _mat: ShaderMaterial
var _dirty := true


## Essieu d'une voiture : drv moteur, live pont rigide, beam essieu simple ; xi, yi : accroche de la jambe sous la caisse.
static func axle(t: Dictionary, front: bool) -> Dictionary:
	var big: bool = t["cat"] != "car" and t["cat"] != "suv"
	var dr: String = t["drive"]
	var drv := dr == "awd" or dr == ("fwd" if front else "rwd")
	var live := big and drv
	var beam := not drv and (big or not front)
	var wr: float = t["wr"]
	if live or beam:
		return {"drv": drv, "live": live, "beam": beam, "xi": 0.1 if live else 0.02, "yi": wr}
	return {"drv": drv, "live": false, "beam": false, "xi": float(t["W"]) * 0.13,
		"yi": clampf(float(t["ride"]) - 0.06, wr - 0.07, wr + 0.07)}


## Disque (ou tambour d'un essieu rigide) emporté par la roue arrachée, à poser dans la roue du côté gauche (x vers
## l'extérieur) ; null si la roue a déjà le sien (qualités hautes).
static func wheel_disc(car_: Car, front: bool) -> MeshInstance3D:
	var t: Dictionary = VehicleTypes.TYPES[car_.type_id]
	var q := axle(t, front)
	var solid: bool = q["live"] or q["beam"]
	var rk := float(t.get("rk", 0.6))
	if not solid and WheelMesh.parts(car_.wr, car_.ww, rk, car_.rim_own()).has("disc"):
		return null
	var h := 0.07 if solid else 0.02
	var key := "%s%s" % [car_.type_id, "t" if solid else ""]
	if not _discs.has(key):
		var r := car_.wr * rk * (0.7 if solid else 0.84)
		var k := KitMesh.new()
		k.metal = 0.35
		# Piste, bol et alésage : [rayon, épaisseur, couleur].
		for q2: Array in [[r, h, Color(0.13, 0.07, 0.04) if solid else Color(0.3, 0.29, 0.28)],
				[r * 0.5, h + 0.03, Color(0.08, 0.05, 0.035) if solid else Color(0.12, 0.115, 0.11)],
				[r * 0.2, h + 0.036, Color(0.03, 0.03, 0.033)]]:
			k.cone(Vector3(float(q2[1]) * -0.5, 0, 0), Vector3.RIGHT, q2[0], q2[0], q2[1], q2[2], 20)
		_discs[key] = k.commit()
	var mi := MeshInstance3D.new()
	mi.mesh = _discs[key]
	mi.position.x = car_.ww * 0.4 + 0.004 + h * 0.5
	return mi


## Essieux [z, avant] du véhicule.
static func axles(car_: Car, t: Dictionary) -> Array:
	if t.get("tandem", false):
		var th := float(t.get("tsp", 1.4)) * 0.5
		return [[car_.a, true], [-car_.b + th, false], [-car_.b - th, false]]
	return [[car_.a, true], [-car_.b, false]]


## Demi-largeur de l'habitacle autour du point p : la plus grande des neuf cases voisines.
static func _cabin(mur: Dictionary, p: Vector3) -> float:
	var n: Array = mur["n"]
	var h: Array = mur["h"]
	var i := floori((p.z - float(mur["o"][0])) / float(mur["p"]))
	var j := floori((p.y - float(mur["o"][1])) / float(mur["p"]))
	var out := 0.0
	for a in range(maxi(0, i - 1), mini(int(n[0]) - 1, i + 1) + 1):
		for b in range(maxi(0, j - 1), mini(int(n[1]) - 1, j + 1) + 1):
			out = maxf(out, h[a * int(n[1]) + b])
	return out


## Fond des passages de roue d'une voiture (garniture btrim) reculé vers l'intérieur : l'arbre de roue et le bras se voient.
## Un passage modélisé à l'envers d'un côté est retourné vers la roue. Rend src s'il n'y a rien à faire.
## mur : peau et encombrement de l'habitacle (tools/veh_mur.py) quand celui-ci est dessiné ; le fond s'arrête à 1,5 cm de lui,
## sinon les garnitures sortent dans le passage de roue.
static func arch_in(car_: Car, src: Mesh, mur := {}) -> Mesh:
	var t: Dictionary = VehicleTypes.TYPES[car_.type_id]
	if (t["cat"] != "car" and t["cat"] != "suv") or src.get_surface_count() != 1:
		return src
	var arr := src.surface_get_arrays(0)
	var P: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var N: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var ax := [car_.a, -car_.b]
	var r2 := pow(car_.wr * 1.35, 2.0)
	var nv := P.size()
	var cn := PackedInt32Array()
	cn.resize(nv)
	cn.fill(-1)
	var wl := PackedByteArray()
	wl.resize(nv)
	for i in nv:
		var p := P[i]
		var x := absf(p.x)
		if x < car_.wx - 0.36:
			continue
		for k in 2:
			if Vector2(p.y - car_.wr, p.z - float(ax[k])).length_squared() < r2:
				cn[i] = k * 2 + int(p.x > 0.0)
				wl[i] = int(x < car_.wx - 0.16)
	var bad := [0.0, 0.0, 0.0, 0.0]
	var tr: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
	for q in range(0, I.size(), 3):
		var i := I[q]
		var j := I[q + 1]
		var k := I[q + 2]
		var c := cn[i]
		if c < 0 or cn[j] != c or cn[k] != c or wl[i] + wl[j] + wl[k] == 0:
			continue
		tr[c].append(q)
		if wl[i] + wl[j] + wl[k] == 3:
			# Godot : faces avant dans le sens des aiguilles d'une montre.
			var nx := -((P[j] - P[i]).cross(P[k] - P[i])).x
			bad[c] += -nx if c & 1 else nx
	for c in 4:
		if bad[c] <= 0.0:
			continue
		var s := {}
		for q in tr[c]:
			var j := I[q + 1]
			I[q + 1] = I[q + 2]
			I[q + 2] = j
			for e in 3:
				s[I[q + e]] = true
		for i: int in s:
			N[i] = -N[i]
	for i in nv:
		if wl[i]:
			P[i].x -= signf(P[i].x) * (0.27 if not mur.has("h") else clampf(absf(P[i].x) - _cabin(mur, P[i]) - 0.015, 0.0, 0.27))
	arr[Mesh.ARRAY_VERTEX] = P
	arr[Mesh.ARRAY_NORMAL] = N
	arr[Mesh.ARRAY_INDEX] = I
	arr[Mesh.ARRAY_TANGENT] = null
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## Trains roulants de la voiture (roues déjà posées, dégâts préparés).
static func make(p_car: Car) -> CarCorners:
	var c := CarCorners.new()
	c.name = "TrainsRoulants"
	c.car = p_car
	c._setup()
	return c


func _setup() -> void:
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var ax := axles(car, t)
	if not _geo.has(car.type_id):
		_geo[car.type_id] = _build(car, t, ax)
	var g: Dictionary = _geo[car.type_id]
	mesh = g["mesh"]
	var big: bool = t["cat"] != "car" and t["cat"] != "suv"
	var ci := 0
	for ia in ax.size():
		var front: bool = ax[ia][1]
		var z: float = ax[ia][0]
		var q := axle(t, front)
		for sx in [1.0, -1.0]:
			var wi := (0 if front else 2) + (0 if sx > 0.0 else 1)
			var w: Dictionary = car.wheels[wi]
			var piv: Node3D = null
			for n: Node3D in w["nodes"]:
				if absf(float(n.get_meta("z0", z)) - z) < 0.01:
					piv = n
					break
			var h: float = float(t["ride"]) - 0.08 - car.wr if big else float(g["top"][ci])
			_l.append({"w": wi, "piv": piv, "sx": sx, "A": Vector3(sx * float(q["xi"]), q["yi"], z),
				"n": Vector2(car.wx - float(q["xi"]), car.wr - float(q["yi"])).length(), "H": Vector3(sx * car.wx, car.wr, z),
				"rot": Vector3.ZERO, "h": h, "hr": car.wr * (0.27 if (q["live"] or q["beam"]) else 0.21), "B": Vector3(sx * (car.wx - (0.35 if big else 0.2)), car.wr + h, z)})
			ci += 1
	_r.resize(MAX * 6)
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/car_corners.gdshader")
	material_override = _mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3(-car.wx - 0.6, -0.6, -float(t["L"]) * 0.6), Vector3(car.wx * 2.0 + 1.2, 2.4, float(t["L"]) * 1.2))
	update()


## La tôle a changé : accroches à reprendre.
func dirty() -> void:
	_dirty = true


## Place chaque coin : à chaque image, seulement de près. still : dernière fois avant le sommeil de l'épave (Car._sleep).
func update(still := false) -> void:
	if car.wreck and car.wreck.shown():
		visible = false                    # épave allégée (CarWreck)
		return
	var cam := get_viewport().get_camera_3d() if is_inside_tree() and not still else null
	var near := cam == null or cam.global_position.distance_squared_to(global_position) < pow(24.0 if Quality.level() == 0 else FAR, 2.0)
	visible = near
	if not near and not _dirty:
		return
	var xf := car.model.transform
	for i in _l.size():
		var c := _l[i]
		var sx: float = c["sx"]
		var H: Vector3 = c["H"]
		var rot: Vector3 = c["rot"]
		var gone: bool = car.lost[c["w"]]
		if not gone:
			var p: Node3D = c["piv"]
			H = p.position
			H.x -= float(p.get_meta("x0", 0.0))
			rot = p.rotation
			c["H"] = H
			c["rot"] = rot
		else:
			# Roue partie : le bras descend jusqu'à ce que le moyeu nu porte par terre, ou pend si le sol est trop loin.
			if not c.has("y0"):
				c["y0"] = H.y
				c["dr"] = 0.06
				c["r0"] = rot.z
			var y0: float = c["y0"]
			var dr: float = c["dr"]
			var top := global_transform * Vector3(H.x, y0, H.z)
			var hr: float = c["hr"]
			var k := _ground(top, hr + car.wr) - hr
			var most := car.wr * 0.85
			c["gd"] = k < most + 0.04
			dr += (clampf(k, 0.0, most) - dr) * (1.0 if still else minf(1.0, get_physics_process_delta_time() * 14.0))
			c["dr"] = dr
			H.y = y0 - dr
			rot.z = float(c["r0"]) - sx * (0.04 + atan(dr / float(c["n"])))
			c["H"] = H
			c["rot"] = rot
		if _dirty or not c.has("P"):
			var A: Vector3 = c["A"]
			var B: Vector3 = c["B"]
			c["P"] = A + (car.damage.disp_at(A) if car.damage else Vector3.ZERO)
			c["T"] = Vector3(B.x, B.y + (car.damage.disp_at(B).y if car.damage else 0.0), B.z)
		var d := xf * (c["P"] as Vector3) - H
		var n := maxf(d.length(), 1e-3)
		var x := d / n
		var u := (Vector3.UP - x * x.y).normalized()
		var z := x.cross(u)
		var h: float = c["h"]
		# Ressort et jumelles : étirés ou tassés entre le moyeu et la caisse.
		var v := clampf(((xf * (c["T"] as Vector3)).y - H.y) / h, 0.45, 1.7) if h > 0.15 else 1.0
		_put(i * 2, x * (n / float(c["n"])), u * v, z, H, 0.0)
		var b := Basis.from_euler(rot)
		_put(i * 2 + 1, b.x * -sx, b.y, b.z * -sx, H, 1.0 if gone else 0.0)
	_dirty = false
	_mat.set_shader_parameter("cm", _r)


## Hauteur du point p au-dessus du sol (tremplins et étages compris), far au plus.
func _ground(p: Vector3, far: float) -> float:
	if not is_inside_tree():
		return far
	car._rq.from = p + Vector3.UP * 0.4
	car._rq.to = p + Vector3.DOWN * far
	var hit := get_world_3d().direct_space_state.intersect_ray(car._rq)
	return p.y - (hit["position"] as Vector3).y if not hit.is_empty() else far


## Points des moyeux nus qui touchent le sol.
func scraping() -> PackedVector3Array:
	var o := PackedVector3Array()
	if visible:
		for c in _l:
			if car.lost[c["w"]] and c.get("gd", false):
				var H: Vector3 = c["H"]
				o.append(global_transform * Vector3(H.x + float(c["sx"]) * 0.05, H.y - float(c["hr"]), H.z))
	return o


func _put(k: int, x: Vector3, y: Vector3, z: Vector3, o: Vector3, lost: float) -> void:
	# Trois lignes par matrice ; la roue partie est notée dans le signe d'un décalage de 100 m sur la dernière.
	_r[k * 3] = Vector4(x.x, y.x, z.x, o.x)
	_r[k * 3 + 1] = Vector4(x.y, y.y, z.y, o.y)
	_r[k * 3 + 2] = Vector4(x.z, y.z, z.z, o.z + lost * 100.0)


# ================================================================ maillage

## Sommets, normales, couleurs (linéaires) et [matrice, présence] (1 : roue partie, -1 : roue en place, 0 : toujours).
class Geo:
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var u := PackedVector2Array()
	var k := 0              # matrice en cours
	var f := 0.0            # présence en cours

	func tri(a: Vector3, b: Vector3, d: Vector3, na: Vector3, nb: Vector3, nd: Vector3, col: Color) -> void:
		if (b - a).cross(d - a).dot(na + nb + nd) > 0.0:
			p.append_array([a, d, b])
			n.append_array([na, nd, nb])
		else:
			p.append_array([a, b, d])
			n.append_array([na, nb, nd])
		for i in 3:
			c.append(col)
			u.append(Vector2(k, f))

	func box(s: Vector3, o: Vector3, col: Color) -> void:
		for a in 3:
			for sg in [-1.0, 1.0]:
				var m := Vector3.ZERO
				m[a] = sg
				var e := Vector3.ZERO
				e[(a + 1) % 3] = s[(a + 1) % 3] * 0.5
				var g := Vector3.ZERO
				g[(a + 2) % 3] = s[(a + 2) % 3] * 0.5
				var q := o + m * s * 0.5
				tri(q - e - g, q + e - g, q + e + g, m, m, m, col)
				tri(q - e - g, q + e + g, q - e + g, m, m, m, col)

	## Profil tourné autour de l'axe a->b : pr = [part de la longueur, rayon].
	func lathe(a: Vector3, b: Vector3, pr: Array, col: Color, seg: int, caps := false) -> void:
		var y := (b - a).normalized()
		var x := y.cross(Vector3.UP if absf(y.y) < 0.9 else Vector3.RIGHT).normalized()
		var z := x.cross(y)
		var l := a.distance_to(b)
		for i in seg:
			var d0 := x * cos(TAU * i / seg) + z * sin(TAU * i / seg)
			var d1 := x * cos(TAU * (i + 1) / seg) + z * sin(TAU * (i + 1) / seg)
			for j in pr.size() - 1:
				var q0: Vector2 = pr[j]
				var q1: Vector2 = pr[j + 1]
				var s := y * ((q0.y - q1.y) / maxf((q1.x - q0.x) * l, 1e-4))
				var n0 := (d0 + s).normalized()
				var n1 := (d1 + s).normalized()
				var a0 := a + y * (q0.x * l)
				var a1 := a + y * (q1.x * l)
				tri(a0 + d0 * q0.y, a1 + d0 * q1.y, a1 + d1 * q1.y, n0, n0, n1, col)
				tri(a0 + d0 * q0.y, a1 + d1 * q1.y, a0 + d1 * q0.y, n0, n1, n1, col)
			if caps:
				var r0: float = pr[0].y
				var r1: float = pr[pr.size() - 1].y
				tri(a, a + d0 * r0, a + d1 * r0, -y, -y, -y, col)
				tri(b, b + d0 * r1, b + d1 * r1, y, y, y, col)

	func rod(a: Vector3, b: Vector3, r: float, col: Color, seg := 8) -> void:
		lathe(a, b, [Vector2(0.0, r), Vector2(1.0, r)], col, seg, true)

	func boot(x0: float, x1: float, r0: float, r1: float, col: Color) -> void:
		var pr := []
		for i in 9:
			pr.append(Vector2(i / 8.0, lerpf(r0, r1, i / 8.0) * (1.18 if i & 1 else 0.86)))
		lathe(Vector3(x0, 0, 0), Vector3(x1, 0, 0), pr, col, 10)

	## Combiné ressort-amortisseur, du bras (y0) au haut du passage de roue (y1).
	func coil(x: float, z: float, y0: float, y1: float, sp: Color, dk: Color, gr: Color) -> void:
		var pr := []
		var m := maxi(8, roundi((y1 - y0 - 0.1) / 0.028))
		for i in m + 1:
			pr.append(Vector2(float(i) / m, 0.068 if i & 1 else 0.046))
		lathe(Vector3(x, y0 + 0.1, z), Vector3(x, y1, z), pr, sp, 9)
		rod(Vector3(x, y0, z), Vector3(x, y0 + 0.14, z), 0.034, dk)
		rod(Vector3(x, y0 + 0.09, z), Vector3(x, y0 + 0.11, z), 0.075, gr, 10)


## Dessous de tôle (haut du passage de roue) au-dessus de chaque point (x, z) : hauteur, ou 0 si rien.
## Compte la garniture noire déformable et les tôles fixes peintes (coque sous la voûte).
static func _arch_top(car_: Car, q: Array[Vector2], y0: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(q.size())
	var sheets := car_.model.find_children("def__btrim__*", "MeshInstance3D", true, false)
	sheets.append_array(car_.model.find_children("static__*__paint__*", "MeshInstance3D", true, false))
	for mi: MeshInstance3D in sheets:
		var arr := mi.mesh.surface_get_arrays(0)
		var P: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		for t in range(0, I.size(), 3):
			var a := P[I[t]]
			var b := P[I[t + 1]]
			var c := P[I[t + 2]]
			if maxf(a.y, maxf(b.y, c.y)) < y0:
				continue
			for k in q.size():
				var g := q[k]
				if maxf(a.x, maxf(b.x, c.x)) < g.x or minf(a.x, minf(b.x, c.x)) > g.x or maxf(a.z, maxf(b.z, c.z)) < g.y or minf(a.z, minf(b.z, c.z)) > g.y:
					continue
				var u := (b.x - g.x) * (c.z - g.y) - (c.x - g.x) * (b.z - g.y)
				var v := (c.x - g.x) * (a.z - g.y) - (a.x - g.x) * (c.z - g.y)
				var w := (a.x - g.x) * (b.z - g.y) - (b.x - g.x) * (a.z - g.y)
				var s := u + v + w
				if is_zero_approx(s) or u * s < 0.0 or v * s < 0.0 or w * s < 0.0:
					continue
				var y := (u * a.y + v * b.y + w * c.y) / s
				if y > y0 and (out[k] == 0.0 or y < out[k]):
					out[k] = y
	return out


static func _build(car_: Car, t: Dictionary, ax: Array) -> Dictionary:
	var wx := car_.wx
	var wr := car_.wr
	var ww := car_.ww
	var W: float = t["W"]
	var yb := float(t["ride"]) - 0.01
	var big: bool = t["cat"] != "car" and t["cat"] != "suv"
	var s := 1.35 if big else 1.0
	var DK := Color(0.15, 0.15, 0.16)
	var BK := Color(0.05, 0.05, 0.053)
	var ST := Color(0.55, 0.54, 0.52)
	var GR := Color(0.24, 0.24, 0.24)
	var RT := Color(0.24, 0.12, 0.06)
	var SP := Color(0.045, 0.045, 0.048) if DARK_SPRING.has(car_.type_id) else Color(0.42, 0.1, 0.05)
	var wheel_disc: bool = WheelMesh.parts(wr, ww, float(t.get("rk", 0.6)), car_.rim_own()).has("disc")   # la roue a déjà le sien
	var q2: Array[Vector2] = []
	for e in ax:
		var q := axle(t, e[1])
		var x0 := ww * 0.4 + (float(t.get("dual", 0.0)) * 0.5 if not e[1] else 0.0) + 0.03
		for sx in [1.0, -1.0]:
			q2.append(Vector2(sx * (wx - x0 - (0.07 if (q["beam"] or q["live"]) else 0.045)), float(e[0]) + (-0.1 if e[1] else 0.1)))
	var top := _arch_top(car_, q2, wr + 0.2)
	for i in top.size():
		top[i] = wr * 1.15 if (top[i] == 0.0 or top[i] > wr * 2.5) else top[i] - wr + 0.03
	var g := Geo.new()
	var ci := 0
	for e in ax:
		var front: bool = e[1]
		var q := axle(t, front)
		var L := Vector2(wx - float(q["xi"]), wr - float(q["yi"])).length()
		var iw := ww * 0.4 + (float(t.get("dual", 0.0)) * 0.5 if not front else 0.0)
		var r0 := wr * float(t.get("rk", 0.6))
		var o := iw + 0.03
		var solid: bool = q["live"] or q["beam"]
		for sx in [1.0, -1.0]:
			var f: float = -sx
			g.k = ci * 2
			g.f = 0.0
			if solid:
				var live: bool = q["live"]
				g.rod(Vector3(o, 0, 0), Vector3(L + 0.02, 0, 0), (0.05 if live else 0.036) * s, DK if live else GR)
				if big:
					var xl := maxf(o + 0.09, wx - W * 0.3)
					var yt := maxf(0.1, yb - 0.08 - wr)
					var h := minf(0.5, wr)
					for i in 3:
						g.box(Vector3(0.065, 0.016, h * (1.0 - i * 0.24) * 2.0), Vector3(xl, 0.075 - i * 0.018, 0), GR)
					for zz in [-1.0, 1.0]:
						g.rod(Vector3(xl, 0.075, zz * h * 0.96), Vector3(xl, yt, zz * h * 0.9), 0.018, DK, 6)
					g.rod(Vector3(xl, -0.06, 0), Vector3(xl, 0.1, 0), 0.06, DK)
					var a := Vector3(xl, -0.03, f * 0.1)
					g.rod(a, Vector3(wx - W * 0.3, yb - 0.06 - wr, f * (-0.3 if front else 0.3)), 0.03, GR)
					g.rod(a, Vector3(lerpf(xl, wx - W * 0.3, 0.5), (yb - 0.09 - wr) * 0.5, f * (-0.1 if front else 0.2)), 0.042, SP)
				else:
					var piv: Vector2 = ARM_PIVOT.get(car_.type_id, Vector2(yb - 0.03, 0.44))
					g.rod(Vector3(o + 0.05, -0.02, 0), Vector3(maxf(wx - W * 0.33, o + 0.06), piv.x - wr, f * piv.y), 0.028, DK)
					g.coil(o + 0.07, f * 0.1, 0.0, top[ci], SP, DK, GR)
				g.k = ci * 2 + 1
				g.f = -1.0
				g.rod(Vector3(iw + 0.005, 0, 0), Vector3(iw + 0.075, 0, 0), r0 * 0.7, RT, 14)
				if not front and t.has("dual"):
					# Roues jumelées : le moyeu les relie, même pneu arraché.
					g.rod(Vector3(-float(t["dual"]) * 0.5, 0, 0), Vector3(iw + 0.01, 0, 0), r0 * 0.45, DK, 12)
			else:
				var u := minf(1.0, (L - iw) / 0.46)
				if q["drv"]:
					var a := o + 0.075 * u
					var b := a + 0.1 * u
					var d := L - 0.07 * u
					var c := d - 0.1 * u
					g.rod(Vector3(o - 0.03, 0, 0), Vector3(a, 0, 0), 0.068 * u, ST, 10)
					g.boot(a, b, 0.068 * u, 0.036, BK)
					g.rod(Vector3(b - 0.01, 0, 0), Vector3(c + 0.01, 0, 0), 0.028, ST, 10)
					g.boot(c, d, 0.036, 0.07 * u, BK)
					g.rod(Vector3(d, 0, 0), Vector3(L + 0.05, 0, 0), 0.075 * u, GR, 10)
				for zz in [-1.0, 1.0]:
					g.rod(Vector3(o, -0.1, 0), Vector3(L * 0.96, -0.055, zz * 0.17), 0.018, DK, 6)
				var zs: float = f * (-0.095 if front else 0.095)
				g.rod(Vector3(o - 0.01, -0.115, 0), Vector3(o - 0.01, 0.1, 0), 0.03, DK)
				g.coil(o + 0.045, zs, -0.03, top[ci], SP, DK, GR)
				g.rod(Vector3(o - 0.01, 0.02, 0), Vector3(o + 0.045, 0.02, zs), 0.028, DK, 6)
				if front:
					g.rod(Vector3(o, 0.03, f * -0.13), Vector3(L * 0.9, 0.03, f * -0.11), 0.011, ST, 6)
				g.k = ci * 2 + 1
				if not wheel_disc:
					g.f = -1.0
					g.rod(Vector3(iw + 0.004, 0, 0), Vector3(iw + 0.024, 0, 0), r0 * 0.84, ST, 18)
					g.box(Vector3(0.075, 0.1, 0.15), Vector3(iw + 0.02, r0 * 0.42, f * -r0 * 0.62), DK)
			# Moyeu nu, vu seulement quand la roue est partie (elle emporte le disque).
			g.k = ci * 2 + 1
			g.f = 1.0
			var hr := wr * (0.27 if solid else 0.21)
			g.rod(Vector3(-0.04, 0, 0), Vector3(iw + 0.02, 0, 0), hr * 0.62, GR, 12)
			g.rod(Vector3(-0.052, 0, 0), Vector3(-0.03, 0, 0), hr, ST, 16)
			for i in 5:
				var an := TAU * i / 5.0
				var v := Vector3(0.0, sin(an), cos(an)) * hr * 0.68
				g.rod(v + Vector3(-0.1, 0, 0), v + Vector3(-0.05, 0, 0), 0.011, ST, 5)
			ci += 1
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = g.p
	arr[Mesh.ARRAY_NORMAL] = g.n
	arr[Mesh.ARRAY_COLOR] = g.c
	arr[Mesh.ARRAY_TEX_UV2] = g.u
	var st := SurfaceTool.new()
	st.create_from_arrays(arr)
	st.index()
	arr = st.commit_to_arrays()
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], CarLod.levels(arr, arr[Mesh.ARRAY_TEX_UV2]))
	return {"mesh": m, "top": top}
