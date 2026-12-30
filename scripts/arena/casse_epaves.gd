class_name CasseEpaves
extends RefCounted
## Épaves empilées de la Casse auto : les carrosseries du jeu (compacte, break, berline, deux 4x4),
## simplifiées et écrasées par tools/gen_casse_epaves.py, sans roues ni intérieur.
## Données : assets/arenas/casse_epaves_data.gd (même contenu que docs/maps/casse_epaves.bin, lu par le web).

const DATA := preload("res://assets/arenas/casse_epaves_data.gd")
## Les mêmes voitures en 260 triangles au plus : carcasses des terrasses (ArenaDecor), vues à 20 m et plus.
const DATA_LOIN := preload("res://assets/arenas/casse_carcasses_data.gd")
## Couleur de sommet : 0 peinture (prend la couleur de l'instance), 1 bas de caisse, 2 vitre.
## CUSTOM0 (casse_tole.gdshader) : distance à chaque côté du triangle qui est une arête vive ou un pli (9 : non) et
## matière. Même calcul que epvPlis dans docs/index.html.
const SHADE := [1.0, 0.1, 0.05]
## Emprise d'une épave : celle de la boîte de collision de la pile (arena.gd, _build_stacks).
const FOOT_L := 4.45
const FOOT_W := 1.9

static var _cache: Array[ArrayMesh] = []
static var _cache_loin: Array[ArrayMesh] = []


## Une surface par voiture, ombrée à plat, ramenée dans l'emprise de la pile ; avant vers +Z, base au sol.
static func meshes() -> Array[ArrayMesh]:
	if _cache.is_empty():
		_decode(DATA.B64, _cache)
	return _cache


## Carcasses simplifiées des terrasses, mêmes cinq voitures, même emprise.
static func carcasses() -> Array[ArrayMesh]:
	if _cache_loin.is_empty():
		_decode(DATA_LOIN.B64, _cache_loin)
	return _cache_loin


static func _decode(b64: String, out: Array[ArrayMesh]) -> void:
	var raw := Marshalls.base64_to_raw(b64)
	if raw.size() < 5 or raw.slice(0, 4).get_string_from_ascii() != "EPV1":
		push_error("CasseEpaves : données illisibles")
		return
	var n := raw.decode_u8(4)
	var off := 5
	for _c in n:
		var nv := raw.decode_u16(off + 2)
		var nt := raw.decode_u16(off + 4)
		off += 6
		var pos := PackedVector3Array()
		pos.resize(nv)
		for i in nv:
			pos[i] = Vector3(raw.decode_s16(off), raw.decode_s16(off + 2), raw.decode_s16(off + 4)) / 2048.0
			off += 6
		var tri := PackedInt32Array()
		tri.resize(nt * 3)
		for i in nt * 3:
			tri[i] = raw.decode_u16(off)
			off += 2
		var mat := raw.slice(off, off + nt)
		off += nt
		var lo := Vector3(1e9, 1e9, 1e9)
		var hi := -lo
		for p in pos:
			lo = lo.min(p)
			hi = hi.max(p)
		var fit := minf(1.0, minf(FOOT_L / (hi.z - lo.z), FOOT_W / (hi.x - lo.x)))
		var v := PackedVector3Array()
		var nrm := PackedVector3Array()
		var col := PackedColorArray()
		var plis := _plis(pos, tri, fit)
		var cu := PackedFloat32Array()
		for t in nt:
			var a := pos[tri[t * 3]] * Vector3(fit, 1.0, fit)
			var b := pos[tri[t * 3 + 1]] * Vector3(fit, 1.0, fit)
			var c := pos[tri[t * 3 + 2]] * Vector3(fit, 1.0, fit)
			var nm := (b - a).cross(c - a).normalized()
			var s: float = SHADE[mat[t]]
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			for q in [a, c, b]:
				v.append(q)
				nrm.append(nm)
				col.append(Color(s, s, s))
			for j: int in [0, 2, 1]:
				for k in 3:
					var h := plis[t * 3 + k]
					cu.append(9.0 if h < 0.0 else (h if j == k else 0.0))
				cu.append(float(mat[t]))
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = v
		arr[Mesh.ARRAY_NORMAL] = nrm
		arr[Mesh.ARRAY_COLOR] = col
		arr[Mesh.ARRAY_CUSTOM0] = cu
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		out.append(m)


## Par triangle et par côté (opposé au sommet k) : hauteur du sommet k au-dessus de ce côté s'il est une arête vive
## (bord libre ou faces voisines à plus de 35°), sinon -1.
static func _plis(pos: PackedVector3Array, tri: PackedInt32Array, fit: float) -> PackedFloat32Array:
	var nt := tri.size() / 3
	var f := Vector3(fit, 1.0, fit)
	var nrm := PackedVector3Array()
	var area := PackedFloat32Array()
	var cotes := {}           # côté (deux sommets) → triangles qui le bordent
	for t in nt:
		var a := pos[tri[t * 3]] * f
		var x := (pos[tri[t * 3 + 1]] * f - a).cross(pos[tri[t * 3 + 2]] * f - a)
		area.append(x.length())
		nrm.append(x.normalized())
		for k in 3:
			var key := _cote(tri, t, k)
			if not cotes.has(key):
				cotes[key] = []
			cotes[key].append(t)
	var out := PackedFloat32Array()
	for t in nt:
		for k in 3:
			var l: Array = cotes[_cote(tri, t, k)]
			var vif := l.size() < 2
			for u: int in l:
				if u != t and nrm[u].dot(nrm[t]) < 0.82:
					vif = true
			var i := pos[tri[t * 3 + (k + 1) % 3]] * f
			var j := pos[tri[t * 3 + (k + 2) % 3]] * f
			out.append(area[t] / maxf(1e-6, i.distance_to(j)) if vif else -1.0)
	return out


static func _cote(tri: PackedInt32Array, t: int, k: int) -> int:
	var i := tri[t * 3 + (k + 1) % 3]
	var j := tri[t * 3 + (k + 2) % 3]
	return mini(i, j) * 65536 + maxi(i, j)
