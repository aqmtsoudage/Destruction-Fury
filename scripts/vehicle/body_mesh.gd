class_name BodyMesh
extends RefCounted
## Maillage de la carrosserie plus fin, pour que les bosses et les plis (car_dent.gdshaderinc) ne
## soient pas limités par la taille des triangles du modèle (arêtes de 6 à 25 cm).
##
## Les arêtes plus longues que la longueur voulue sont coupées en deux, passe après passe ; un
## triangle dont une ou deux arêtes sont coupées est recoupé en 2 ou 3 triangles pour ne laisser
## aucune fissure. Les nouveaux sommets sont au milieu des arêtes (la caisse non déformée garde
## exactement la même forme) avec la moyenne des normales et des couleurs : la carrosserie intacte
## est identique à l'ancienne, seules les déformations gagnent en finesse.
## Les sommets doublés par les arêtes vives du modèle (normales différentes, même position) gardent
## chacun leur milieu : la déformation ne dépend que de la position, donc rien ne s'ouvre.

## Arête visée (m) selon le niveau des matériaux (Low, Standard, High, xHigh).
const EDGE := [0.10, 0.075, 0.055, 0.042]


## Longueur d'arête visée au niveau de qualité courant.
static func edge_for(level: int) -> float:
	return EDGE[clampi(level, 0, EDGE.size() - 1)]


## arr : tableaux d'une surface (sommets, normales, couleurs, indices). Renvoie les mêmes tableaux
## raffinés (sans tangentes ni UV, qui ne servent pas à la carrosserie). lengthwise : seules comptent les arêtes
## plus longues que max_edge dans le sens de la caisse (profilés du châssis).
static func refine(arr: Array, max_edge: float, passes := 4, lengthwise := false) -> Array:
	var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var col: PackedColorArray = arr[Mesh.ARRAY_COLOR]
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var lim2 := max_edge * max_edge
	for _pass in passes:
		var mid := {}
		var out := PackedInt32Array()
		var any := false
		var nt := idx.size()
		out.resize(0)
		for t in range(0, nt, 3):
			var a := idx[t]
			var b := idx[t + 1]
			var c := idx[t + 2]
			var pa := pos[a]
			var pb := pos[b]
			var pc := pos[c]
			var m := 0
			if pa.distance_squared_to(pb) > lim2 and not (lengthwise and absf(pa.z - pb.z) <= max_edge):
				m |= 1
			if pb.distance_squared_to(pc) > lim2 and not (lengthwise and absf(pb.z - pc.z) <= max_edge):
				m |= 2
			if pc.distance_squared_to(pa) > lim2 and not (lengthwise and absf(pc.z - pa.z) <= max_edge):
				m |= 4
			if m == 0:
				out.append(a)
				out.append(b)
				out.append(c)
				continue
			any = true
			match m:
				1:
					var x := _mid(a, b, mid, pos, nrm, col)
					out.append_array([a, x, c, x, b, c])
				2:
					var x := _mid(b, c, mid, pos, nrm, col)
					out.append_array([b, x, a, x, c, a])
				4:
					var x := _mid(c, a, mid, pos, nrm, col)
					out.append_array([c, x, b, x, a, b])
				7:
					var x := _mid(a, b, mid, pos, nrm, col)
					var y := _mid(b, c, mid, pos, nrm, col)
					var z := _mid(c, a, mid, pos, nrm, col)
					out.append_array([a, x, z, x, b, y, z, y, c, x, y, z])
				_:
					# Deux arêtes coupées : on tourne le triangle pour que le sommet commun soit A.
					var r := 0
					if m == 3:
						r = 1
					elif m == 6:
						r = 2
					var v0 := a
					var v1 := b
					var v2 := c
					if r == 1:
						v0 = b
						v1 = c
						v2 = a
					elif r == 2:
						v0 = c
						v1 = a
						v2 = b
					var x := _mid(v0, v1, mid, pos, nrm, col)
					var z := _mid(v2, v0, mid, pos, nrm, col)
					# Le quadrilatère x, v1, v2, z est coupé selon sa plus courte diagonale.
					if pos[x].distance_squared_to(pos[v2]) <= pos[v1].distance_squared_to(pos[z]):
						out.append_array([v0, x, z, x, v1, v2, x, v2, z])
					else:
						out.append_array([v0, x, z, x, v1, z, v1, v2, z])
		idx = out
		if not any:
			break
	var res := []
	res.resize(Mesh.ARRAY_MAX)
	res[Mesh.ARRAY_VERTEX] = pos
	res[Mesh.ARRAY_NORMAL] = nrm
	res[Mesh.ARRAY_COLOR] = col
	res[Mesh.ARRAY_INDEX] = idx
	return res


## Sommet au milieu de l'arête a-b (créé une seule fois par arête).
static func _mid(a: int, b: int, cache: Dictionary, pos: PackedVector3Array, nrm: PackedVector3Array, col: PackedColorArray) -> int:
	var key := (a << 21 | b) if a < b else (b << 21 | a)
	var j: int = cache.get(key, -1)
	if j >= 0:
		return j
	j = pos.size()
	cache[key] = j
	pos.append((pos[a] + pos[b]) * 0.5)
	var n := nrm[a] + nrm[b]
	nrm.append(n.normalized() if n.length_squared() > 1e-8 else nrm[a])
	col.append(col[a].lerp(col[b], 0.5))
	return j
