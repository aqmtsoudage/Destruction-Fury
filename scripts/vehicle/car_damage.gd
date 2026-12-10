class_name CarDamage
extends Node
## Dégâts visuels d'une voiture (étape 3 du portage). Repris du jeu web
## (Car.buildV / deform / expose / hurt / glass / emit dans reference/web/index.html) :
## - la tôle se déforme autour du point d'impact (les sommets bougent au moment du choc seulement) ;
## - capot, coffre, portes et ailes sont découpés dans la carrosserie : ils pendent, battent, puis tombent ;
## - pare-chocs, rétroviseurs, calandre, galerie, échappement... se détachent au-delà d'un seuil ;
## - les vitres se fissurent puis éclatent, les phares s'éteignent ;
## - fumée puis feu moteur quand le moteur faiblit, et l'épave brûle après l'élimination.
##
## Repère : celui du véhicule (origine au sol, avant vers +Z, gauche vers +X).

const SCRATCH_MIN := 0.008     # déformation minimale prise en compte
const BODY_HIT_GAP := 0.18     # délai minimal entre deux chocs de carrosserie au sol (s)
const SLICE := 0.25            # tranches en z pour ne parcourir que les sommets proches du choc (m)

var car: Car
var paint: ShaderMaterial
var glass_mat: ShaderMaterial
var brk := Vector4.ZERO            # état des vitres : avant, arrière, gauche, droite

var _t: Dictionary                 # VehicleTypes.TYPES[id]
var _m: Dictionary                 # VehicleTypes.meta(id)
var _defs: Array[Dictionary] = []  # maillages déformables
var _parts: Array[Dictionary] = []
var _loose: Array[Dictionary] = []
var _lights: Array[Dictionary] = []
var _lim := Vector3.ONE            # demi-dimensions de la carrosserie (limite des déformations)
var _eng := Vector3.ZERO           # position du moteur
var _top := 1.5                    # hauteur du toit
var _burn_pts := PackedVector3Array()
var _glass_broke := false
var _glass_all_t := -1.0           # vitres qui éclatent un peu après l'élimination
var _ef_t := -99.0                 # feu moteur après un gros choc de face, jusqu'à cette date
var _dead_t := -1.0
var _bh_t := -99.0
var _s_acc := 0.0
var _f_acc := 0.0
var _fb_acc := 0.0
var _sb_acc := 0.0
var _seed := 0.0
var _burn_g := 0.0                 # l'épave brûle (0 à 1) : lumière FLP
var _fire_on := false              # petites flammes sous le capot : lumière FPL (HQ)
var _hq := false

var _g_clean := Vector4.ZERO
var rt := -1.0                     # haut du coffre (m), -1 si inconnu
var tail_mat: StandardMaterial3D        # feux arrière propres à la voiture (HQ : feux stop)
## Couleur du caisson des camions (cargo du jeu web, l. 2108).
var cargo_color := Color.hex(0xd2cab6ff)
const WEAR_TEX := preload("res://assets/textures/carwear.png")


## Prépare le modèle 3D (model) de la voiture : matériaux, maillages déformables, pièces.
func setup(p_car: Car, model: Node3D) -> void:
	car = p_car
	name = "Degats"
	_t = VehicleTypes.TYPES[car.type_id]
	_m = VehicleTypes.meta(car.type_id)
	_seed = randf() * 10.0
	_hq = Quality.hq()
	cargo_color = Color.hex(([0x5e5246ff, 0x4a4a42ff, 0x6b4a30ff] if car.fury else [0xd2cab6ff, 0x7d8a6aff, 0xe8e2d4ff, 0x8c2f22ff]).pick_random())
	var eng: Array = _m.get("eng", [0.0, float(_t["ride"]) + float(_t["H"]) * 0.6, float(_t["L"]) * 0.35])
	_eng = Vector3(eng[0], eng[1], eng[2])

	paint = ShaderMaterial.new()
	paint.shader = preload("res://shaders/car_paint.gdshader")
	paint.set_shader_parameter("paint_color", car.paint_color)
	# Usure de la tôle (étape 8) : texture du jeu web, sauf en Textures « Simples ».
	paint.set_shader_parameter("wear_tex", WEAR_TEX)
	paint.set_shader_parameter("wear_on", Quality.value("tx") >= 1)
	paint.set_shader_parameter("arch", Vector4(car.wx, car.wr, car.a, car.b))
	paint.set_shader_parameter("hq", Quality.hq())
	if Quality.level() == 0:
		paint.set_shader_parameter("clearcoat_amount", 0.0)   # pas de vernis en Low (LQ)
	# Vitres : opaques, sauf en xHigh (jeu web : XQ). Teinte propre et rugosité (gClean).
	glass_mat = ShaderMaterial.new()
	glass_mat.shader = load("res://shaders/car_glass_xq.gdshader" if Quality.xq() else "res://shaders/car_glass.gdshader")
	_g_clean = Vector4(0.03, 0.032, 0.03, 0.36) if car.fury else Vector4(0.015, 0.02, 0.028, 0.24)
	glass_mat.set_shader_parameter("g", _g_clean)
	var zwr = _m.get("zWR")
	glass_mat.set_shader_parameter("win", Vector3(float(_m.get("zWF", float(_t["L"]) * 0.2)), float(zwr) if zwr != null else -99.0, 1.0 if zwr != null else 0.0))
	var l2: Array = _m.get("L2", [0.0, float(_t["ride"]), float(_t["ride"]) + float(_t["H"])])
	glass_mat.set_shader_parameter("l2", Vector2(l2[1], l2[2]))
	glass_mat.set_shader_parameter("hq", Quality.hq())

	var part_info: Dictionary = _m.get("parts", {})
	var groups := {}
	var body: Dictionary = {}
	var aabb := AABB()
	var first := true
	for n in model.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var bits := String(mi.name).split("__")
		if bits.size() < 3:
			continue
		var k := bits[0]
		var key := bits[1]
		var mat := bits[2]
		# Matériaux du jeu web (vMat, l. 858 et buildV, l. 1655) à la place de ceux du modèle.
		if mat == "paint" or mat == "cargo":
			mi.material_override = paint
			if mat == "cargo":
				mi.set_instance_shader_parameter("tint", Color(cargo_color.srgb_to_linear(), 1.0))
		elif k == "def":
			mi.material_override = glass_mat if key == "glass" else CarMats.vtrim()
		elif k != "light":
			mi.material_override = CarMats.v_mat(mat, car.type_id)
		if k == "int":
			continue
		if k == "def":
			var d := _make_def(mi, Vector3.ZERO)
			if key == "paint":
				body = d
			if key == "paint" or key == "cargo":
				# Haut du coffre mesuré (_rt du jeu web) : hauteur de l'aileron du garage.
				var hl := float(_t["L"]) * 0.5
				for v in (d["pos"] as PackedVector3Array):
					if v.z < -hl + 0.75 and absf(v.x) < 0.45 and v.y > rt:
						rt = v.y
			var bb := mi.mesh.get_aabb()
			aabb = bb if first else aabb.merge(bb)
			first = false
		elif k == "part":
			# Les morceaux d'une même pièce sont réunis sous un pivot placé au point d'accroche.
			if not groups.has(key):
				var piv := Node3D.new()
				piv.name = "piece_" + key
				piv.position = mi.position
				mi.get_parent().add_child(piv)
				groups[key] = piv
				var info: Dictionary = part_info.get(key, {})
				var p := {"m": piv, "z": int(info.get("z", 0)), "th": float(info.get("th", 40.0)),
					"r": float(info.get("r", 0.15)), "done": false}
				if info.get("bump", 0):
					p["lo"] = {"th": 22.0, "k": "bump", "s": 1.0 if randf() < 0.5 else -1.0, "b": 0.22, "a": 0.08, "f": 9.0}
				_parts.append(p)
			var g: Node3D = groups[key]
			if mat == "paint":
				mi.set_instance_shader_parameter("lpos_off", g.position)
			mi.owner = null
			mi.reparent(g, false)
			mi.position = Vector3.ZERO
		elif k == "light":
			var front := mi.position.z > 0.0
			_lights.append({"mi": mi, "front": front, "off": false})
			# Feux arrière : en qualité HQ, une copie par voiture pour les feux stop.
			if mat == "tail" and tail_mat == null and Quality.hq():
				tail_mat = CarMats.tail(true)
			mi.material_override = tail_mat if (mat == "tail" and tail_mat) else CarMats.v_mat(mat, car.type_id)
	_lim = aabb.size * 0.5
	_top = aabb.end.y
	if not body.is_empty():
		_build_panels(body)
		_build_burn_points(body)


## Ajoute une pièce détachable (accessoires Fury et Nawak) : elle tombe quand les dégâts
## de la zone dépassent th. off est appelé au moment où elle se détache.
func add_part(node: Node3D, zone: int, th: float, r: float, off := Callable()) -> void:
	var p := {"m": node, "z": zone, "th": th, "r": r, "done": false}
	if off.is_valid():
		p["off"] = off
	_parts.append(p)


## Ajoute un phare (rampe de phares du garage) : il s'éteint avec ceux de son côté.
func add_light(mi: MeshInstance3D, front: bool) -> void:
	_lights.append({"mi": mi, "front": front, "off": false})


## Phares et feux : [{mi, front, off}].
func lights() -> Array[Dictionary]:
	return _lights


# ================================================================ maillages déformables

## Remplace le maillage d'un MeshInstance3D par une copie propre à cette voiture, modifiable.
func _make_def(mi: MeshInstance3D, off: Vector3) -> Dictionary:
	var src := mi.mesh
	var arr := src.surface_get_arrays(0)
	var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var n := pos.size()
	var col: PackedColorArray = arr[Mesh.ARRAY_COLOR] if arr[Mesh.ARRAY_COLOR] != null else PackedColorArray()
	if col.size() != n:
		col.resize(n)
		col.fill(Color.WHITE)
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_TANGENT] = null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var smat := src.surface_get_material(0)
	if smat:
		mesh.surface_set_material(0, smat)
	mi.mesh = mesh
	# Petites variations propres à chaque sommet (froissage irrégulier, comme le jeu web).
	var r1 := PackedFloat32Array()
	var r2 := PackedFloat32Array()
	var wob := PackedFloat32Array()
	r1.resize(n)
	r2.resize(n)
	wob.resize(n)
	for i in n:
		var o := pos[i] + off
		var a := fposmod(sin(o.x * 12.9898 + o.y * 78.233 + o.z * 37.719) * 43758.5453, 1.0)
		r1[i] = a
		r2[i] = fposmod(a * 91.7 + 0.123, 1.0)
		wob[i] = sin(o.x * 6.3 + o.z * 4.1) * 0.3
	# Sommets rangés par tranches de z (position d'origine).
	var bb := mesh.get_aabb()
	var z0 := bb.position.z
	var nb := maxi(1, ceili(bb.size.z / SLICE) + 1)
	var lists := []
	lists.resize(nb)
	for b in nb:
		lists[b] = PackedInt32Array()
	for i in n:
		var b := clampi(int((pos[i].z - z0) / SLICE), 0, nb - 1)
		(lists[b] as PackedInt32Array).append(i)
	var slices: Array[PackedInt32Array] = []
	for b in nb:
		slices.append(lists[b])
	var d := {"mi": mi, "mesh": mesh, "arr": arr, "pos": pos, "o": pos.duplicate(), "col": col,
		"idx": arr[Mesh.ARRAY_INDEX], "off": off, "r1": r1, "r2": r2, "wob": wob,
		"aabb": bb, "z0": z0, "slices": slices, "shift": 0.0, "dirty": false, "flip": 1.0}
	d["flip"] = _normal_sign(d)
	_defs.append(d)
	return d


## Sens du produit vectoriel qui donne des normales vers l'extérieur (ordre des sommets à l'import).
func _normal_sign(d: Dictionary) -> float:
	var nrm: PackedVector3Array = d["arr"][Mesh.ARRAY_NORMAL]
	var pos: PackedVector3Array = d["pos"]
	var idx: PackedInt32Array = d["idx"]
	if nrm.size() != pos.size() or idx.size() < 3:
		return 1.0
	var s := 0.0
	for t in range(0, mini(idx.size(), 600), 3):
		var a := idx[t]
		var fn := (pos[idx[t + 1]] - pos[a]).cross(pos[idx[t + 2]] - pos[a])
		s += fn.dot(nrm[a])
	return -1.0 if s < 0.0 else 1.0


## Enfonce la tôle autour du point l (repère du véhicule), dans la direction n, de amt mètres au plus.
func deform(l: Vector3, n: Vector3, amt: float) -> void:
	var R := 0.9 + amt * 2.6
	var R2 := R * R
	var hw := _lim.x
	var hh := _lim.y
	var hl := _lim.z
	for d in _defs:
		var off: Vector3 = d["off"]
		var lc := l - off
		var bb: AABB = d["aabb"]
		var shift: float = d["shift"]          # plus grand recul en z déjà subi par un sommet
		if not bb.grow(R + shift).has_point(lc):
			continue
		var slices: Array[PackedInt32Array] = d["slices"]
		var z0: float = d["z0"]
		var b0 := clampi(int((lc.z - R - shift - z0) / SLICE), 0, slices.size() - 1)
		var b1 := clampi(int((lc.z + R + shift - z0) / SLICE), 0, slices.size() - 1)
		var pos: PackedVector3Array = d["pos"]
		var o: PackedVector3Array = d["o"]
		var col: PackedColorArray = d["col"]
		var r1: PackedFloat32Array = d["r1"]
		var r2: PackedFloat32Array = d["r2"]
		var wob: PackedFloat32Array = d["wob"]
		var hit := false
		for sb in range(b0, b1 + 1):
			for i in slices[sb]:
				var a := pos[i]
				var dx := a.x - lc.x
				var dy := (a.y - lc.y) * 0.7
				var dz := a.z - lc.z
				var d2 := dx * dx + dy * dy + dz * dz
				if d2 > R2:
					continue
				hit = true
				var f := pow(1.0 - sqrt(d2) / R, 1.5) * amt * (0.9 + r1[i] * 0.2)
				var oi := o[i]
				a.x = clampf(a.x + n.x * f, oi.x - hw * 0.5, oi.x + hw * 0.5)
				a.z = clampf(a.z + n.z * f, oi.z - hl * 0.42, oi.z + hl * 0.42)
				shift = maxf(shift, absf(a.z - oi.z))
				a.y = clampf(a.y + ((r2[i] - 0.5) * 0.2 + wob[i]) * f + n.y * f, oi.y - hh * 0.5, oi.y + hh * 0.32)
				pos[i] = a
				var c := col[i]
				c.a = lerpf(c.a, 0.0, clampf(f * 5.0, 0.0, 0.85))
				col[i] = c
		if hit:
			d["pos"] = pos
			d["col"] = col
			d["shift"] = shift
			d["dirty"] = true


## Fait apparaître ce qu'il y a sous un panneau tombé : la tôle recule et paraît nue.
func _expose(d: Dictionary, test: Callable, push: Vector3, dk: float) -> void:
	var pos: PackedVector3Array = d["pos"]
	var o: PackedVector3Array = d["o"]
	var col: PackedColorArray = d["col"]
	var hit := false
	for i in pos.size():
		var a := pos[i]
		if not test.call(a):
			continue
		hit = true
		pos[i] = a + push
		o[i] = o[i] + push
		var c := col[i]
		c.a = minf(c.a, 1.0 - dk)
		col[i] = c
	if hit:
		d["pos"] = pos
		d["o"] = o
		d["col"] = col
		d["dirty"] = true


## Renvoie les maillages modifiés à la carte graphique (normales recalculées), une fois par image.
func _flush() -> void:
	for d in _defs:
		if not d["dirty"]:
			continue
		d["dirty"] = false
		var pos: PackedVector3Array = d["pos"]
		var idx: PackedInt32Array = d["idx"]
		var nrm := PackedVector3Array()
		nrm.resize(pos.size())
		var fl: float = d["flip"]
		for t in range(0, idx.size(), 3):
			var a := idx[t]
			var b := idx[t + 1]
			var c := idx[t + 2]
			var fn := (pos[b] - pos[a]).cross(pos[c] - pos[a]) * fl
			nrm[a] += fn
			nrm[b] += fn
			nrm[c] += fn
		for i in nrm.size():
			nrm[i] = nrm[i].normalized()
		var arr: Array = d["arr"]
		arr[Mesh.ARRAY_VERTEX] = pos
		arr[Mesh.ARRAY_NORMAL] = nrm
		arr[Mesh.ARRAY_COLOR] = d["col"]
		var mesh: ArrayMesh = d["mesh"]
		var smat := mesh.surface_get_material(0)
		mesh.clear_surfaces()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		if smat:
			mesh.surface_set_material(0, smat)


# ================================================================ panneaux découpés dans la caisse

func _build_panels(body: Dictionary) -> void:
	var W: float = _m["W"]
	var L: float = _m["L"]
	var belt: Array = _m.get("belt", [float(_t["ride"]) + float(_t["H"]), float(_t["ride"]) + float(_t["H"])])
	var bot: float = _m.get("bot", _t["ride"])
	var hz = _m.get("hz")
	var tz = _m.get("tz")
	if _m.get("hood") != null and hz != null:
		var z0: float = float(hz[0]) + 0.08
		var z1 := L * 0.5 - 0.16
		var yb: float = float(belt[1]) - 0.12
		_panel(body, func(c: Vector3, nm: Vector3) -> bool: return nm.y > 0.45 and c.z > z0 and c.z < z1 and absf(c.x) < W * 0.39 and c.y > yb,
			-1.0, 0.0, true,
			{"z": 0, "th": 62.0, "r": 0.5, "lo": {"th": 30.0, "k": "hood", "b": 0.3, "a": 0.2, "f": 8.0}},
			func(p: Vector3) -> bool: return p.y > yb and p.z > z0 - 0.02 and p.z < z1 + 0.02 and absf(p.x) < W * 0.38,
			Vector3(0.0, -0.2, 0.0), 0.95)
	if tz != null:
		var z0 := -L * 0.5 + 0.16
		var z1: float = float(tz[0]) - 0.06
		var yb: float = float(belt[0]) - 0.12
		_panel(body, func(c: Vector3, nm: Vector3) -> bool: return nm.y > 0.45 and c.z > z0 and c.z < z1 and absf(c.x) < W * 0.39 and c.y > yb,
			1.0, 0.0, true,
			{"z": 1, "th": 62.0, "r": 0.4, "lo": {"th": 30.0, "k": "trunk", "b": 0.36, "a": 0.24, "f": 7.0}},
			func(p: Vector3) -> bool: return p.y > yb and p.z < z1 + 0.02 and p.z > z0 - 0.02 and absf(p.x) < W * 0.38,
			Vector3(0.0, -0.18, 0.0), 0.95)
	# Portes : entre deux coutures de carrosserie (seams).
	var sm: Array = (_m.get("seams", []) as Array).duplicate()
	sm.sort()
	var sw: Array = _m.get("side", [])
	var doors: Array = []
	for i in sm.size() - 1:
		doors.append([float(sm[i]), float(sm[i + 1])])
	if sm.size() == 1:
		var s: float = sm[0]
		var found = null
		for r in sw:
			if float(r[0]) >= s - 0.08:
				found = r
				break
		if found != null:
			doors = [[s, minf(L * 0.5 - 0.3, float(found[1]) + 0.05)]]
		elif sw.size() > 0:
			doors = [[float(sw[sw.size() - 1][0]) - 0.05, s]]
	var b0: float = belt[0]
	var b1: float = belt[1]
	for dr in doors:
		var z0: float = dr[0]
		var z1: float = dr[1]
		for sd in [1.0, -1.0]:
			_panel(body, func(c: Vector3, nm: Vector3) -> bool: return nm.x * sd > 0.55 and c.z > z0 + 0.04 and c.z < z1 - 0.04 and c.y > bot + 0.12 and c.y < b0 - 0.02,
				1.0, sd, false,
				{"z": 2 if sd > 0.0 else 3, "th": 72.0, "r": 0.45, "lo": {"th": 38.0, "k": "door", "s": sd, "b": 0.45, "a": 0.35, "f": 6.0}},
				func(p: Vector3) -> bool: return p.x * sd > W * 0.36 and p.z > z0 + 0.02 and p.z < z1 - 0.02 and p.y > bot + 0.08 and p.y < b0,
				Vector3(-sd * 0.08, 0.0, 0.0), 0.85)
	# Ailes avant : entre les portes et l'avant.
	if _m.get("hood") != null and doors.size() > 0:
		var zr := -INF
		for dr in doors:
			zr = maxf(zr, float(dr[1]))
		zr += 0.05
		var zf := L * 0.5 - 0.3
		if zf - zr > 0.4:
			for sd in [1.0, -1.0]:
				_panel(body, func(c: Vector3, nm: Vector3) -> bool: return nm.x * sd > 0.55 and c.z > zr and c.z < zf and c.y > bot + 0.12 and c.y < b1 - 0.02,
					-1.0, sd, false,
					{"z": 0, "z2": 2 if sd > 0.0 else 3, "th": 55.0, "r": 0.35, "lo": {"th": 34.0, "k": "fender", "s": sd, "b": 0.1, "a": 0.08, "f": 11.0}},
					func(p: Vector3) -> bool: return p.x * sd > W * 0.38 and p.z > zr and p.z < zf and p.y < b1,
					Vector3(-sd * 0.05, 0.0, 0.0), 0.8)


## Bords d'un panneau : z du bord (le plus en avant si f > 0), |x| maxi, y moyen, y maxi au bord.
func _ext(pa: PackedVector3Array, f: float) -> Dictionary:
	var zb := -1e9 if f > 0.0 else 1e9
	var x := 0.0
	var ys := 0.0
	for p in pa:
		if (f > 0.0 and p.z > zb) or (f < 0.0 and p.z < zb):
			zb = p.z
		x = maxf(x, absf(p.x))
		ys += p.y
	var yt := -9.0
	for p in pa:
		if absf(p.z - zb) < 0.06:
			yt = maxf(yt, p.y)
	return {"zb": zb, "x": x, "ym": ys / maxf(1.0, pa.size()), "yt": yt}


## Découpe les triangles de la caisse qui passent test(centre, normale) en un panneau à part,
## posé 12 mm au-dessus, qui tourne autour de sa charnière : sur le bord avant (hf > 0) ou arrière
## (hf < 0) du panneau, côté hx (0 = au milieu), en haut (top) ou à mi-hauteur.
func _panel(body: Dictionary, test: Callable, hf: float, hx: float, top: bool, part: Dictionary, etest: Callable, push: Vector3, dk: float) -> void:
	var P: PackedVector3Array = body["pos"]
	var arr: Array = body["arr"]
	var N: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var I: PackedInt32Array = body["idx"]
	var C: PackedColorArray = body["col"]
	var map := {}
	var pos := PackedVector3Array()
	var nrm := PackedVector3Array()
	var col := PackedColorArray()
	var idx := PackedInt32Array()
	for t in range(0, I.size(), 3):
		var a := I[t]
		var b := I[t + 1]
		var c := I[t + 2]
		if not test.call((P[a] + P[b] + P[c]) / 3.0, (N[a] + N[b] + N[c]) / 3.0):
			continue
		for v in [a, b, c]:
			var j: int = map.get(v, -1)
			if j < 0:
				j = pos.size()
				map[v] = j
				pos.append(P[v] + N[v] * 0.012)
				nrm.append(N[v])
				col.append(C[v])
			idx.append(j)
	if idx.size() < 90:
		return
	var e := _ext(pos, hf)
	var hg := Vector3(hx * float(e["x"]), e["yt"] if top else e["ym"], e["zb"])
	for i in pos.size():
		pos[i] -= hg
	var parr := []
	parr.resize(Mesh.ARRAY_MAX)
	parr[Mesh.ARRAY_VERTEX] = pos
	parr[Mesh.ARRAY_NORMAL] = nrm
	parr[Mesh.ARRAY_COLOR] = col
	parr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parr)
	var mi := MeshInstance3D.new()
	mi.name = "panneau"
	mi.mesh = mesh
	mi.material_override = paint
	mi.set_instance_shader_parameter("lpos_off", hg)   # position d'origine pour la décoration
	var grp := Node3D.new()
	grp.name = "panneau_" + String(part["lo"]["k"])
	grp.position = hg
	grp.add_child(mi)
	(body["mi"] as Node3D).get_parent().add_child(grp)
	var me := _make_def(mi, hg)
	part["m"] = grp
	part["me"] = me
	part["off"] = func() -> void: _expose(body, etest, push, dk)
	part["done"] = false
	_parts.append(part)


## Points de la carrosserie d'où sortent les flammes de l'épave.
func _build_burn_points(body: Dictionary) -> void:
	var pos: PackedVector3Array = body["pos"]
	var ride: float = _t["ride"]
	for i in 40:
		var p := pos[randi() % pos.size()]
		if p.y > ride + 0.1:
			_burn_pts.append(p)
	if _burn_pts.is_empty():
		_burn_pts.append(Vector3(0.0, _top, 0.0))


# ================================================================ chocs

## Appelé par Car.hurt après le calcul des dégâts. lp = point d'impact et n = direction du choc
## vers l'intérieur, dans le repère du véhicule ; d = dégâts ; o = adversaire (ou null).
func on_hurt(lp: Vector3, n: Vector3, d: float, zone: int, zf: float, o: Car, dv: float) -> void:
	# Feu moteur après un gros choc de face (ou d'arrière pour un moteur arrière).
	if car.alive and zone == (0 if _eng.z >= 0.0 else 1) and d * zf >= 13.0 and dv > 5.5 and Car.sim_t >= _ef_t:
		_ef_t = Car.sim_t + randf_range(8.0, 12.0)
		if car.is_player:
			car.notice.emit("Moteur en feu !")
	glass(zone, clampf((car.zd[zone] - 20.0) / 48.0, 0.0, 1.0))
	# Les vitres grisaillent avec les dégâts (jeu web : uG vers (0,42, 0,46, 0,5, 0,65)).
	glass_mat.set_shader_parameter("g", _g_clean.lerp(Vector4(0.42, 0.46, 0.5, 0.65), clampf((car.dmg_tot - 15.0) / 60.0, 0.0, 1.0)))
	# Tôle enfoncée à la hauteur du pare-chocs de l'adversaire.
	var ride: float = _t["ride"]
	var py := ride + 0.5
	if o:
		var ot: Dictionary = VehicleTypes.TYPES[o.type_id]
		py = clampf(float(ot["ride"]) + float(ot["H"]) * 0.55, ride, ride + float(_t["H"]) + float(_t["cabH"]))
	var amt := minf(0.95, d * 0.024) * (0.75 if _t["cat"] == "truck" else 1.0)
	if amt > SCRATCH_MIN:
		var nn := Vector3(n.x, 0.0, n.z)
		deform(Vector3(lp.x, py, lp.z), nn.normalized() if nn.length() > 0.01 else Vector3.ZERO, amt)
	_check_parts()
	if not _glass_broke and car.dmg_tot > 65.0:
		_glass_broke = true
		Sound.glass(car.global_position)
		var c := car.global_transform * Vector3(0.0, float(_t["ride"]) + float(_t["H"]) + float(_t["cabH"]) * 0.5, 0.0)
		for i in 26:
			Fx.inst.spark.emit(c + Vector3(randf_range(-0.6, 0.6), 0.0, randf_range(-0.6, 0.6)),
				Vector3(randf_range(-3.0, 3.0), randf_range(1.0, 3.5), randf_range(-3.0, 3.0)),
				randf_range(0.5, 0.9), randf_range(0.05, 0.09), 0.0, Color(0.65, 0.8, 1.0, 1.0), 9.8)


## La carrosserie tape le sol (tonneau, chute sur le toit) : lp dans le repère du véhicule, v en m/s.
func on_body_hit(lp: Vector3, v: float) -> void:
	if Car.sim_t - _bh_t < BODY_HIT_GAP:
		return
	_bh_t = Car.sim_t
	var n := Vector3.ZERO
	if lp.y > float(_t["ride"]) + float(_t["H"]) + 0.1:
		n.y = -1.0                          # toit écrasé
	elif absf(lp.z) > float(_t["L"]) * 0.45:
		n.z = -signf(lp.z)
	else:
		n.x = -signf(lp.x)
	deform(lp, n, minf(0.6, 0.08 + v * 0.045))
	if n.y < 0.0 or v > 6.0:
		var add := 0.28 if n.y < 0.0 else 0.1
		for z in 4:
			glass(z, minf(1.0, brk[z] + add))
	_check_parts()


## Vitres d'un côté : nb = nouvel état (0 à 1). Au-delà de 0,85 la vitre éclate.
func glass(zone: int, nb: float) -> void:
	if nb <= brk[zone]:
		return
	var was := brk[zone]
	brk[zone] = nb
	glass_mat.set_shader_parameter("brk", brk)
	if was < 0.85 and nb >= 0.85:
		Sound.glass(car.global_position)
		var L: float = _t["L"]
		var W: float = _t["W"]
		var P := [Vector2(0.0, L * 0.25), Vector2(0.0, -L * 0.35), Vector2(W * 0.5, 0.0), Vector2(-W * 0.5, 0.0)][zone] as Vector2
		var g := car.global_transform * Vector3(P.x, float(_t["ride"]) + float(_t["H"]) + 0.3, P.y)
		var cv := car.linear_velocity * 0.5
		for i in 22:
			var a := randf() * TAU
			var s := randf_range(1.0, 4.0)
			Fx.inst.spark.emit(g, Vector3(cos(a) * s + cv.x, randf_range(0.5, 3.0), sin(a) * s + cv.z),
				randf_range(0.4, 0.8), randf_range(0.04, 0.08), 0.0, Color(0.85, 0.92, 1.0, 1.0), 9.8)


## Pièces qui se mettent à pendre, puis tombent ; phares cassés.
func _check_parts() -> void:
	var zd: Array = car.zd
	for p in _parts:
		if p["done"] or not is_instance_valid(p["m"]):
			continue
		var lv: float = zd[p["z"]]
		if p.has("z2"):
			lv = maxf(lv, zd[p["z2"]])
		if p.has("lo"):
			var lo: Dictionary = p["lo"]
			if not lo.get("on", false) and lv >= float(lo["th"]):
				lo["on"] = true
				lo["t"] = randf() * 6.0
				_loose.append(p)
				if lo["k"] == "bump":
					(p["m"] as Node3D).position.y -= 0.08
		if lv >= float(p["th"]):
			p["done"] = true
			if p.has("me"):
				_defs.erase(p["me"])
			if p.has("off"):
				(p["off"] as Callable).call()
			Fx.inst.add_debris(p["m"], p["r"], car.linear_velocity)
	for l in _lights:
		if not l["off"] and float(zd[0 if l["front"] else 1]) > 22.0:
			l["off"] = true
			(l["mi"] as MeshInstance3D).material_override = CarMats.off()


## Roue arrachée : elle part en roulant.
func on_lose_wheel(k: int) -> void:
	var w: Dictionary = car.wheels[k]
	var nodes: Array = w["nodes"]
	if nodes.is_empty():
		return
	var piv: Node3D = nodes.pop_front()
	Fx.inst.add_debris(piv, car.wr, car.linear_velocity, true)


func on_die() -> void:
	_dead_t = Car.sim_t
	_glass_all_t = Car.sim_t + randf_range(1.2, 2.6)


# ================================================================ animation et feu

func _physics_process(dt: float) -> void:
	if car == null or Fx.inst == null:
		return
	var t := Car.sim_t
	if _glass_all_t > 0.0 and t >= _glass_all_t:
		_glass_all_t = -1.0
		for z in 4:
			glass(z, 1.0)
		Sound.crash(6.0, car.global_position, false)
	_animate_loose(dt)
	_emit(dt, t)


func _process(_dt: float) -> void:
	_flush()
	# Lumières des feux de cette voiture (Fx les place après toutes les voitures).
	var fx := Fx.inst
	if fx and (_burn_g > 0.05 or _fire_on):
		var o := car.get_global_transform_interpolated().origin
		if _burn_g > 0.05:
			fx.burning.append({"pos": o + Vector3.UP * (_top + 0.6), "power": _burn_g})
		if _fire_on:
			fx.fire_light(o + Vector3.UP * 1.2, 1.6 if car.alive else 2.2)


func _animate_loose(dt: float) -> void:
	if _loose.is_empty():
		return
	var lv := car.linear_velocity
	var sp := Vector2(lv.x, lv.z).length()
	var kk := minf(1.0, sp / 8.0 + 0.25)
	for p in _loose:
		if p["done"]:
			continue
		var L: Dictionary = p["lo"]
		L["t"] = float(L["t"]) + dt
		var k: String = L["k"]
		var a: float = float(L["b"]) + float(L["a"]) * sin(float(L["t"]) * float(L["f"])) * kk + (minf(0.5, sp * 0.02) if k == "hood" else 0.0)
		var m: Node3D = p["m"]
		var s: float = L.get("s", 1.0)
		match k:
			"hood":
				m.rotation.x = -a
			"trunk":
				m.rotation.x = a
			"door":
				m.rotation.y = -s * a
			"fender":
				m.rotation.y = s * a
			_:
				m.rotation.z = s * a


func _emit(dt: float, t: float) -> void:
	var fx := Fx.inst
	var xf := car.global_transform
	var vel := car.linear_velocity
	var alive := car.alive
	var hp := car.hp
	var td := t - _dead_t
	var k60 := dt * 60.0     # le jeu web tire au sort une fois par image (60 i/s)

	# Petites flammes sous le capot, et en HQ des braises qui s'envolent.
	_fire_on = (hp < 12.0) if alive else (td < 9.0)
	if _fire_on:
		var fr := (12.0 - hp) / 12.0 * 0.55 if alive else 0.8
		if randf() < fr * k60:
			var fp := xf * (_eng + Vector3(randf_range(-0.3, 0.3), 0.1, randf_range(-0.3, 0.3)))
			fx.fire.emit(fp,
				Vector3(vel.x * 0.4 + randf_range(-0.3, 0.3), randf_range(1.5, 3.5), vel.z * 0.4 + randf_range(-0.3, 0.3)),
				randf_range(0.35, 0.7), randf_range(0.35, 0.6), 1.0, Color(1.0, randf_range(0.4, 0.7), 0.1, 1.0), -1.2)
			if _hq and randf() < 0.4:
				fx.spark.emit(fp + Vector3(randf_range(-0.3, 0.3), 0.3, randf_range(-0.3, 0.3)),
					Vector3(randf_range(-0.6, 0.6), randf_range(1.5, 3.5), randf_range(-0.6, 0.6)),
					randf_range(0.8, 1.6), randf_range(0.04, 0.07), 0.0, Color(1.0, 0.55, 0.15, 1.0), -0.6)

	# Fumée moteur : vapeur claire, puis noire quand le moteur est en train de lâcher.
	var sm := 16.0 if not alive else ((55.0 - hp) / 55.0 * 14.0 if hp < 55.0 else (4.0 if float(car.zd[0]) > 60.0 else 0.0))
	_s_acc += sm * dt
	var n := 0
	while _s_acc >= 1.0 and n < 6:
		n += 1
		_s_acc -= 1.0
		var steam := alive and hp >= 55.0
		var dk := 0.07 if not alive else (0.85 if steam else lerpf(0.7, 0.12, (55.0 - hp) / 55.0))
		fx.smoke.emit(xf * (_eng + Vector3(randf_range(-0.3, 0.3), 0.0, randf_range(-0.3, 0.3))),
			Vector3(vel.x * 0.3 + randf_range(-0.3, 0.3), randf_range(1.0, 2.2), vel.z * 0.3 + randf_range(-0.3, 0.3)),
			randf_range(1.6, 2.8), 0.5, 2.4, Color(dk, dk, dk * 0.96, 0.35 if steam else 0.6), -0.35)

	# Feu moteur : moteur presque mort, gros choc de face, ou épave (45 s).
	if (not alive and td < 45.0) or (alive and (hp < 10.0 or t < _ef_t)):
		_f_acc += (((10.0 - hp) * 1.05 + 2.5 if hp < 10.0 else 9.0) if alive else 26.0) * dt
		n = 0
		while _f_acc >= 1.0 and n < 6:
			n += 1
			_f_acc -= 1.0
			fx.fire.emit(xf * (_eng + Vector3(randf_range(-0.5, 0.5), -0.1, randf_range(-0.4, 0.4))),
				Vector3(randf_range(-0.3, 0.3), randf_range(1.5, 3.0), randf_range(-0.3, 0.3)),
				randf_range(0.35, 0.7), 0.65, -0.45, Color(1.0, 0.42 + randf() * 0.25, 0.1, 0.9), -2.0)
	else:
		_f_acc = 0.0

	# L'épave brûle tout entière pendant 52 s, puis s'éteint (plus de flammes en HQ).
	_burn_g = 0.0
	if not alive and _dead_t >= 0.0:
		if td < 52.0:
			var sp := clampf((td - 0.3) / 3.2, 0.0, 1.0)
			var fd := 1.0 - (td - 40.0) / 12.0 if td > 40.0 else 1.0
			var hc := car.hcg
			var big := 1.25 if _t["cat"] == "truck" else 1.0
			_fb_acc += (78.0 if _hq else 46.0) * sp * fd * dt
			n = 0
			while _fb_acc >= 1.0 and n < 12:
				n += 1
				_fb_acc -= 1.0
				var p := _burn_pts[randi() % _burn_pts.size()]
				var k := randf_range(0.35, 0.92)
				var lp := Vector3(p.x * k, hc + (p.y - hc) * k + 0.12, p.z * k * minf(1.0, 0.25 + sp))
				fx.fire.emit(xf * lp + Vector3(randf_range(-0.25, 0.25), 0.0, randf_range(-0.25, 0.25)),
					Vector3(randf_range(-0.45, 0.45), randf_range(2.0, 4.2), randf_range(-0.45, 0.45)),
					randf_range(0.55, 1.05), randf_range(0.9, 1.6) * big, -0.55, Color(1.0, 0.34 + randf() * 0.32, 0.07, 0.95), -2.4)
			_sb_acc += (14.0 if _hq else 8.0) * maxf(sp, 0.3) * ((fd * 0.6 + 0.4) if td > 40.0 else 1.0) * dt
			n = 0
			var wind := fx.wind() * 0.6
			while _sb_acc >= 1.0 and n < 4:
				n += 1
				_sb_acc -= 1.0
				fx.smoke.emit(xf * Vector3(randf_range(-0.4, 0.4), _top + 0.3, randf_range(-0.8, 0.8)),
					Vector3(randf_range(-0.4, 0.4) + wind, randf_range(2.4, 3.6), randf_range(-0.4, 0.4)),
					randf_range(2.6, 3.8), randf_range(1.1, 1.6), 3.4, Color(0.05, 0.045, 0.04, 0.72), -0.5)
			if _hq and randf() < dt * 6.0 * sp * fd:
				fx.spark.emit(xf * Vector3(randf_range(-0.5, 0.5), car.hcg + 0.4, randf_range(-1.0, 1.0)),
					Vector3(randf_range(-1.0, 1.0), randf_range(3.0, 6.0), randf_range(-1.0, 1.0)),
					randf_range(1.0, 2.2), randf_range(0.04, 0.07), 0.0, Color(1.0, 0.55, 0.15, 1.0), -0.4)
			var e := sp * fd * (0.55 + 0.25 * sin(t * 17.0 + _seed) + 0.2 * sin(t * 29.0))
			paint.set_shader_parameter("glow", e * 0.2)
			paint.set_shader_parameter("burn", minf(1.0, td / 7.0))
			glass_mat.set_shader_parameter("burn", minf(1.0, td / 7.0))
			_burn_g = sp * fd
		elif td < 53.0:
			paint.set_shader_parameter("glow", 0.0)
