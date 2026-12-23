class_name CarGlass
extends RefCounted
## Vitres d'un modèle (jeu web : gPanes, glassHit et glassOut de docs/index.html) : chaque morceau de verre d'un seul
## tenant est une vitre, avec son propre état. Pare-brise feuilleté : toile d'araignée puis trou ; vitre trempée : elle
## éclate d'un coup et il ne reste que des éclats au cadre (shaders/car_glass.gdshaderinc).

const MAX := 24          # vitres suivies par voiture (uniforme pn)


## Prépare les vitres du maillage src (repère du véhicule par xf) et les ajoute à panes : {c centre, n normale, u, v axes,
## h demi-tailles, k genre, lo, hi}. Rend le maillage avec UV = position dans le plan de la vitre (m) et UV2 = [vitre × 4 +
## genre (0 trempée à côté des places avant, 1 feuilletée, 2 trempée et teintée derrière, 3 cache de phare, jamais brisé), distance au cadre (m)]. edge > 0 : affine le maillage.
static func prepare(src: Mesh, xf: Transform3D, m: Dictionary, panes: Array[Dictionary], edge := 0.0) -> Mesh:
	if src == null or src.get_surface_count() != 1:
		return src
	var arr := src.surface_get_arrays(0)
	var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nv := V.size()
	if arr[Mesh.ARRAY_INDEX] == null:
		arr[Mesh.ARRAY_INDEX] = PackedInt32Array(range(nv))
	var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var P := xf * V
	# Sommets soudés à 2 mm, puis morceaux d'un seul tenant.
	var par := PackedInt32Array()
	par.resize(nv)
	var pk := {}
	for i in nv:
		var key := Vector3i((P[i] * 500.0).round())
		var j: int = pk.get(key, -1)
		if j < 0:
			pk[key] = i
			par[i] = i
		else:
			par[i] = j
	var wd := par.duplicate()
	for t in range(0, I.size(), 3):
		for e in 2:
			var a := _root(par, wd[I[t]])
			var b := _root(par, wd[I[t + 1 + e]])
			if a != b:
				par[b] = a
	var comp := {}
	for t in range(0, I.size(), 3):
		var r := _root(par, wd[I[t]])
		if not comp.has(r):
			comp[r] = []
		(comp[r] as Array).append(t)
	var L: Array[Dictionary] = []
	for r: int in comp:
		var n := Vector3.ZERO
		var lo := Vector3.ONE * 1e9
		var hi := -lo
		var ed := {}
		var vs := {}
		for t: int in comp[r]:
			n -= (P[I[t + 1]] - P[I[t]]).cross(P[I[t + 2]] - P[I[t]])      # faces avant dans le sens des aiguilles
			for q in 3:
				var i := wd[I[t + q]]
				var j := wd[I[t + (q + 1) % 3]]
				var k := Vector2i(mini(i, j), maxi(i, j))
				ed[k] = int(ed.get(k, 0)) + 1
				vs[I[t + q]] = true
				lo = lo.min(P[I[t + q]])
				hi = hi.max(P[I[t + q]])
		L.append({"n": n.normalized() if n.length_squared() > 1e-12 else Vector3.UP, "a": n.length() * 0.5, "lo": lo, "hi": hi, "ed": ed, "vs": vs})
	var zwf := float(m.get("zWF", 0.6))
	var belt: Variant = m.get("belt")
	var ws := 0.0
	for o in L:
		var n: Vector3 = o["n"]
		if n.z > 0.25 and absf(n.x) < 0.5 and (o["lo"] as Vector3).z < zwf + 0.4:
			ws = maxf(ws, o["a"])
	# Bas du pare-brise : une vitre latérale qui l'atteint à 41 cm près est à côté des places avant.
	var zp := 1e9
	for o in L:
		var n: Vector3 = o["n"]
		if n.z > 0.25 and absf(n.x) < 0.5 and (o["lo"] as Vector3).z < zwf + 0.4 and float(o["a"]) > ws * 0.45:
			zp = minf(zp, (o["lo"] as Vector3).z)
	L.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["a"] > b["a"])
	var uv := PackedVector2Array()
	uv.resize(nv)
	var uv2 := PackedVector2Array()
	uv2.resize(nv)
	uv2.fill(Vector2(3.0, 0.0))
	for o in L:
		var n: Vector3 = o["n"]
		var lo: Vector3 = o["lo"]
		var hi: Vector3 = o["hi"]
		var c := (lo + hi) * 0.5
		var side := absf(n.x) > 0.6
		var u := Vector3(0, 0, 1) if side else Vector3(1, 0, 0)
		u = (u - n * u.dot(n)).normalized()
		var v := n.cross(u)
		if v.y < 0.0:
			v = -v
		var cap: bool = panes.size() >= MAX or lo.z > zwf + 0.75 \
			or (belt != null and c.y < minf(belt[0], belt[1]) - 0.12 and float(o["a"]) < 0.2)
		var kind := 3
		if not cap:
			if not side and n.z > 0.25 and float(o["a"]) > ws * 0.45:
				kind = 1
			else:
				kind = 0 if side and hi.z > zp - 0.41 else 2
		var id := 0 if cap else panes.size()
		var bs: Array[PackedVector2Array] = []
		for k: Vector2i in o["ed"]:
			if o["ed"][k] == 1:
				var a := P[k.x] - c
				var b := P[k.y] - c
				bs.append(PackedVector2Array([Vector2(a.dot(u), a.dot(v)), Vector2(b.dot(u), b.dot(v))]))
		var h := Vector2.ZERO
		var far := 0.0
		for i: int in o["vs"]:
			var d := P[i] - c
			var q := Vector2(d.dot(u), d.dot(v))
			h = h.max(q.abs())
			var dm := 9.0
			for b in bs:
				dm = minf(dm, q.distance_squared_to(Geometry2D.get_closest_point_to_segment(q, b[0], b[1])))
			dm = sqrt(dm)
			far = maxf(far, dm)
			uv[i] = q
			uv2[i] = Vector2(id * 4 + kind, dm)
		if far < 0.05:           # vitre sans sommet au milieu : pas de liseré possible
			for i: int in o["vs"]:
				uv2[i].y = 0.3
		if not cap:
			panes.append({"c": c, "n": n, "u": u, "v": v, "h": h, "k": kind, "lo": lo, "hi": hi})
	arr[Mesh.ARRAY_TANGENT] = null
	if edge > 0.0:
		# Deux passages identiques : les couleurs, puis nos valeurs à leur place (interpolées aux nouveaux sommets).
		if arr[Mesh.ARRAY_COLOR] == null:
			var w := PackedColorArray()
			w.resize(nv)
			w.fill(Color.WHITE)
			arr[Mesh.ARRAY_COLOR] = w
		var a2 := arr.duplicate()
		a2[Mesh.ARRAY_VERTEX] = V.duplicate()            # refine allonge ces tableaux sur place
		a2[Mesh.ARRAY_NORMAL] = (arr[Mesh.ARRAY_NORMAL] as PackedVector3Array).duplicate()
		var cc := PackedColorArray()
		for i in nv:
			cc.append(Color(uv[i].x, uv[i].y, uv2[i].x, uv2[i].y))
		a2[Mesh.ARRAY_COLOR] = cc
		arr = BodyMesh.refine(arr, edge)
		cc = BodyMesh.refine(a2, edge)[Mesh.ARRAY_COLOR]
		uv.resize(cc.size())
		uv2.resize(cc.size())
		for i in cc.size():
			uv[i] = Vector2(cc[i].r, cc[i].g)
			uv2[i] = Vector2(cc[i].b, cc[i].a)
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return out


static func _root(par: PackedInt32Array, i: int) -> int:
	while par[i] != i:
		i = par[i]
	return i


## Habitacle calculé derrière les vitres : [demi-largeur, bas et haut des vitres, arrière] et [avant, bout arrière des vitres
## latérales, lunette ou non].
static func cabin(panes: Array[Dictionary]) -> Array:
	var lo := Vector3.ONE * 9.0
	var hi := -lo
	var w := 0.0
	var zs := 9.0
	var rear := 0.0
	for o in panes:
		var n: Vector3 = o["n"]
		lo = lo.min(o["lo"])
		hi = hi.max(o["hi"])
		w = maxf(w, maxf(absf((o["lo"] as Vector3).x), absf((o["hi"] as Vector3).x)))
		if absf(n.x) > 0.6:
			zs = minf(zs, (o["lo"] as Vector3).z)
		elif n.z < -0.2:
			rear = 1.0
	return [Vector4(w, lo.y, hi.y, lo.z), Vector3(hi.z, zs, rear)]
