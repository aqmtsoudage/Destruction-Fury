class_name WheelMesh
## Maillages d'une roue (axe le long de X), repris de Car.build du jeu web (wheelGeo, l. 1574) :
## - pneu : profil tourné sur 32 segments, épaulements arrondis (rayon min(0,08 ; 0,2 r)),
##   flancs jusqu'à la jante (0,6 r) ; texture : bande de roulement entre v = 0,3 et 0,7,
##   flancs de 0 à 0,3 et de 0,7 à 1 ;
## - jante : cylindre de rayon 0,6 r et de largeur 0,8 de celle du pneu (rim_a + rim_n) ;
## - moyeu : cylindre chromé (0,16 r à 0,2 r) ;
## - clous (garage Fury) : 14 x 2 petits cônes en quinconce ;
## - rendu Compatibilité (navigateur, téléphone) : les trous de la jante sont de vrais vides
##   (car_metal.gdshader) et on voit derrière un disque de frein strié et un étrier (disc, caliper).
## Les maillages sont mis en cache par taille de roue et par jante propre au véhicule (clé « rim »).

const SEG := 32

static var _cache := {}


## {tire, rim, hub} pour une roue de rayon r et de largeur w.
## rk : rayon de la jante / rayon du pneu (taille de jante du vrai véhicule).
## own : jante propre au véhicule (CarMats.rim_own), vide pour la jante commune.
## relief : profil de la jante en relief (métadonnée « rimp »), vide pour la jante plate et son moyeu.
static func parts(r: float, w: float, rk := 0.6, own := "", relief: Array = []) -> Dictionary:
	var key := "%.3f_%.3f_%.3f%s%s" % [r, w, rk, own, "" if relief.is_empty() else "+"]
	if _cache.has(key):
		return _cache[key]
	var hw := w * 0.5
	var c := minf(0.08, r * 0.2)
	var r0 := r * rk
	# Profil (rayon, position le long de l'axe) du jeu web.
	var prof: Array[Vector2] = [Vector2(r0, -hw * 0.86)]
	for i in 6:
		var a := -PI * 0.5 + i / 5.0 * PI * 0.5
		prof.append(Vector2(r - c + cos(a) * c, -hw + c + sin(a) * c))
	for i in 6:
		var a := i / 5.0 * PI * 0.5
		prof.append(Vector2(r - c + cos(a) * c, hw - c + sin(a) * c))
	prof.append(Vector2(r0, hw * 0.86))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var np := prof.size()
	# Normales du profil : moyenne des normales des deux segments voisins (vers l'extérieur).
	var pn: Array[Vector2] = []
	for j in np:
		var nn := Vector2.ZERO
		if j > 0:
			var d := prof[j] - prof[j - 1]
			nn += Vector2(d.y, -d.x).normalized()
		if j < np - 1:
			var d := prof[j + 1] - prof[j]
			nn += Vector2(d.y, -d.x).normalized()
		pn.append(nn.normalized())
	for i in SEG + 1:
		var ph := TAU * i / SEG
		var cs := cos(ph)
		var sn := sin(ph)
		for j in np:
			var p := prof[j]
			var rho := p.x
			var v: float
			if rho >= r - c - 0.002:
				v = 0.3 + 0.4 * (p.y + hw) / (2.0 * hw)
			elif p.y < 0.0:
				v = 0.3 * clampf((rho - r0) / (r - c - r0), 0.0, 1.0)
			else:
				v = 1.0 - 0.3 * clampf((rho - r0) / (r - c - r0), 0.0, 1.0)
			st.set_uv(Vector2(float(i) / SEG, 1.0 - v))
			# p.x = rayon (radial, vers l'extérieur), p.y = position le long de l'axe X.
			st.set_normal(Vector3(pn[j].y, pn[j].x * cs, pn[j].x * sn).normalized())
			st.add_vertex(Vector3(p.y, rho * cs, rho * sn))
	for i in SEG:
		for j in np - 1:
			var a0 := i * np + j
			var b0 := (i + 1) * np + j
			_quad_idx(st, a0, b0, b0 + 1, a0 + 1)
	st.generate_tangents()
	# Même profil/sommets, normales, UV et tangentes ; seule l'indexation des
	# segments angulaires est allégée loin de la caméra par le LOD natif Godot.
	# La silhouette à 16 segments s'écarte au plus de r*(1-cos(PI/16)).
	# Seuil volontairement plus conservateur que cet écart (estimation écran).
	var far_idx := PackedInt32Array()
	for i in range(0, SEG, 2):
		for j in np - 1:
			var a0 := i * np + j
			var b0 := (i + 2) * np + j
			far_idx.append_array([a0, b0 + 1, b0, a0, a0 + 1, b0 + 1])
	var tire := ArrayMesh.new()
	tire.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays(), [], {maxf(0.035, r * 0.07): far_idx})
	tire.surface_set_material(0, CarMats.tire())

	var rim := _cyl(r0, r0, w * 0.8, 20, true)
	rim.surface_set_material(0, CarMats.rim_shiny(false) if own.is_empty() else CarMats.shiny(CarMats.rim_own(own)))
	var hub := _cyl(r * 0.2, r * 0.16, w * 0.84 + 0.03, 10, false)
	hub.surface_set_material(0, CarMats.shiny(CarMats.chrome(false)))
	var out := {"tire": tire, "rim": rim, "hub": hub}
	if not relief.is_empty():
		out["rim"] = _relief(relief, r0)
		(out["rim"] as ArrayMesh).surface_set_material(0, rim.surface_get_material(0))
		out.erase("hub")
	if Reflections.env_k() > 0.0 and own.is_empty():
		# Disque de frein au milieu de la roue (on le voit par les trous des deux côtés) et étrier.
		var disc := _cyl(r0 * 0.78, r0 * 0.78, maxf(0.02, w * 0.09), 28, true)
		disc.surface_set_material(0, CarMats.brake_disc())
		out["disc"] = disc
		var bm := BoxMesh.new()
		bm.size = Vector3(w * 0.34, r * 0.17, r * 0.27)
		bm.material = CarMats.caliper()
		out["caliper"] = bm
	_cache[key] = out
	return out


## Jante en relief : profil de révolution [rayon, position le long de l'axe], en rayons de jante, du centre du côté
## visible (+x) au côté caché. La texture cuite de face s'y projette. De loin, un secteur sur deux.
static func _relief(prof: Array, r0: float) -> ArrayMesh:
	var np := prof.size()
	var pts: Array[Vector2] = []
	for j in np:
		var q: Array = prof[np - 1 - j]
		pts.append(Vector2(float(q[0]), float(q[1])) * r0)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in SEG + 1:
		var ph := TAU * i / SEG
		var cs := cos(ph)
		var sn := sin(ph)
		for j in np:
			var nn := Vector2.ZERO
			for k in [j - 1, j]:
				if k >= 0 and k < np - 1:
					var d: Vector2 = pts[k + 1] - pts[k]
					nn += Vector2(d.y, -d.x).normalized()
			nn = nn.normalized()
			st.set_uv(Vector2(0.5 + cs * pts[j].x / r0 * 0.5, 0.5 + sn * pts[j].x / r0 * 0.5))
			st.set_normal(Vector3(nn.y, nn.x * cs, nn.x * sn).normalized())
			st.add_vertex(Vector3(pts[j].y, pts[j].x * cs, pts[j].x * sn))
	for i in SEG:
		for j in np - 1:
			_quad_idx(st, i * np + j, (i + 1) * np + j, (i + 1) * np + j + 1, i * np + j + 1)
	var far_idx := PackedInt32Array()
	for i in range(0, SEG, 2):
		for j in np - 1:
			var a0 := i * np + j
			var b0 := (i + 2) * np + j
			far_idx.append_array([a0, b0 + 1, b0, a0, a0 + 1, b0 + 1])
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays(), [], {maxf(0.03, r0 * 0.08): far_idx})
	return out


## Quadrilatère par indices de sommets (a, b, c, d dans un sens quelconque) : l'ordre est
## choisi par add_index pour que la face avant regarde dehors (sens horaire pour Godot).
static func _quad_idx(st: SurfaceTool, a: int, b: int, c: int, d: int) -> void:
	# Le profil va de -x vers +x en passant par l'extérieur et phi tourne de y vers z : vu de
	# dehors, a -> b -> c est dans le sens antihoraire ; Godot veut le sens horaire.
	st.add_index(a)
	st.add_index(c)
	st.add_index(b)
	st.add_index(a)
	st.add_index(d)
	st.add_index(c)


## Cylindre d'axe X (rayon r_neg côté -x, r_pos côté +x), fermé, de longueur h.
## Les fonds portent la texture en entier (cap de CylinderGeometry du jeu web).
static func _cyl(r_pos: float, r_neg: float, h: float, seg: int, uv_caps: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var x0 := -h * 0.5
	var x1 := h * 0.5
	var slope := (r_neg - r_pos) / h
	for i in seg:
		var a0 := TAU * i / seg
		var a1 := TAU * (i + 1) / seg
		var d0 := Vector3(0.0, cos(a0), sin(a0))
		var d1 := Vector3(0.0, cos(a1), sin(a1))
		var n0 := (d0 + Vector3(slope, 0, 0)).normalized()
		var n1 := (d1 + Vector3(slope, 0, 0)).normalized()
		var p00 := Vector3(x0, 0, 0) + d0 * r_neg
		var p01 := Vector3(x1, 0, 0) + d0 * r_pos
		var p10 := Vector3(x0, 0, 0) + d1 * r_neg
		var p11 := Vector3(x1, 0, 0) + d1 * r_pos
		_tri(st, p00, n0, Vector2(float(i) / seg, 1.0), p10, n1, Vector2(float(i + 1) / seg, 1.0), p11, n1, Vector2(float(i + 1) / seg, 0.0))
		_tri(st, p00, n0, Vector2(float(i) / seg, 1.0), p11, n1, Vector2(float(i + 1) / seg, 0.0), p01, n0, Vector2(float(i) / seg, 0.0))
		# Fonds.
		for s in [-1.0, 1.0]:
			var x: float = x1 if s > 0.0 else x0
			var rr: float = r_pos if s > 0.0 else r_neg
			var n := Vector3(s, 0, 0)
			var q0 := Vector3(x, 0, 0) + d0 * rr
			var q1 := Vector3(x, 0, 0) + d1 * rr
			var u0 := Vector2(0.5 + 0.5 * d0.z, 0.5 + 0.5 * d0.y * s) if uv_caps else Vector2.ZERO
			var u1 := Vector2(0.5 + 0.5 * d1.z, 0.5 + 0.5 * d1.y * s) if uv_caps else Vector2.ZERO
			_tri(st, Vector3(x, 0, 0), n, Vector2(0.5, 0.5), q0, n, u0, q1, n, u1)
	if uv_caps:
		st.generate_tangents()
	return st.commit()


## Triangle dont la face avant regarde du côté des normales (ordre corrigé au besoin).
static func _tri(st: SurfaceTool, p0: Vector3, n0: Vector3, u0: Vector2, p1: Vector3, n1: Vector3, u1: Vector2, p2: Vector3, n2: Vector3, u2: Vector2) -> void:
	var fn := (p1 - p0).cross(p2 - p0)
	var pts := [[p0, n0, u0], [p1, n1, u1], [p2, n2, u2]]
	if fn.dot(n0 + n1 + n2) > 0.0:
		pts = [pts[0], pts[2], pts[1]]       # Godot : sens horaire vu de devant
	for v in pts:
		st.set_normal(v[1])
		st.set_uv(v[2])
		st.add_vertex(v[0])


## Version d'une roue d'épave sur téléphone (CarWreck), gardée avec le maillage d'origine : pneu en 16 pans et trois bandes
## (96 triangles au lieu de 832), jante et moyeu en moins de pans ; mêmes textures.
static func light(m: Mesh) -> Mesh:
	if m == null or not m is ArrayMesh or m.get_surface_count() != 1:
		return m
	if m.has_meta("epave"):
		return m.get_meta("epave")
	var o: Mesh = m
	var a := m.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	if a[Mesh.ARRAY_INDEX] != null and v.size() % (SEG + 1) == 0:
		# Profil tourné : un pan sur deux, quatre à cinq points du profil.
		var np := v.size() / (SEG + 1)
		var rows := [0, 3, 10, 13] if np == 14 else range(0, np)
		if np != 14 and np > 5:
			rows = range(5).map(func(i: int) -> int: return roundi(i * (np - 1) / 4.0))
		var id := PackedInt32Array()
		for i in range(0, SEG, 2):
			for j in rows.size() - 1:
				var a0: int = i * np + rows[j]
				var a1: int = i * np + rows[j + 1]
				id.append_array([a0, a1 + 2 * np, a0 + 2 * np, a0, a1, a1 + 2 * np])
		o = ArrayMesh.new()
		(o as ArrayMesh).add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, CarWreck.pack(a, id))
	elif a[Mesh.ARRAY_INDEX] == null and v.size() % 12 == 0 and v.size() >= 120:
		# Cylindre fermé (_cyl) : rayons relevés aux deux bouts.
		var b := m.get_aabb()
		var r0 := 0.0
		var r1 := 0.0
		for p in v:
			var r := Vector2(p.y, p.z).length()
			if p.x > 0.0:
				r1 = maxf(r1, r)
			else:
				r0 = maxf(r0, r)
		o = _cyl(r1, r0, b.size.x, 12 if v.size() >= 240 else 6, a[Mesh.ARRAY_TANGENT] != null)
	if o != m:
		(o as ArrayMesh).surface_set_material(0, m.surface_get_material(0))
	m.set_meta("epave", o)
	return o


## Clous du garage Fury (mkStuds) : 14 x 2 cônes (r 0,032, h 0,1) en quinconce.
static func studs(r: float, w: float) -> ArrayMesh:
	var key := "studs_%.3f_%.3f" % [r, w]
	if _cache.has(key):
		return _cache[key]
	var k := KitMesh.new()
	var n := 14
	for i in n:
		for xo in [-w * 0.22, w * 0.22]:
			var a := (i + (0.5 if xo > 0.0 else 0.0)) / n * TAU
			var d := Vector3(0.0, cos(a), sin(a))
			k.cone(Vector3(xo, 0.0, 0.0) + d * (r - 0.02), d, 0.032, 0.0, 0.1, KitMesh.STEEL, 5)
	var m := k.commit()
	m.surface_set_material(0, CarMats.steel())
	_cache[key] = m
	return m
