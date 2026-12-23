class_name CarLod
extends RefCounted
## Versions de loin des maillages de voiture refaits au chargement (caisse affinée, panneaux, garnitures), qui n'ont pas
## celles que Godot calcule à l'import. Comme lotLod du jeu web : les sommets d'une même case (CELLS, en mètres), de même
## orientation, de même occlusion et de même panneau sont ramenés sur un seul d'entre eux et les triangles écrasés
## disparaissent. Les sommets ne changent pas : bosses, plis et tôles parties suivent. Une simplification selon la forme
## (ImporterMesh.generate_lods) viderait au contraire les tôles planes de leurs sommets : plus de bosses de loin.
## Godot choisit la version, par voiture et par passe : une case vaut alors moins d'un demi-pixel (clé = 2 cases, seuil
## « rendering/mesh_lod/lod_change/threshold_pixels » de 1 pixel).

const CELLS: Array[float] = [0.03, 0.07]
## En dessous, le maillage reste tel quel (triangles).
const MIN_TRIS := 400


## Versions de loin d'une surface : {taille : indices}, pour ArrayMesh.add_surface_from_arrays. tag (facultatif) : sommets
## de valeurs différentes jamais réunis (rang de la pièce dans un lot).
static func levels(arr: Array, tag := PackedVector2Array()) -> Dictionary:
	var out := {}
	var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var ids: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
	if ids.size() < MIN_TRIS * 3:
		return out
	var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var n := pos.size()
	# Orientation, occlusion, panneau (alpha) et rang : les mêmes pour toutes les tailles de case.
	var kind := PackedInt32Array()
	kind.resize(n)
	var has_col: bool = arr[Mesh.ARRAY_COLOR] != null
	var col: PackedColorArray = arr[Mesh.ARRAY_COLOR] if has_col else PackedColorArray()
	var tagged := tag.size() == n
	for i in n:
		var v := nrm[i]
		var ax := v.abs().max_axis_index()
		var k := ax * 2 + int(v[ax] > 0.0)
		if has_col:
			var c := col[i]
			k += (int(c.r * 3.99) * 65 + int(c.a * 64.0)) * 6
		if tagged:
			k += int(tag[i].x * 4.0 + tag[i].y * 16.0) * 2048
		kind[i] = k
	var rep := PackedInt32Array()
	rep.resize(n)
	var dist := PackedFloat32Array()
	dist.resize(n)
	var last := ids.size()
	for h in CELLS:
		var q := 1.0 / h
		var best := {}
		var cells: Array[Vector4i] = []
		cells.resize(n)
		for i in n:
			var v := pos[i] * q
			var r := v.round()
			var key := Vector4i(int(r.x), int(r.y), int(r.z), kind[i])
			cells[i] = key
			var d := v.distance_squared_to(r)
			dist[i] = d
			var j: int = best.get(key, -1)
			if j < 0 or d < dist[j]:
				best[key] = i
		for i in n:
			rep[i] = best[cells[i]]
		var res := PackedInt32Array()
		res.resize(ids.size())
		var o := 0
		for t in range(0, ids.size(), 3):
			var a := rep[ids[t]]
			var b := rep[ids[t + 1]]
			var c := rep[ids[t + 2]]
			if a != b and b != c and a != c:
				res[o] = a
				res[o + 1] = b
				res[o + 2] = c
				o += 3
		res.resize(o)
		# Une version qui n'allège presque rien ne vaut pas sa place.
		if o < last * 0.8 and o > 0:
			out[h * 2.0] = res
			last = o
	return out
