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
## haut) ; a : son point d'appui sur la jante (psi = a + angle du volant). m : 0 tient, 1 glisse, 2 lâche et reprend, 3 au
## levier ; une seule main libre à la fois (_f). Volant : ressort amorti derrière car.steer (_x), plus l'écart dû à la route et
## aux chocs (_d).
##
## Geste humain : une main libre suit une trajectoire à secousse minimale, corrigée en route (Hoff et Arbib :
## j = 60 e/D³ - 36 v/D² - 9 a/D) ; épaule et coude suivent avec leur inertie. Levier (lever) : u va de 0 (jante) à 1 (pommeau),
## gl serre le pommeau, le levier ne bouge (gk) que tenu.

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
	var co := PackedFloat64Array()       # degrés
	var gr := PackedFloat64Array()     # 9 poses de prise (obliquité x roulis) : 25 angles puis la hauteur du poignet


## État d'une main.
class Hand:
	var a := 0.0
	var m := 0
	var g := 1.0
	var p := 0.0
	var a0 := 0.0
	var m1 := 0                          # m au pas précédent
	var va := 0.0                        # vitesse et accélération de a
	var aa := 0.0
	var t := 0.0
	var sl := 0.0
	var op := 0.0
	var vp := 0.0
	var sp := 0.0
	var psi := 0.0
	var wa := 0.0
	var ta := 0.0
	var mc := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])      # manche : dose des correctifs (coude tendu, plié, torsion vers le pouce, vers la paume)
	var nx := 0.0
	var u := 0.0                         # jante (0) à pommeau (1), vitesse, accélération, durée restante
	var vu := 0.0
	var au := 0.0
	var D := 0.0
	var gl := 0.0                        # pommeau serré
	var vg := 0.0
	var rl := 0.0                        # reprise d'appui des doigts
	var qe := 0.0                        # angle du coude autour de l'axe épaule-poignet
	var ve := 0.0
	var so := Vector3.ZERO               # épaule : écart à l'assise
	var vo := Vector3.ZERO
	var sh := Vector3.ZERO
	var el := Vector3.ZERO
	var wr := Vector3.ZERO
	var ax := Vector3.ZERO
	var gp := Vector3.ZERO


## Levier de vitesses vu de la main qui s'en sert (x vers l'extérieur de cette main).
class Lever:
	var i := 1                           # main du côté du levier : 0 gauche, 1 droite
	var k := Vector3.ZERO                # pommeau au repos, repère de l'œil
	var n := 5                           # rapports avant
	var F := Basis.IDENTITY              # main posée sur le pommeau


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
	var gear := 1
	var up := 0.0                        # régime rapporté aux seuils de la boîte : monte à 1, rétrograde sous 1
	var dn := 0.0
	var thr := 0.0


static var _data := {}
static var _sleeve := PackedFloat64Array()         # doses des correctifs : coude habituel, course tendu, course plié, torsion (degrés), maximum
static var _kinds := {}                      # "car", "x4", "fourgon", "truck" -> Kind
static var _nodes := PackedFloat64Array()    # places tabulées (degrés)
static var _reach := 0.0
static var _grip := 0.0
static var _tight := 0.0                     # bras tendu : l'épaule s'avance
static var _slide := 0.0                     # main qui glisse : durée, avance sur la butée, relève, prise, accélération
static var _lead := 0.0
static var _relay := 0.0
static var _rim := 0.0
static var _close := 0.0
static var _force := 0.0
static var _stop := 0.0                      # au-delà de la portée d'une main, la jante attend
static var _body := {}
static var _lv := {}                         # lois du levier
static var _lva := PackedFloat64Array()      # doigts sur le pommeau, paume
static var _lvc := Vector3.ZERO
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
var lever: Lever = null
var gk := Vector2.ZERO                       # déplacement du pommeau dans la grille (vers l'extérieur de la main, vers l'avant)
var _vr := 0.0
var _gs := 1                                 # rapport montré, rapport vu, temps depuis le changement
var _gi := 1
var _gt := 9.0
var _ur := 0.0                               # pentes de drive.up et drive.dn, valeurs précédentes
var _dr := 0.0
var _u0 := -1.0
var _d0 := 0.0
var _tg := 0.0
var _dl := 0.0
var _mv := -1.0
var _hur := 1.0
var _ga := Vector2.ZERO
var _gb := Vector2.ZERO
var _gn := 1
var _li := 0.0
var _at := 0.0
var _ng := 0
var _br := 0.0
var _rg := 3.0
var _rk := 0
var _nr := 0
var _rand := 0.4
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
var _shapes := false                 # maillage à correctifs (tous sauf Low)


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
	_sleeve = _pf(L["manche"])
	_reach = L["portee"]
	_grip = L["g"]
	for q: Array in L["ouvre"]:
		_open.append_array(_pf(q))
	_slide = L["glisse"]
	_lead = L["devance"]
	_relay = L["releve"]
	_rim = L["jante"]
	_close = L["prise"]
	_force = L["force"]
	_stop = L["bute"]
	_body = L["corps"]
	_tight = _body["tendu"]
	_lv = L["levier"]
	for q: Array in _data["levier"]["a"]:
		_lva.append_array(_pf(q))
	var lc: Array = _data["levier"]["c"]
	_lvc = Vector3(lc[0], lc[1], lc[2])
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
	for n: String in ["car", "x4", "fourgon", "truck"]:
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


## Les deux bras en un seul maillage : le bras gauche du kit (surfaces ck_glove, ck_suit) et son miroir. Les quatre formes de la
## manche (tools/blender/manches.py) sont doublées : 0 à 3 pour le bras gauche, 4 à 7 pour le droit.
static func arms_mesh(src: Mesh, key: String) -> ArrayMesh:
	if _meshes.has(key):
		return _meshes[key]
	var out := ArrayMesh.new()
	var shapes := (src as ArrayMesh).get_blend_shape_count()
	out.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
	for i in shapes * 2:
		out.add_blend_shape(String((src as ArrayMesh).get_blend_shape_name(i % shapes)) + ("_d" if i >= shapes else "_g"))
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
		var bl: Array[Array] = []
		var sb := src.surface_get_blend_shape_arrays(s)
		for k in shapes * 2:
			var sh: Array = sb[k % shapes]
			var right := k >= shapes
			var bv: PackedVector3Array = sh[Mesh.ARRAY_VERTEX]
			var bn: PackedVector3Array = sh[Mesh.ARRAY_NORMAL]
			var mv := bv.duplicate()
			var mn := bn.duplicate()
			if right:
				for i in n:
					mv[i] = bv[i] * flip
					mn[i] = bn[i] * flip
			var one := []
			one.resize(3)
			one[Mesh.ARRAY_VERTEX] = V + mv if right else bv + v2
			one[Mesh.ARRAY_NORMAL] = N + mn if right else bn + n2
			if not T.is_empty():
				one[Mesh.ARRAY_TANGENT] = T + t2
			bl.append(one)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, bl)
		var sm := src.surface_get_material(s)
		out.surface_set_material(s, sm)
	_meshes[key] = out
	return out


## Place la plus basse des mains sur la jante (rad). Volant à méplat : elles s'arrêtent avant le coin (car_cockpit.gd, _build_hab).
var low := -9.0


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
	_shapes = mesh != null and (mesh as ArrayMesh).get_blend_shape_count() == 8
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


## Secousse minimale de 0 à 1.
static func _mj(t: float) -> float:
	t = clampf(t, 0.0, 1.0)
	return t * t * t * (10.0 - 15.0 * t + 6.0 * t * t)


static func _fr(v: float) -> float:
	return v - floorf(v)


## Un pas d'une trajectoire à secousse minimale vers T, qu'il reste D secondes pour atteindre (accélération bornée à A).
static func _ha(q: Hand, T: float, D: float, h: float, A: float) -> void:
	q.aa = clampf(q.aa + (60.0 * (T - q.a) / (D * D * D) - 36.0 * q.va / (D * D) - 9.0 * q.aa / D) * h, -A, A)
	q.va += q.aa * h
	q.a += q.va * h


## Place habituelle du pommeau d'un type de volant (x vers la main du levier, repère de l'œil).
static func lever_rest(n: String) -> Vector3:
	_load()
	return Vector3(_lv[n][0], _lv[n][1], _lv[n][2])


## Levier du véhicule : main qui s'en sert, pommeau au repos (x vers l'extérieur de cette main), rapports avant.
## La main plonge plus vers un levier bas.
func set_lever(i: int, k: Vector3, n: int) -> void:
	lever = Lever.new()
	lever.i = i
	lever.k = k
	lever.n = n
	var o: Array = _lv["main"]
	var a := float(o[0]) * G
	var b := (float(o[1]) + clampf((atan2(k.y + 0.25, k.z + 0.04) / G - float(o[3])) * 0.85, -28.0, 12.0)) * G
	var c := float(o[2]) * G
	var y := Vector3(sin(a) * cos(b), sin(b), cos(a) * cos(b))
	var x := Vector3(-y.z, 0.0, y.x).normalized()
	var z := x.cross(y)
	lever.F = Basis(x * cos(c) - z * sin(c), y, z * cos(c) + x * sin(c))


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


func reset(steer: float, gear := 1) -> void:
	_gs = gear if gear else 1
	_gi = _gs
	_gt = 9.0
	_ur = 0.0
	_dr = 0.0
	_u0 = -1.0
	_tg = 0.0
	_dl = 0.0
	_li = 0.0
	_mv = -1.0
	_rg = 3.0
	_vr = 0.0
	if lever:
		gk = _slot(_gs)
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
		h.a = maxf(maxf(minf(K.psi0[i], K.U - w), K.D - w), low)
		h.m = 0
		h.m1 = 0
		h.g = 1.0
		for n: String in ["p", "sl", "op", "va", "aa", "u", "vu", "au", "gl", "vg", "vp", "rl", "ve"]:
			h.set(n, 0.0)
		h.t = h.a
		h.qe = _tab(K.co, h.a + w) * G
		h.so = Vector3.ZERO
		h.vo = Vector3.ZERO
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
	if lever and dt > 0.0:
		if drive.gear == _gi and _u0 >= 0.0:
			var k := 1.0 - exp(-dt / 0.09)
			_ur += (clampf((drive.up - _u0) / dt, -3.0, 3.0) - _ur) * k
			_dr += (clampf((drive.dn - _d0) / dt, -6.0, 6.0) - _dr) * k
		else:
			_ur = 0.0
			_dr = 0.0
		_u0 = drive.up
		_d0 = drive.dn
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
	var want := I.steer * K.lock
	var vw := v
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
	# La jante, donc la main qui la tient, ne dépasse pas 2,85 m/s. Une main qui tient garde le volant à sa portée : la jante
	# attend que l'autre reprenne, le bras ne se tord pas. Rattrapage sans à-coup : elle accélère et ralentit, elle ne saute pas.
	var one := _f >= 0 and hands[_f].m == 3
	var vl := (clampf(3.2 - 0.42 * absf(hands[_f].vu), 0.9, 2.1) if one else 2.85) / K.R
	var lm := 0.05 if one else _stop
	var tt := _x + _d
	for i in 2:
		if hands[i].m == 0:
			var gq := -1.0 if i else 1.0
			var la := (K.D - lm - hands[i].a) * gq
			var lb := (K.UX + lm - hands[i].a) * gq
			tt = clampf(tt, minf(la, lb), maxf(la, lb))
	var free := tt == _x + _d
	var er := tt - th
	var ca := _rim / K.R
	var cm := sqrt(2.0 * ca * absf(er))
	var wr := clampf((_v + _dv if free else 0.0) + clampf(er / h, -cm, cm), -vl, vl)
	_vr += clampf(wr - _vr, -4.0 * ca * h, 4.0 * ca * h)
	th += _vr * h
	if live and not free:                    # volant retenu : il repart d'où il est, la main se replace vers l'avant du braquage
		_x = tt - _d
		_v = _vr
		v = _vr
		vw = clampf((want - _x) * 8.0, -12.0, 12.0)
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
	var slow := _tq > 0.12 and absf(want - _x) < 0.35
	_pz -= h
	if not _held:
		if slow and absf(_x) > 0.70:
			_hold()
	elif absf(_x) < 0.52 or v * (1.0 if _x > 0.0 else -1.0) < -1.4:
		_held = false
	elif slow and absf(_x - _xh) > 0.35:
		_hold()
	for i in 2:
		var w := (-1.0 if i else 1.0) * (_x + vw * _lead)
		hands[i].nx = hands[i].t if _held else maxf(maxf(minf(K.psi0[i], K.U2 - w), K.D2 - w), low)
	if lever:
		_box(h, live)
	if not live:
		if not (_f >= 0 and hands[_f].m == 3):
			_f = -1
		for q in hands:
			if q.m < 3:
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
	if _f >= 0 and hands[_f].m < 3:
		_free(h, v, slow)
	# Souffle, reprise d'appui des doigts en ligne droite (une main puis l'autre).
	_br += h * (1.55 + 1.3 * _e)
	if _mi > 0.75 and _f < 0:
		_rg -= h
	if _rg <= 0.0 and _f < 0:
		_rg = 4.5 + 3.5 * _rand
		_rk = 1 - _rk
		hands[_rk].rl = 1.0
		_nr += 1
		_rand = _fr(sin(_nr * 12.9898) * 43758.5453)
	for i in 2:
		var q := hands[i]
		if q.m == 0 and q.m1 == 0:           # la prise se referme en épousant la vitesse de la jante
			q.aa = 0.0
			q.va *= exp(-h / _close)
			if absf(q.va) < 0.01:
				q.va = 0.0
			var gv := (-1.0 if i else 1.0) * _vr
			q.a += (clampf(q.va + gv, -2.85 / K.R, 2.85 / K.R) - gv) * h
		q.m1 = q.m
		if q.rl > 0.0:
			q.rl = maxf(0.0, q.rl - h / 0.9)
		_limb(i, h)
		var tg := 0.0
		if not live:
			tg = 0.35
		elif q.m == 0 or q.m == 3 and _tg == 0.0 and q.u < 0.10:
			tg = _grip + 0.07 * minf(1.0, _e * 1.4) - 0.42 * sin(PI * _mj(q.rl))
		elif q.m == 1:
			tg = 0.4
		q.g += (tg - q.g) * (1.0 - exp(-h / (0.018 if tg > q.g else 0.030)))
		if absf(tg - q.g) < 0.002:
			q.g = tg
		q.sl += ((1.0 if q.m == 1 else 0.0) - q.sl) * (1.0 - exp(-h / 0.022))
		var wo := 46.0 if q.m == 3 else 70.0
		var op := 0.0
		if q.m == 2:
			op = minf(1.0, 1.9 * sin(PI * minf(1.0, q.p * 1.08)))
		elif q.m == 3 and (_tg > 0.0 or q.u > 0.16):
			op = 1.0
		q.vp += (wo * wo * (op - q.op) - 1.9 * wo * q.vp) * h
		q.op += q.vp * h
		q.sp += ((_spoke(q.a) if q.m else 0.0) - q.sp) * (1.0 - exp(-h / 0.02))


## Main libre : glisse le long de la jante, ou lâche et reprend plus loin.
func _free(h: float, v: float, slow: bool) -> void:
	var i := _f
	var g := -1.0 if i else 1.0
	var q := hands[i]
	var o := hands[1 - i]
	var w := g * _x
	var a0 := q.a
	q.m1 = 1
	if q.m == 1:
		_ha(q, q.nx, maxf(_slide, sqrt(5.8 * absf(q.nx - q.a) * K.R / 95.0)), h, _force / K.R)
		var p2 := q.a + w
		var e2 := q.nx - q.a
		var vo := -g * v
		var po := o.a - w + vo * _relay
		if (po < K.D - 0.17 and vo < 0.0) or (po > K.UX and vo > 0.0):
			q.m = 0
			_f = -1
		elif slow and absf(e2) > 0.15:
			q.m = 2
			q.p = 0.0
			q.a0 = q.a
		elif absf(q.va) < 0.35 and ((absf(v) < 0.8 and p2 <= K.U2 + 0.02 and p2 >= K.D2 - 0.02 and (absf(e2) < 0.006 or _held)) \
				or (absf(e2) < 0.006 and p2 < K.U - 0.02 and p2 > K.D + 0.02)):
			q.m = 0
			_f = -1
	else:
		var f := 1.0 + minf(1.2, absf(v) * 0.3)
		q.p += h / K.tr * f
		_ha(q, q.nx, maxf(0.06, K.tr / f * (1.0 - q.p)), h, _force / K.R)
		if q.p >= 1.0 and absf(q.a - q.nx) < 0.012:
			q.m = 0
			_f = -1
			_pz = 0.07
	_bridle(q, a0, 2.1, g, h, 1.0 - 0.15 * (1.0 - q.g) if q.m == 2 else 1.0)
	if q.m == 0 and absf(q.a - q.nx) > 0.01 and absf(v) < 0.8 and _f < 0:
		q.m = 1
		_f = i


## Main libre : vm m/s au plus dans la voiture, sauf ce que la jante l'emmène ; ouverte (f < 1), elle traîne un peu.
func _bridle(q: Hand, a0: float, vm: float, g: float, h: float, f := 1.0) -> void:
	var lv := vm / K.R * h
	var r0 := g * _vr * h
	var d := clampf(q.a - a0, minf(-lv, r0 * f) - r0, maxf(lv, r0 * f) - r0)
	if d != q.a - a0:
		q.a = a0 + d
		q.va = d / h
		q.aa = 0.0


## Coude et épaule d'une main : visées selon sa place, suivies avec inertie.
func _limb(i: int, h: float) -> void:
	var q := hands[i]
	var g := -1.0 if i else 1.0
	var psi := q.a + g * th
	var u := q.u
	var up := _ss((psi / G - 10.0) / 85.0) * (1.0 - u)
	var l := (q.wr * Vector3(g, 1.0, 1.0) - K.ep - q.so).length()
	var wc: float = _body["wc"]
	var we: float = _body["we"]
	var e := (_tab(K.co, psi + g * _vr * 0.03) * (1.0 - u) + float(_lv["co"]) * u) * G \
			+ clampf((_ke.x * g * 4.5 + _ke.z * 3.0) + _b.x * g * 3.5 + _ke.y * 3.0, -0.35, 0.35) - _dead * 0.12 + 0.0035 * sin(_br + i)
	q.ve += (wc * wc * (e - q.qe) - 2.0 * float(_body["zc"]) * wc * q.ve) * h
	q.qe += q.ve * h
	var s: Array = _lv["epaule"]
	var air: float = _body["souffle"]
	var t := Vector3(-0.008 * up + float(s[0]) * u,
			float(_body["leve"]) * up + float(s[1]) * u + air * (1.0 + 0.6 * _e) * sin(_br + i * 0.35),
			float(_body["pivot"]) * _x / K.lock * g * (1.0 - u) + float(s[2]) * u + clampf((l - _tight) / 0.06, 0.0, 1.0) * 0.018 + air * 0.5 * sin(_br))
	q.vo += ((t - q.so) * we * we - q.vo * 2.0 * float(_body["ze"]) * we) * h
	q.so += q.vo * h


## Grille du levier : place du rapport n. En H jusqu'à six rapports, séquentiel au-delà, deux crans sans boîte.
func _slot(n: int) -> Vector2:
	var d := 1.0 if lever.i else -1.0
	var gx: float = _lv["grille"][0]
	var gz: float = _lv["grille"][1]
	if lever.n == 1:
		return Vector2(0.0, gz * 0.6 if n < 0 else -gz * 0.6)
	if lever.n >= 7:
		return Vector2.ZERO
	var r := n - 1 if n > 0 else (-2 if lever.n == 6 else lever.n)
	return Vector2(((r >> 1) - 1) * gx * d, -gz if r & 1 else gz)


## Chemin (m) du pommeau à la place psi de la jante : un trajet plus long prend plus de temps.
func _way(psi: float) -> float:
	var s := sin(psi) * K.R
	return (Vector3(cos(psi) * K.R, K.piv.x + s * K.ci, K.piv.y + s * K.si) - lever.k - Vector3(gk.x, 0.0, gk.y)).length()


## Passage de vitesse : la main du côté du levier part un peu avant le changement s'il se voit venir au régime, sinon dès qu'il a
## lieu ; l'autre tient le volant. Affichage seulement : la boîte de la voiture n'attend pas la main.
func _box(h: float, live: bool) -> void:
	var I := drive
	var i := lever.i
	var q := hands[i]
	var o := hands[1 - i]
	var go := 1.0 if i else -1.0
	_gt += h
	if I.gear != _gi:
		_gi = I.gear
		_gt = 0.0
	var lag := I.gear != _gs
	var tu := maxf(0.0, 1.0 - I.up) / _ur if I.thr > 0.3 and I.gear > 0 and I.gear < lever.n and _ur > 0.02 else 9.0
	var td := maxf(0.0, I.dn - 1.0) / -_dr if I.gear > 1 and _dr < -0.02 else 9.0
	var soon := minf(tu, td)
	var pw := o.a + go * _x
	var pr := pw + go * (I.steer * K.lock - _x)
	var far := pr > K.UX - 0.12 or pr < K.D + 0.05
	if q.m != 3:
		if live and _f < 0 and _pz <= 0.0 and q.g >= 0.9 and o.g >= 0.9 and (lag and _gt < float(_lv["retard"]) or soon < float(_lv["avance"])) \
				and not far and absf(_v) < 5.0 and pw < K.UX - 0.35 and pw > K.D + 0.3:
			_f = i
			q.m = 3
			_tg = 1.0
			_ng += 1
			q.D = maxf(float(_lv["aller"]) * (1.0 + 0.08 * (_fr(sin(_ng * 78.233) * 43758.5453) * 2.0 - 1.0)), 0.63 * _way(q.a - go * _x))
			_dl = 0.05
			_li = 0.0
			_mv = -1.0
			_hur = 1.0
			q.rl = 0.0
		return
	var on := q.u > 0.985 and q.gl > 0.8
	if _mv < 0.0:
		if _tg > 0.0 and on and lag:
			_mv = 0.0
			_hur = 1.0
			_gn = I.gear
			_ga = gk
			_gb = _slot(_gn)
		elif _tg > 0.0 and live:
			if on:
				_li += h
			if far and (not lag or q.u < 0.93) or on and not lag and _li > (1.4 if soon < 0.9 else float(_lv["pause"])):
				_tg = 0.0
				_dl = 0.045 if on else 0.0
				q.D = maxf(_lv["vite"] if far else _lv["retour"], 0.63 * _way(q.nx - go * _x))
	else:
		if far:
			_hur = 1.6
		var side := _ga.x != _gb.x
		_mv += h * _hur / (float(_lv["passe"]) * (1.25 if side else 1.0))
		var t := _mv
		if lever.n > 6:
			gk.y = (-1.0 if _gn > _gs else 1.0) * float(_lv["grille"][1]) * (_mj(t / 0.42) if t < 0.42 else 1.0 - _mj((t - 0.42) / 0.58))
		elif side:
			gk.x = _ga.x + (_gb.x - _ga.x) * _mj((t - 0.25) / 0.5)
			gk.y = _ga.y * (1.0 - _mj(t / 0.46)) if t < 0.5 else _gb.y * _mj((t - 0.54) / 0.46)
		else:
			gk.y = _ga.y + (_gb.y - _ga.y) * (0.65 * _mj(t) + 0.35 * (0.5 * _mj(t * 2.0) if t < 0.5 else 0.5 + 0.5 * _mj(t * 2.0 - 1.0)))
		if t >= 1.0:
			_mv = -1.0
			_gs = _gn
			_li = 0.0
			gk = _gb
	if not live:
		_tg = 1.0 if q.u > 0.5 else 0.0
	if _dl > 0.0:
		_dl -= h
	else:
		q.D = maxf(maxf(0.04, q.D - h), 0.0 if _tg > 0.0 else 0.6 * q.u * _way(q.a - go * th))
		var D := q.D
		q.au += (60.0 * (_tg - q.u) / (D * D * D) - 36.0 * q.vu / (D * D) - 9.0 * q.au / D) * h
		q.vu += q.au * h
		q.u += q.vu * h
	q.vg += (3000.0 * (((1.0 if live else 0.5) if _tg > 0.0 and q.u > 0.90 else 0.0) - q.gl) - 104.0 * q.vg) * h
	q.gl += q.vg * h
	# Place visée sur la jante, figée en fin de retour : la main se pose à la vitesse de la jante.
	if _tg > 0.0 or q.u > 0.35:
		_at = q.nx
	var a0 := q.a
	_ha(q, _at, 0.13, h, _force / K.R)
	_bridle(q, a0, clampf(3.2 - 0.42 * absf(q.vu), 0.9, 2.1), -go, h)
	if _tg == 0.0 and q.u < 0.004 and absf(q.vu) < 0.2:
		q.u = 0.0
		q.vu = 0.0
		q.au = 0.0
		q.m = 0
		_f = -1
		_pz = 0.02


## Braquage tenu : où chaque main vient se poser, hors des branches.
func _hold() -> void:
	_held = true
	_xh = _x
	for i in 2:
		var q := hands[i]
		var w := -_x if i else _x
		var p := q.a + w
		var c := K.cm if w > 0.0 else K.cd
		q.t = q.a if absf(p - c) < 0.36 and _avoid(q.a) == q.a and q.a >= low else maxf(_avoid(c - w), low)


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
	if q.m == 3:
		var us := _ss(q.u)
		var uc := 0.45 + 0.55 * q.gl
		for n in 25:
			_ps[n] += ((_lva[n] * uc if n % 5 > 1 else _lva[n]) - _ps[n]) * us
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
	if q.m == 3:
		# Pommeau tenu, main au-dessus tant qu'elle n'est pas serrée ; entre les deux, un arc vers le pilote.
		var F := lever.F
		var uv := q.u
		var e := 1.0 - q.gl
		var up: Array = _lv["pose"]
		var arc: Array = _lv["arc"]
		var at := lever.k + Vector3(gk.x, 0.0, gk.y) - F * (_lvc + Vector3(0.0, float(up[0]) * e, -float(up[1]) * e))
		M.origin += (at - M.origin) * uv + Vector3(arc[0], arc[1], arc[2]) * (4.0 * uv * (1.0 - uv))
		M.basis = Basis(M.basis.get_rotation_quaternion().slerp(F.get_rotation_quaternion(), uv))
	# Épaule : assise, buste et choc ; elle avance (7 cm au plus) si le bras ne suffit pas, l'avant-bras et le bras gardent
	# leur longueur.
	var s := K.ep + Vector3((_b.x + _ks.x * 0.8) * g, _b.y + _ks.y * 0.8, _b.z + _ks.z * 0.8) + q.so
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
	# Coude en deçà de la portière : l'angle qui l'y pose, sans à-coup.
	var qe := q.qe
	var ph := atan2(-e1.x, -e2.x)
	var ct0 := (lim[i] - s.x - d.x * a) / maxf(hh * Vector2(e2.x, e1.x).length(), 1e-6)
	if cos(qe - ph) > ct0:
		qe = ph - acos(clampf(ct0, -1.0, 1.0))
	var el := s + d * a - (e2 * cos(qe) + e1 * sin(qe)) * hh
	var y := (M.origin - el) / _af
	var v := (el - s) / _au
	var hx := v.cross(y).normalized()
	# Torsion de la main autour de l'avant-bras, répartie sur trois os.
	var zx := hx.cross(y)
	var ta := atan2(-M.basis.x.dot(zx), M.basis.x.dot(hx)) - _tau0
	ta -= roundf(ta / TAU) * TAU
	q.ta = ta
	# Manche : part de chaque correctif, posée sur les formes du maillage (gauche 0 à 3, droite 4 à 7).
	var fl := rad_to_deg(acos(clampf(v.dot(y), -1.0, 1.0)))
	var tm := rad_to_deg(ta) / _sleeve[3]
	q.mc[0] = clampf((_sleeve[0] - fl) / _sleeve[1], 0.0, _sleeve[4])
	q.mc[1] = clampf((fl - _sleeve[0]) / _sleeve[2], 0.0, _sleeve[4])
	q.mc[2] = clampf(tm, 0.0, _sleeve[4])
	q.mc[3] = clampf(-tm, 0.0, _sleeve[4])
	if _shapes:
		for n in 4:
			set_blend_shape_value(i * 4 + n, q.mc[n])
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
