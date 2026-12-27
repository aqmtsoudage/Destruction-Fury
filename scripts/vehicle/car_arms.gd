class_name CarArms
extends MeshInstance3D
## Volant, mains et bras du pilote en vue cockpit (car_cockpit.gd) : mêmes lois et mêmes constantes que le jeu web
## (brLaw dans docs/index.html), lues dans assets/vehicles/cockpit/bras.json (tools/blender/mains.py).
##
## Affichage seulement : lit l'état de la voiture, n'y écrit rien. Calcul à pas fixe (1/240 s au plus), stable à toute cadence.
## Un seul maillage pour les deux bras (le bras gauche du kit et son miroir) et un squelette de 40 os écrit directement
## dans le RenderingServer ; ni nœud d'os, ni maillage reconstruit. Repère : l'œil du pilote, axes de la voiture.
##
## Chaque main est calculée comme une main gauche (x vers l'extérieur). psi : sa place autour du volant (0 = 9 h, + vers le
## haut) ; a : son point d'appui sur la jante (psi = a + angle du volant). m : 0 tient, 1 glisse, 2 lâche et reprend ; une seule
## main libre à la fois (_f). Volant : ressort amorti derrière car.steer (_x), plus l'écart dû à la route et aux chocs (_d).

const DATA := "res://assets/vehicles/cockpit/bras.json"
const BONES := 40
const G := PI / 180.0


## Constantes d'un type de volant (voiture, 4x4, camion).
class Kind:
	var lock: float
	var w: float
	var z: float
	var dw: float
	var dz: float
	var R: float
	var r: float
	var rz: float
	var piv := Vector2.ZERO
	var ci: float
	var si: float
	var ep := Vector3.ZERO
	var psi0 := PackedFloat64Array()
	var U: float
	var U2: float
	var UX: float
	var D: float
	var D2: float
	var cm: float
	var cd: float
	var tr: float
	var bl: float
	var br := PackedFloat64Array()
	var fi := PackedFloat64Array()
	var be := PackedFloat64Array()
	var co := PackedFloat64Array()
	var gr := PackedFloat64Array()     # 9 poses de prise (obliquité x roulis) : 25 angles puis la hauteur du poignet


## État d'une main.
class Hand:
	var a := 0.0
	var m := 0
	var g := 1.0
	var p := 0.0
	var a0 := 0.0
	var t := 0.0
	var sl := 0.0
	var op := 0.0
	var sp := 0.0
	var psi := 0.0
	var wa := 0.0
	var nx := 0.0
	var sh := Vector3.ZERO
	var el := Vector3.ZERO
	var wr := Vector3.ZERO
	var ax := Vector3.ZERO
	var gp := Vector3.ZERO


## Entrées lues sur la voiture à chaque image.
class Drive:
	var steer := 0.0
	var vf := 0.0
	var ax := 0.0
	var ay := 0.0
	var yv := 0.0
	var mud := 0.0
	var tr := 0.0
	var slip := 0.0
	var pull := 0.0
	var sy_l := 0.0
	var sy_r := 0.0
	var alive := true


static var _data := {}
static var _kinds := {}                      # "car", "x4", "truck" -> Kind
static var _nodes := PackedFloat64Array()    # places tabulées (degrés)
static var _reach := 0.0
static var _grip := 0.0
static var _open := PackedFloat64Array()     # pose ouverte
static var _lift := Vector2.ZERO
static var _twist := PackedFloat64Array()
static var _tau0 := 0.0
static var _au := 0.0
static var _af := 0.0
static var _obl := PackedFloat64Array()
static var _rol := PackedFloat64Array()
static var _ky := PackedFloat64Array()
static var _fb: Array[Basis] = []            # doigts : base, articulation, longueurs
static var _fp: Array[Vector3] = []
static var _fl := PackedFloat64Array()
static var _fi: Array[Transform3D] = []      # inverse de la pose de modelage
static var _meshes := {}                     # niveau de détail -> ArrayMesh des deux bras

var K: Kind
var lim := Vector2(0.4, 0.4)                 # écart maximal du coude vers l'extérieur, à gauche et à droite
var th := 0.0                                # angle du volant affiché (rad)
var hands: Array[Hand] = [Hand.new(), Hand.new()]
var drive := Drive.new()
var bones: Array[Transform3D] = []           # os affichés (gauche 0 à 19, droite 20 à 39), pour les bancs d'essai
var _x := 0.0
var _v := 0.0
var _d := 0.0
var _dv := 0.0
var _f := -1
var _pz := 0.0
var _tq := 1.0
var _held := false
var _xh := 0.0
var _t := 0.0
var _s := 0.0
var _e := 0.0
var _nh := 0
var _dy := 0.0
var _dead := 0.0
var _mi := 0.0
var _kw := Vector3.ZERO
var _vw := Vector3.ZERO
var _ke := Vector3.ZERO
var _ve := Vector3.ZERO
var _ks := Vector3.ZERO
var _vs := Vector3.ZERO
var _b := Vector3.ZERO
var _vb := Vector3.ZERO
var _ps := PackedFloat64Array()
var _fk: Array[Transform3D] = []
var _sk := RID()


# ================================================================ données et maillage

static func _pf(a: Array) -> PackedFloat64Array:
	var o := PackedFloat64Array()
	for v: float in a:
		o.append(v)
	return o


static func _load() -> void:
	if not _data.is_empty():
		return
	_data = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	var L: Dictionary = _data["lois"]
	_nodes = _pf(L["noeuds"])
	_reach = L["portee"]
	_grip = L["g"]
	for q: Array in L["ouvre"]:
		_open.append_array(_pf(q))
	_lift = Vector2(L["leve"][0], L["leve"][1])
	_twist = _pf(L["torsion"])
	_tau0 = L["tau0"]
	_au = _data["bras"]
	_af = _data["avant"]
	_obl = _pf(_data["obl"])
	_rol = _pf(_data["roulis"])
	_ky = _pf(_data["ky"])
	for q: Dictionary in _data["doigts"]:
		var b: Array = q["b"]
		_fb.append(Basis(Vector3(b[0], b[3], b[6]), Vector3(b[1], b[4], b[7]), Vector3(b[2], b[5], b[8])))
		_fp.append(Vector3(q["p"][0], q["p"][1], q["p"][2]))
		_fl.append_array(_pf(q["l"]))
	var rest := PackedFloat64Array()
	for q: Array in _data["repos"]:
		rest.append_array(_pf(q))
	var o: Array[Transform3D] = []
	o.resize(15)
	_fingers(rest, o)
	for x in o:
		_fi.append(x.affine_inverse())
	for n: String in ["car", "x4", "truck"]:
		var q: Dictionary = (L["car"] as Dictionary).duplicate()
		q.merge(L[n], true)
		var k := Kind.new()
		for p: String in ["lock", "w", "z", "dw", "dz", "R", "r", "rz", "tr"]:
			k.set(p, float(q[p]))
		for p: String in ["U", "U2", "UX", "D", "D2", "cm", "cd", "bl"]:
			k.set(p, float(q[p]) * G)
		k.piv = Vector2(q["piv"][0], q["piv"][1])
		k.ci = cos(float(q["inc"]) * G)
		k.si = sin(float(q["inc"]) * G)
		k.ep = Vector3(q["ep"][0], q["ep"][1], q["ep"][2])
		for v: float in q["psi0"]:
			k.psi0.append(v * G)
		for v: float in q["br"]:
			k.br.append(v * G)
		k.fi = _pf(q["fi"])
		k.be = _pf(q["be"])
		k.co = _pf(q["co"])
		for row: Array in _data["prise"]["truck" if n == "truck" else "car"]:
			for g: Dictionary in row:
				for a: Array in g["a"]:
					k.gr.append_array(_pf(a))
				k.gr.append(float(g["z"]))
		_kinds[n] = k


## Constantes d'un type de volant : angle de butée, pivot...
static func kind(n: String) -> Kind:
	_load()
	return _kinds[n]


## Couleurs sRVB du gant d'une famille : dos, paume et renforts, liseré (Low, sans texture).
static func tints(fam: String) -> Array:
	_load()
	return _data["teintes"][fam]


## Les deux bras en un seul maillage : le bras gauche du kit (surfaces ck_glove, ck_suit, ck_stripe) et son miroir.
static func arms_mesh(src: Mesh, key: String) -> ArrayMesh:
	if _meshes.has(key):
		return _meshes[key]
	var out := ArrayMesh.new()
	for s in src.get_surface_count():
		var a := src.surface_get_arrays(s)
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var N: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var T: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
		var B: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var I: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var n := V.size()
		var m := I.size()
		var flip := Vector3(-1.0, 1.0, 1.0)
		var v2 := V.duplicate()
		var n2 := N.duplicate()
		for i in n:
			v2[i] = V[i] * flip
			n2[i] = N[i] * flip
		var t2 := T.duplicate()
		for i in range(0, T.size(), 4):
			t2[i] = -T[i]
			t2[i + 3] = -T[i + 3]
		var b2 := B.duplicate()
		for i in B.size():
			b2[i] = B[i] + 20
		var i2 := PackedInt32Array()
		i2.resize(m)
		for i in range(0, m, 3):
			i2[i] = I[i] + n
			i2[i + 1] = I[i + 2] + n
			i2[i + 2] = I[i + 1] + n
		arr[Mesh.ARRAY_VERTEX] = V + v2
		arr[Mesh.ARRAY_NORMAL] = N + n2
		if not T.is_empty():
			arr[Mesh.ARRAY_TANGENT] = T + t2
		arr[Mesh.ARRAY_COLOR] = (a[Mesh.ARRAY_COLOR] as PackedColorArray) + (a[Mesh.ARRAY_COLOR] as PackedColorArray)
		arr[Mesh.ARRAY_TEX_UV] = (a[Mesh.ARRAY_TEX_UV] as PackedVector2Array) + (a[Mesh.ARRAY_TEX_UV] as PackedVector2Array)
		arr[Mesh.ARRAY_BONES] = B + b2
		arr[Mesh.ARRAY_WEIGHTS] = (a[Mesh.ARRAY_WEIGHTS] as PackedFloat32Array) + (a[Mesh.ARRAY_WEIGHTS] as PackedFloat32Array)
		arr[Mesh.ARRAY_INDEX] = I + i2
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var sm := src.surface_get_material(s)
		out.surface_set_material(s, sm)
	_meshes[key] = out
	return out


func _init(kind_name := "car") -> void:
	name = "bras"
	K = kind(kind_name)
	_ps.resize(25)
	_fk.resize(15)
	bones.resize(BONES)
	custom_aabb = AABB(Vector3(-0.8, -0.9, -0.6), Vector3(1.6, 1.2, 1.6))
	_sk = RenderingServer.skeleton_create()
	RenderingServer.skeleton_allocate_data(_sk, BONES)


func _ready() -> void:
	attach()


## MeshInstance3D détache tout squelette en entrant dans l'arbre : à refaire ensuite.
func attach() -> void:
	RenderingServer.instance_attach_skeleton(get_instance(), _sk)


func _notification(what: int) -> void:
	if what == NOTIFICATION_ENTER_TREE:
		attach.call_deferred()
	elif what == NOTIFICATION_PREDELETE and _sk.is_valid():
		RenderingServer.free_rid(_sk)


# ================================================================ loi (brLaw du jeu web)

static func _ss(t: float) -> float:
	t = clampf(t, 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


func _rd(k: float) -> float:
	var v := sin(_nh * 12.9898 + k * 78.233) * 43758.5453
	return (v - floorf(v)) * 2.0 - 1.0


static func _tab(T: PackedFloat64Array, p: float) -> float:
	var x := clampf((p / G - _nodes[0]) / 30.0, 0.0, _nodes.size() - 1.0001)
	var i := int(x)
	return T[i] + (T[i + 1] - T[i]) * _ss(x - i)


## Repères des 15 phalanges pour 25 angles (degrés) : écart, torsion, trois flexions par doigt.
static func _fingers(P: PackedFloat64Array, o: Array[Transform3D]) -> void:
	for k in 5:
		var r := _fb[k] * Basis(Vector3.UP, P[k * 5 + 1] * G) * Basis(Vector3.BACK, P[k * 5] * G)
		var q := _fp[k]
		var a := 0.0
		for j in 3:
			a += P[k * 5 + 2 + j] * G
			var c := cos(a)
			var n := -sin(a)
			var y := r.y * c + r.z * n
			o[k * 3 + j] = Transform3D(Basis(r.x, y, r.z * c - r.y * n), q)
			q += y * _fl[k * 3 + j]


func _gap(a: float, b: float) -> float:
	var d := a - b
	return d - roundf(d / TAU) * TAU


## Place libre la plus proche sur la jante, hors des branches.
func _avoid(a: float) -> float:
	for b in K.br:
		var d := _gap(a, b)
		if absf(d) < K.bl:
			return a + (K.bl if d >= 0.0 else -K.bl) - d
	return a


func _spoke(a: float) -> float:
	var m := 9.0
	for b in K.br:
		m = minf(m, absf(_gap(a, b)))
	return 1.0 - _ss((m / K.bl - 0.72) / 0.24)


func reset(steer: float) -> void:
	_x = steer * K.lock
	_v = 0.0
	_d = 0.0
	_dv = 0.0
	_f = -1
	_pz = 0.0
	_tq = 1.0
	_held = false
	_e = 0.0
	_dy = 0.0
	_dead = 0.0
	_mi = 0.0
	_kw = Vector3.ZERO
	_vw = Vector3.ZERO
	_ke = Vector3.ZERO
	_ve = Vector3.ZERO
	_ks = Vector3.ZERO
	_vs = Vector3.ZERO
	_b = Vector3.ZERO
	_vb = Vector3.ZERO
	for i in 2:
		var h := hands[i]
		var w := -_x if i else _x
		h.a = maxf(minf(K.psi0[i], K.U - w), K.D - w)
		h.m = 0
		h.g = 1.0
		h.p = 0.0
		h.sl = 0.0
		h.op = 0.0
		h.t = h.a
	th = _x


## Choc reçu par la caisse : direction (nx, nz) dans le repère de la voiture, variation de vitesse dv (m/s).
func hit(nx: float, nz: float, dv: float) -> void:
	_nh += 1
	var m := minf(dv, 9.0) * (1.0 + 0.18 * _rd(1.0))
	_vw += Vector3(-nx * m * 0.27, m * 0.05 * _rd(2.0), -nz * m * 0.27)
	_dv += (-nx * (0.55 + 0.2 * _rd(3.0)) + nz * 0.32 * (1.0 if _rd(4.0) > 0.0 else -1.0) * (1.0 + 0.3 * _rd(5.0))) * m
	_e = minf(1.2, _e + m * 0.16)


func step(dt: float) -> void:
	var d := minf(dt, 0.1)
	if d > 0.0:
		var n := maxi(1, ceili(d * 240.0 - 1e-3))
		for i in n:
			_sub(d / n)
	_pose(0)
	_pose(1)


func _sub(h: float) -> void:
	var I := drive
	_t += h
	var sp := absf(I.vf)
	var live := I.alive
	# Volant : ressort amorti derrière car.steer, puis écart dû à la route, à la boue, aux dérapages et aux chocs.
	if live:
		_v += (K.w * K.w * (I.steer * K.lock - _x) - 2.0 * K.z * K.w * _v) * h
		_dead = 0.0
	else:
		_v *= exp(-h * 9.0)
		_dead = minf(1.0, _dead + h * 1.4)
	var v := _v
	_x += v * h
	_s += minf(sp, 9.0) * h
	var go := clampf((sp - 1.5) / 5.0, 0.0, 1.0) if live else 0.0
	var s := _s
	var dy := I.sy_l - I.sy_r
	_dy += (dy - _dy) * minf(1.0, h * 7.0)
	var rg := 0.0022 + 0.016 * I.mud + 0.004 * I.tr
	var tk := 0.7 if K.lock > 2.0 else 1.0
	var t := go * (rg * (sin(s * 1.9) + 0.6 * sin(s * 3.7 + 1.3) + 0.35 * sin(s * 6.1 + 0.4)) + clampf((dy - _dy) * 1.5, -0.07, 0.07))
	t -= go * clampf(I.steer * 3.0, -1.0, 1.0) * minf(absf(I.slip), 7.0) * 0.011
	t += go * (I.pull * 0.075 + absf(I.pull) * 0.03 * sin(s * 3.03))
	_mi += ((go if absf(I.steer) < 0.06 and live else 0.0) - _mi) * minf(1.0, h * 2.5)
	t += _mi * 0.0085 * (sin(_t * 1.13) + 0.6 * sin(_t * 2.31 + 0.7) + 0.3 * sin(_t * 3.9 + 2.1))
	if not live:
		t = 0.0
	_dv += (K.dw * K.dw * (t * tk - _d) - 2.0 * K.dz * K.dw * _dv) * h
	_d += _dv * h
	if absf(_d) > 0.21:
		_d = clampf(_d, -0.21, 0.21)
		_dv *= 0.5
	# La jante, donc la main qui la tient, ne dépasse pas 2,85 m/s.
	th += clampf(_x + _d - th, -2.85 / K.R * h, 2.85 / K.R * h)
	# Effort : les doigts se crispent en braquant fort, en virage, dans la boue et aux chocs.
	var ef := minf(1.0, absf(v) * 0.05 + absf(I.ay) * 0.03 + I.mud * 0.35 + absf(I.slip) * 0.05 + absf(_dv) * 0.12) if live else 0.0
	_e += (ef - _e) * minf(1.0, h * (25.0 if ef > _e else 3.0))
	# Choc : jante, main, avant-bras, épaule, chacun entraîné par le précédent.
	_vw += (_kw * -1600.0 - _vw * 28.0) * h
	_kw += _vw * h
	_ve += ((_kw * 1.25 - _ke) * 676.0 - _ve * 21.0) * h
	_ke += _ve * h
	_vs += ((_ke * 1.2 - _ks) * 330.0 - _vs * 20.0) * h
	_ks += _vs * h
	# Buste : moitié du mouvement de la tête (accélérations), rebonds de la caisse.
	var q0 := Vector3(clampf(-I.ay * 0.0022, -0.03, 0.03), clampf(-I.yv * 0.012, -0.02, 0.02) - _dead * 0.02, clampf(-I.ax * 0.0018, -0.03, 0.03))
	_vb += ((q0 - _b) * 150.0 - _vb * 19.0) * h
	_b += _vb * h
	# Décisions.
	_tq = _tq + h if absf(v) < 0.8 else 0.0
	var slow := _tq > 0.12
	_pz -= h
	if not _held:
		if slow and absf(_x) > 0.70:
			_hold()
	elif absf(_x) < 0.52 or v * (1.0 if _x > 0.0 else -1.0) < -1.4:
		_held = false
	elif slow and absf(_x - _xh) > 0.35:
		_hold()
	for i in 2:
		var w := -_x if i else _x
		hands[i].nx = hands[i].t if _held else maxf(minf(K.psi0[i], K.U2 - w), K.D2 - w)
	if not live:
		_f = -1
		for q in hands:
			q.m = 0
			q.a -= h * 0.16 * (1.0 - _dead)
	elif _f < 0 and _pz <= 0.0:
		var b := -1
		var sc := 0.0
		for i in 2:
			var q := hands[i]
			var g := -1.0 if i else 1.0
			if hands[1 - i].g < 0.9:
				continue
			var p := q.a + g * _x
			var e := q.nx - q.a
			var u := maxf(p - K.U2, K.D2 - p)
			var c := 0.0
			if u > 0.01:
				c = 10.0 + u
			elif not _held and absf(e) > 0.01 and e * g * v < -0.3 * absf(e):
				c = 5.0 - minf(absf(e), 2.0)
			elif slow and absf(e) > 0.1:
				c = 1.5 if g * _x > 0.0 else 1.0
			if c > sc:
				sc = c
				b = i
		if b >= 0:
			_f = b
			var q := hands[b]
			q.p = 0.0
			q.a0 = q.a
			q.m = 1 if sc >= 2.0 else 2
	if _f >= 0:
		_free(h, v, slow)
	for q in hands:
		var tg := _grip + 0.07 * minf(1.0, _e * 1.4)
		if not live:
			tg = 0.35
		elif q.m == 1:
			tg = 0.4
		elif q.m == 2:
			tg = 0.0
		q.g += (tg - q.g) * (1.0 - exp(-h / (0.018 if tg > q.g else 0.030)))
		if absf(tg - q.g) < 0.002:
			q.g = tg
		q.sl += ((1.0 if q.m == 1 else 0.0) - q.sl) * (1.0 - exp(-h / 0.022))
		q.op += ((minf(1.0, 1.9 * sin(PI * minf(1.0, q.p * 1.08))) if q.m == 2 else 0.0) - q.op) * (1.0 - exp(-h / 0.018))
		q.sp += ((_spoke(q.a) if q.m else 0.0) - q.sp) * (1.0 - exp(-h / 0.02))


## Main libre : glisse le long de la jante, ou lâche et reprend plus loin.
func _free(h: float, v: float, slow: bool) -> void:
	var i := _f
	var g := -1.0 if i else 1.0
	var q := hands[i]
	var o := hands[1 - i]
	var w := g * _x
	var p := q.a + w
	var e := q.nx - q.a
	var a0 := q.a
	if q.m == 1:
		var k := 1.0 - exp(-h / 0.03)
		if p > K.U and not _held and e <= 0.0:
			q.a -= maxf(0.0, p - K.U) * k
		elif p < K.D:
			q.a += (K.D - p) * k
		else:
			var l := (absf(v) * q.sl if e * g * v < 0.0 else 0.0) * h + 0.9 * h
			q.a += clampf(e, -l, l)
		var p2 := q.a + w
		var e2 := q.nx - q.a
		var po := o.a - w
		var vo := -g * v
		if (po < K.D - 0.17 and vo < 0.0) or (po > K.UX and vo > 0.0):
			q.m = 0
			_f = -1
		elif slow and absf(e2) > 0.15:
			q.m = 2
			q.p = 0.0
			q.a0 = q.a
		elif (absf(v) < 0.8 and p2 <= K.U2 + 0.02 and p2 >= K.D2 - 0.02 and (absf(e2) < 0.004 or _held)) \
				or (absf(e2) < 0.004 and p2 < K.U - 0.02 and p2 > K.D + 0.02):
			q.m = 0
			_f = -1
	else:
		q.p += h / K.tr * (1.0 + minf(1.2, absf(v) * 0.3))
		if q.p >= 1.0:
			q.a = q.nx
			q.m = 0
			_f = -1
			_pz = 0.07
		else:
			q.a = q.a0 + (q.nx - q.a0) * _ss(q.p)
	# Main libre : 2,1 m/s au plus dans la voiture.
	var lv := 2.1 / K.R * h
	var r0 := g * v * h
	q.a = a0 + clampf(q.a - a0, minf(-lv, r0) - r0, maxf(lv, r0) - r0)
	if q.m == 0 and absf(q.a - q.nx) > 0.01 and absf(v) < 0.8 and _f < 0:
		q.m = 1
		_f = i


## Braquage tenu : où chaque main vient se poser, hors des branches.
func _hold() -> void:
	_held = true
	_xh = _x
	for i in 2:
		var q := hands[i]
		var w := -_x if i else _x
		var p := q.a + w
		var c := K.cm if w > 0.0 else K.cd
		q.t = q.a if absf(p - c) < 0.36 and _avoid(q.a) == q.a else _avoid(c - w)


## Chaîne épaule, coude, poignet, doigts d'une main : 20 matrices.
func _pose(i: int) -> void:
	var q := hands[i]
	var g := -1.0 if i else 1.0
	var psi := q.a + g * th
	q.psi = psi
	var f := _tab(K.fi, psi) + clampf(_kw.z * 170.0, -6.0, 6.0) - _b.z * 60.0
	var be := clampf(_tab(K.be, psi) + (1.5 if i else -1.0) + clampf(_kw.x * g * 190.0, -8.0, 8.0) + _mi * 0.8 * sin(_t * 0.7 + i * 2.1), 0.0, 32.0)
	f = clampf(f, -30.0, 30.0)
	# Pose de prise mêlée (obliquité x roulis).
	var bx := clampf((be - _obl[0]) / (_obl[1] - _obl[0]), 0.0, 1.99999)
	var bi := int(bx)
	var bt := bx - bi
	var fx := clampf((f - _rol[0]) / (_rol[1] - _rol[0]), 0.0, 1.99999)
	var fi := int(fx)
	var ft := fx - fi
	var w0 := (1.0 - bt) * (1.0 - ft)
	var w1 := (1.0 - bt) * ft
	var w2 := bt * (1.0 - ft)
	var w3 := bt * ft
	var o0 := (bi * 3 + fi) * 26
	var gr := K.gr
	var zp := gr[o0 + 25] * w0 + gr[o0 + 51] * w1 + gr[o0 + 103] * w2 + gr[o0 + 129] * w3
	var ky := _ky[bi] * (1.0 - bt) + _ky[bi + 1] * bt
	var lo := 1.0 - q.g
	var op := q.op
	var sl := q.sl * (1.0 - op)
	var sn := q.sp * (1.0 - op)
	var st := minf(1.0, lo * (1.1 if lo > 0.12 else 0.3) + sl * 0.25 + sn * 0.4) * 0.5
	for k in 5:
		var wv := lo * 1.6 * sin(_t * (0.8 + 0.13 * k) + k * 1.9 + i * 2.6) * _mi if k < 4 else 0.0
		for j in 5:
			var n := k * 5 + j
			var x := gr[o0 + n] * w0 + gr[o0 + 26 + n] * w1 + gr[o0 + 78 + n] * w2 + gr[o0 + 104 + n] * w3
			if k < 4:
				if j == 2:
					x += -lo * (9.0 + k) + wv - sl * 4.0
				elif j == 3:
					x = (x - lo * 26.0) * (1.0 - 0.18 * sl)
				elif j == 4:
					x = (x - lo * 22.0) * (1.0 - 0.35 * sl)
				if sn > 0.0 and j > 1:
					x += ((30.0 if j == 2 else (24.0 if j == 3 else 6.0)) - x) * sn
			else:
				x += (_open[n] - x) * st
			_ps[n] = x + (_open[n] - x) * op
	# Repère de la main sur la jante, dans le plan du volant puis dans la voiture.
	var cp := cos(psi)
	var sp := sin(psi)
	var cf := cos(f * G)
	var sf := sin(f * G)
	var cb := cos(be * G)
	var sb := sin(be * G)
	var N := Vector3(cp * cf, sp * cf, sf)
	var u := Vector3(-cp * sf, -sp * sf, cf)
	var t := Vector3(-sp, cp, 0.0)
	var X := t * cb - u * sb
	var Y := u * cb + t * sb
	var hs := Vector2(K.r * cf, K.rz * sf).length() + zp + op * _lift.x
	var p := Vector3(cp * K.R, sp * K.R, 0.0) + N * hs - Y * ky - Vector3(0.0, 0.0, op * _lift.y)
	var M := Transform3D(Basis(_tilt(X), _tilt(Y), _tilt(N)), _tilt(p) + Vector3(0.0, K.piv.x, K.piv.y))
	# Épaule : assise, buste et choc ; elle avance (7 cm au plus) si le bras ne suffit pas, l'avant-bras et le bras gardent
	# leur longueur.
	var s := K.ep + Vector3((_b.x + _ks.x * 0.8) * g, _b.y + _ks.y * 0.8, _b.z + _ks.z * 0.8)
	var d := M.origin - s
	var l := d.length()
	if l > _reach - 0.03:
		var n := _reach if l > _reach + 0.03 else _reach - (_reach + 0.03 - l) * (_reach + 0.03 - l) / 0.12
		s += d * ((l - n) / l)
		l = n
		d = M.origin - s
	d /= l
	var a := (_au * _au - _af * _af + l * l) / (2.0 * l)
	var hh := sqrt(maxf(_au * _au - a * a, 0.0))
	var en := Vector2(d.z, d.x).length()
	var e1 := Vector3(-d.z / en, 0.0, d.x / en)
	var e2 := Vector3(-e1.z * d.y, e1.z * d.x - e1.x * d.z, e1.x * d.y)
	var qe := _tab(K.co, psi) * G + clampf(_ke.x * g * 4.5 + _ke.z * 3.0 + _b.x * g * 3.5 + _ke.y * 3.0, -0.35, 0.35) - _dead * 0.12
	var lm := lim[i]
	var el := s
	for n in 7:
		el = s + d * a - (e2 * cos(qe) + e1 * sin(qe)) * hh
		if el.x <= lm:
			break
		qe -= 0.14
	var y := (M.origin - el) / _af
	var v := (el - s) / _au
	var hx := v.cross(y).normalized()
	# Torsion de la main autour de l'avant-bras, répartie sur trois os.
	var zx := hx.cross(y)
	var ta := atan2(-M.basis.x.dot(zx), M.basis.x.dot(hx)) - _tau0
	ta -= roundf(ta / TAU) * TAU
	var wx := hx.cross(v)
	var ct := cos(_tau0)
	var sn0 := sin(_tau0)
	var h0 := hx * ct - wx * sn0
	_put(i, 0, Transform3D(Basis(h0, v, h0.cross(v)), el + v * _af))
	for n in 3:
		var tw := _tau0 + ta * _twist[n]
		h0 = hx * cos(tw) - zx * sin(tw)
		_put(i, n + 1, Transform3D(Basis(h0, y, h0.cross(y)), M.origin))
	_put(i, 4, M)
	_fingers(_ps, _fk)
	for n in 15:
		_put(i, 5 + n, M * (_fk[n] * _fi[n]))
	q.wa = acos(clampf(y.dot(M.basis.y), -1.0, 1.0))
	var mg := Vector3(g, 1.0, 1.0)
	q.sh = s * mg
	q.el = el * mg
	q.wr = M.origin * mg
	q.ax = M.basis.y * mg
	q.gp = (_tilt(Vector3(cp * K.R + op * N.x * _lift.x, sp * K.R + op * N.y * _lift.x, -op * _lift.y)) + Vector3(0.0, K.piv.x, K.piv.y)) * mg


func _tilt(p: Vector3) -> Vector3:
	return Vector3(p.x, p.y * K.ci - p.z * K.si, p.y * K.si + p.z * K.ci)


## Écrit un os ; main droite : miroir (son maillage est déjà le miroir du gauche).
func _put(i: int, n: int, x: Transform3D) -> void:
	if i:
		var b := x.basis
		x = Transform3D(Basis(Vector3(b.x.x, -b.x.y, -b.x.z), Vector3(-b.y.x, b.y.y, b.y.z), Vector3(-b.z.x, b.z.y, b.z.z)), x.origin * Vector3(-1.0, 1.0, 1.0))
	bones[i * 20 + n] = x
	RenderingServer.skeleton_bone_set_transform(_sk, i * 20 + n, x)
