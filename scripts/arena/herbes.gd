class_name Herbes
extends Node3D
## Banque d'herbes et semoir (guides/herbes.md) : pose les plants de assets/herbes/plan_<arène>.bin, écrits par
## tools/herbes_plan.py d'après sa table ZONES, les mêmes que le jeu web (HERBES dans docs/index.html).
## Le semoir écarte seul les plants sur le goudron, l'eau, la roche, les murs, les objets et les départs, et les pose sur le
## relief. Par carrés de CHUNK m, un MultiMesh par plante et par variante : maillage du réglage de près, 4 triangles au loin,
## densité réduite avec la distance (loi de tuftOrd). Les plantes de plus de 40 cm se couchent au passage des voitures jusqu'au
## match suivant, sans collision. Une arène sans semis ne charge rien (present).

const NOMS := ["oyats", "herbe_haute", "herbe_seche", "pelouse", "mais", "mais_sec", "ble", "coquelicots", "fleurs_champs",
	"roseaux", "fougeres", "mauvaises_herbes"]
const DIR := "res://assets/herbes/"
const PELOUSE := 3             # rang de la pelouse dans NOMS : elle s'use sous les roues (shaders/herbes.gdshader)
const CELL := 2.0              # cases de la grille de recherche (m)

static var dossier := DIR      # dossier des semis (les bancs d'essai le changent)

var arena: Arena
var refus := {}                # motif (1 goudron, 2 eau, 3 roche ou pente, 4 objet, 5 mur) -> nombre
var plants: Array[Plant] = []
var _lots: Array[Lot] = []
var _grid := {}                # Vector2i -> Array[Plant]
var _mats: Dictionary = {}     # plante -> ShaderMaterial
var _rt: Image                 # goudron (tarFn du jeu web), 4 pixels par mètre (canal G)
var _tel := false
var _tick := 0
var _wind := -1.0


class Plant:
	var p: Vector3
	var t := 0
	var v := 0
	var s := 1.0               # taille
	var r := 0.0               # emprise (m)
	var h := 0.0               # hauteur (m)
	var cap := 0.0
	var couche := false
	var cache := false         # sur un départ ou un objet de ce match
	var lot: Lot
	var i := 0
	var libre := false         # plant du décor, hors du sol peint : hauteur donnée par le semis
	var n := Vector3.UP        # pelouse : normale du terrain


class Lot:
	var mi: MultiMeshInstance3D
	var pres: Mesh
	var serre := false      # pelouse de Pacific Fury
	var loin: Mesh
	var c := Vector2.ZERO
	var r := 0.0
	var n := 0
	var l: Array[Plant] = []


static func chemin(kind: int) -> String:
	return dossier.path_join("plan_%d.bin" % kind)


## L'arène a-t-elle un semis ?
static func present(kind: int) -> bool:
	return FileAccess.file_exists(chemin(kind))


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Semis"


func _ready() -> void:
	_tel = Quality._phone() or Phone.app()
	if not (arena.kind in [Arena.ALASKA, Arena.COTE, Arena.CITY, Arena.VOLCAN]):
		_rt = (load("res://assets/arenas/ground/%s_rt.webp" % Arena.FILES[arena.kind]) as Texture2D).get_image()
		if _rt.is_compressed():
			_rt.decompress()
	_batir(FileAccess.get_file_as_bytes(chemin(arena.kind)))
	_rt = null


# ---------------------------------------------------------------- semis

func _batir(b: PackedByteArray) -> void:
	var lv := mini(Quality.level(), 1) if _tel else Quality.level()
	var tz := 12.0 if _tel else 22.0
	var geos := {}             # plante -> {"m": {nom: Mesh}, "e": extras}
	var lots := {}
	for i in b.decode_u32(4):
		var o := 8 + i * 10
		var x := b.decode_s16(o) / 100.0
		var z := b.decode_s16(o + 2) / 100.0
		var t := b[o + 4]
		var v := b[o + 5]
		if not geos.has(t):
			geos[t] = _modele(NOMS[t], t == PELOUSE and arena.kind == Arena.COTE)
		var e: Dictionary = geos[t]["e"]
		var haut := float(e["haut"])
		var s := b[o + 7] / 100.0
		var libre := b[o + 8] & 4 != 0      # plant du décor, hauteur donnée ; 8 : accepte la pente
		var m := 0 if libre else interdit(x, z, float(e["rayon"]) * s * 0.5, b[o + 8] & 2 != 0, b[o + 8] & 8 != 0)
		if m > 0:
			refus[m] = int(refus.get(m, 0)) + 1
			continue
		# Plants hauts dans l'enceinte : éclaircis et rabaissés, sauf si la zone les laisse cacher une voiture.
		if b[o + 8] & 5 == 0 and haut * s >= 0.9 and arena.asdf(x, z) < 0.0:
			if (((i + 1) * 2654435761 & 0xFFFFFFFF) >> 8) % 100 < 45:
				continue
			s = minf(s, 0.9 / haut)
		var q := Plant.new()
		q.p = Vector3(x, ((b[o + 8] >> 4) * 256 + b[o + 9]) / 100.0 if libre else arena.height_at(x, z) - 0.03, z)
		q.libre = libre
		if t == PELOUSE and not libre:
			q.n = Vector3(arena.height_at(x - 0.4, z) - arena.height_at(x + 0.4, z), 0.8, arena.height_at(x, z - 0.4) - arena.height_at(x, z + 0.4)).normalized()
		q.t = t
		q.v = v
		q.s = s
		q.r = float(e["rayon"]) * s
		q.h = haut * s
		q.cap = b[o + 6] / 256.0 * TAU
		plants.append(q)
		# Pacific Fury : plants épars sur toute la côte, grands carrés (même règle que le jeu web).
		var c0 := tz if arena.kind != Arena.COTE else 10.0 if t == PELOUSE else 64.0
		var k := Vector4i(t, v, floori(x / c0), floori(z / c0))
		if not lots.has(k):
			lots[k] = Lot.new()
		(lots[k] as Lot).l.append(q)
		var c := Vector2i(floori(x / CELL), floori(z / CELL))
		if not _grid.has(c):
			_grid[c] = []
		(_grid[c] as Array).append(q)
	for k: Vector4i in lots:
		_lot(lots[k], geos[k.x], k.x, k.y, lv)
	match_neuf([])


## Maillages d'une plante : { "m": {v0l0 … v3l4}, "e": {haut, rayon, vent, trans} }. Repris sans les versions réduites que
## l'import de Godot fabrique : elles troueraient les cartes. sans_disque (Pacific Fury) : la touffe vue de dessus, à plat, double le
## tapis d'herbe du sol ; elle y dessinait des feuilles rondes.
static func _modele(nom: String, sans_disque := false) -> Dictionary:
	var out := {}
	var e := {}
	var sc: Node = (load(DIR + nom + ".glb") as PackedScene).instantiate()
	for n: Node in sc.find_children("v?l?", "MeshInstance3D", true, false):
		var m := ArrayMesh.new()
		var ar := (n as MeshInstance3D).mesh.surface_get_arrays(0)
		if sans_disque:
			var v: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
			var i: PackedInt32Array = ar[Mesh.ARRAY_INDEX]
			var o := PackedInt32Array()
			for k in range(0, i.size(), 3):
				var a := v[i[k]].y
				var b := v[i[k + 1]].y
				var c := v[i[k + 2]].y
				if maxf(a, maxf(b, c)) - minf(a, minf(b, c)) > 0.01:
					o.append_array([i[k], i[k + 1], i[k + 2]])
			ar[Mesh.ARRAY_INDEX] = o
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
		out[String(n.name)] = m
		e = n.get_meta("extras", e)
	sc.free()
	return {"m": out, "e": e}


func _lot(lo: Lot, geo: Dictionary, t: int, v: int, lv: int) -> void:
	lo.pres = geo["m"]["v%dl%d" % [v, lv]]
	lo.serre = t == PELOUSE and arena.kind == Arena.COTE
	lo.loin = geo["m"]["v%dl4" % v]
	lo.n = lo.l.size()
	var bb := AABB(lo.l[0].p, Vector3.ZERO)
	for q in lo.l:
		bb = bb.expand(q.p)
	lo.c = Vector2(bb.get_center().x, bb.get_center().z)
	lo.r = Vector2(bb.size.x, bb.size.z).length() * 0.5
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = lo.pres
	mm.instance_count = lo.n
	lo.mi = MultiMeshInstance3D.new()
	lo.mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	lo.mi.multimesh = mm
	lo.mi.material_override = _mat(t, geo["e"])
	lo.mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lo.mi.custom_aabb = bb.grow(float(geo["e"]["haut"]) * 1.4 + 0.5)
	add_child(lo.mi)
	for i in lo.n:
		lo.l[i].lot = lo
		lo.l[i].i = i
	_lots.append(lo)


func _mat(t: int, e: Dictionary) -> ShaderMaterial:
	if _mats.has(t):
		return _mats[t]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/herbes.gdshader")
	m.set_shader_parameter("atlas", _atlas("512" if Quality.level() == 0 or Quality.value("tx") == 0 else "1k" if _tel or Quality.level() < 2 else "2k"))
	m.set_shader_parameter("sol_col", arena.marks.col_tex)
	m.set_shader_parameter("g_origin", Vector2(arena.data.origin_x, arena.data.origin_z))
	m.set_shader_parameter("g_size", Vector2(arena.data.cells_x, arena.data.cells_z))
	# Pacific Fury : soleil deux fois plus rasant ; la pelouse, elle, prend le ton du tapis d'herbe du sol.
	m.set_shader_parameter("clarte", Vector3.ONE if arena.kind != Arena.COTE else Vector3(0.72, 0.63, 0.72) if t == PELOUSE else Vector3.ONE * 1.8)
	if t == PELOUSE and arena.kind == Arena.COTE:      # pied à la couleur moyenne du tapis d'herbe (HB_TAP du jeu web)
		m.set_shader_parameter("tapis", Vector4(0.045, 0.072, 0.01, 1.0))
	if t == PELOUSE and arena.marks.dep_tex:
		m.set_shader_parameter("use_on", true)
		m.set_shader_parameter("rut_tex", arena.marks.dep_tex)
		m.set_shader_parameter("flat_mask", arena.marks.flat_tex)
	for k: String in ["haut", "vent", "trans"]:
		m.set_shader_parameter(k, float(e[k]))
	_mats[t] = m
	return m


## Atlas avec ses niveaux de détail (l'import par défaut n'en fabrique pas).
static func _atlas(n: String) -> ImageTexture:
	var im := (load(DIR + "atlas_%s.webp" % n) as Texture2D).get_image()
	if im.is_compressed():
		im.decompress()
	if not im.has_mipmaps():
		im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


## Motif de refus d'un pied d'emprise r (0 : bon), le même que « interdit » du jeu web.
func interdit(x: float, z: float, r: float, goudron := false, pente := false) -> int:
	if not goudron:
		for d: Vector2 in [Vector2.ZERO, Vector2(r, 0.0), Vector2(-r, 0.0), Vector2(0.0, r), Vector2(0.0, -r)]:
			if _tar(x + d.x, z + d.y) > 0.4:
				return 1
	var k := arena.kind
	if (k == Arena.COTE and z - CoteData.shore_z(x) < 3.0) or (k == Arena.MAIS and MaisData.pond_edge(x, z) < 0.4) \
			or (k == Arena.ALASKA and (AlaskaData.thin_d(x, z) > -0.6 or arena.ice_at(x, z) > 0.5)) or (k == Arena.BOIS and BoisData.water(x, z, arena.height_at(x, z)) > -0.12):
		return 2
	if (k == Arena.VOLCAN and _tar(x, z) > 0.35 * 0.85) or not pente and Vector2(arena.height_at(x + 0.5, z) - arena.height_at(x - 0.5, z),
			arena.height_at(x, z + 0.5) - arena.height_at(x, z - 0.5)).length() > 0.7:
		return 3
	for o in arena.obstacles:
		if Vector2(x - o.x, z - o.y).length() < o.z + r * 0.6:
			return 4
	for b: PackedVector2Array in arena.blocks:
		if Arena.poly_sd(b, x, z) < r + 0.3:
			return 5
	return 5 if absf(arena.asdf(x, z)) < r + 0.3 else 0


func _tar(x: float, z: float) -> float:
	var k := arena.kind
	if k == Arena.ALASKA:
		return 0.0
	if k == Arena.CITY:      # l'image met 0 sous les îlots, tarFn 1 partout
		return 1.0
	if k == Arena.VOLCAN:
		return 0.85 * _dalle(x, z)
	if k == Arena.COTE:
		return arena.tar_at(x, z)
	var d := arena.data
	return _rt.get_pixel(clampi(int((x + d.origin_x) * 4.0), 0, _rt.get_width() - 1), clampi(int((z + d.origin_z) * 4.0), 0, _rt.get_height() - 1)).g


## Dalle de roche du volcan, 0 à 1 (voSl du jeu web).
func _dalle(x: float, z: float) -> float:
	var q := VolcanData.KICK
	var u: float = (x - q[0]) * q[2] + (z - q[1]) * q[3]
	var v: float = (x - q[0]) * q[3] - (z - q[1]) * q[2]
	var a := x * 0.05 + 8.4
	var b := z * 0.05 + 2.6
	var f := ArenaGrass._vnoise(a, b) * 0.55 + ArenaGrass._vnoise(a * 2.1 + 7.3, b * 2.1 + 3.1) * 0.28 + ArenaGrass._vnoise(a * 4.3 + 11.7, b * 4.3 + 5.9) * 0.17
	var k := maxf(smoothstep(0.55, 0.66, f) * (1.0 - smoothstep(-5.0, -1.0, arena.sdf(x, z))),
		(1.0 - smoothstep(6.0, 9.5, absf(v))) * smoothstep(-18.0, -13.0, u) * (1.0 - smoothstep(2.0, 7.0, u)))
	for r: Array in VolcanData.ROCKS:
		k = maxf(k, 1.0 - smoothstep(r[2] + 0.5, r[2] + 3.0, Vector2(x - r[0], z - r[1]).length()))
	var t := VolcanData.TUN
	return maxf(k, 0.7 * smoothstep(t[4] - 6.0, t[4], z) * (1.0 - smoothstep(t[5], t[5] + 6.0, z)) * (1.0 - smoothstep(t[6] + 0.5, t[6] + 3.0, absf(x - VolcanData.tun_x(z)))))


# ---------------------------------------------------------------- match

## Nouveau match : tous les plants debout, sauf sous les départs (x, z, cap) et les objets ; sol assombri sous chaque pied.
## À appeler après Arena.clear_marks, qui rend sa peinture au sol.
func match_neuf(departs: Array[Vector3]) -> void:
	var gene: Array[Vector3] = []
	for s in departs:
		gene.append(Vector3(s.x, s.y, 3.4))
	if arena.props:
		for c in arena.props.get_children():
			if c is ArenaProps.Prop:
				var q := (c as Node3D).global_position
				var r := 0.5
				for f: Node in c.find_children("*", "CollisionShape3D", false, false):
					var t := (f as CollisionShape3D).shape.get_debug_mesh().get_aabb().size
					r = maxf(r, maxf(t.x, t.z) * 0.5)
				gene.append(Vector3(q.x, q.z, r))
	var sol: Array[Vector3] = []
	for lo in _lots:
		for q in lo.l:
			q.couche = false
			q.cache = false
			for g in gene:
				if not q.libre and Vector2(g.x - q.p.x, g.y - q.p.z).length() < g.z + q.r:
					q.cache = true
					break
			var b := Basis(Vector3.UP, q.cap)
			if q.n != Vector3.UP:
				b = Basis(Quaternion(Vector3.UP, q.n)) * b
			_poser(q, b.scaled(Vector3.ONE * (0.001 if q.cache else q.s)), 0.0)
			if not q.cache and not q.libre and q.t != PELOUSE:
				sol.append(Vector3(q.p.x, q.p.z, q.r * 1.15))
	if not departs.is_empty():
		# Par cases de 3 m : chaque lot de taches ne redessine qu'un petit morceau du sol.
		sol.sort_custom(func(a: Vector3, b: Vector3) -> bool: return Vector2i(floori(a.x / 3.0), floori(a.y / 3.0)) < Vector2i(floori(b.x / 3.0), floori(b.y / 3.0)))
		arena.marks.assombrir(sol)


func _poser(q: Plant, b: Basis, up: float) -> void:
	q.lot.mi.multimesh.set_instance_transform(q.i, Transform3D(b, q.p + Vector3(0.0, up, 0.0)))


func _physics_process(_dt: float) -> void:
	_tick += 1
	if _tick % 3 != 0:
		return
	var m := arena.get_parent()
	var cs: Variant = m.get("cars") if m else null
	if cs is Array:
		for c in cs:
			if is_instance_valid(c) and c is Car and (c as Car).sunk < 0:
				_coucher(c as Car)


## Couche les plants de plus de 40 cm sous la voiture, dans son sens de marche (ArenaCorn._crush).
func _coucher(c: Car) -> void:
	var p := c.global_position
	if p.y - arena.height_at(p.x, p.z) > 2.0:
		return
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var fwd := c.global_basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 1e-4:
		return
	fwd = fwd.normalized()
	var side := Vector3(fwd.z, 0.0, -fwd.x)
	var hl: float = (c.hf + c.hr) * 0.5 + 0.2
	var hw: float = float(t["W"]) * 0.5 + 0.15
	var bc := p + fwd * (c.hf - c.hr) * 0.5
	var r := float(t["L"]) * 0.5 + 0.8
	var dir := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
	dir = fwd if dir.length_squared() < 0.25 else dir.normalized()
	for gx in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1):
		for gz in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
			for q: Plant in _grid.get(Vector2i(gx, gz), []):
				if q.couche or q.cache or q.h <= 0.4:
					continue
				var d := q.p - bc
				if absf(d.dot(fwd)) > hl or absf(d.dot(side)) > hw:
					continue
				q.couche = true
				var ax := Vector3.UP.cross(dir.rotated(Vector3.UP, randf_range(-0.4, 0.4))).normalized()
				var b := Basis(ax, randf_range(1.15, 1.4)) * Basis(Vector3.UP, q.cap)
				_poser(q, b.scaled_local(Vector3(q.s, q.s * 0.8, q.s)), 0.04)


# ---------------------------------------------------------------- image

## Direction du soleil (Weather).
func set_sun(d: Vector3) -> void:
	for m: ShaderMaterial in _mats.values():
		m.set_shader_parameter("key_dir", d)
	_wind = -1.0


func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam:
		var p := Vector2(cam.global_position.x, cam.global_position.z)
		for lo in _lots:
			var d := lo.c.distance_to(p) - lo.r
			# Pelouse serrée de Pacific Fury : maillage complet au pied de la caméra seulement, puis la carte, puis le tapis du sol.
			var me := lo.pres if d < (2.0 if lo.serre else 17.0 if _tel else 32.0) else lo.loin
			var n := ceili(lo.n * (1.0 - (0.85 * smoothstep(2.0, 45.0, d) if lo.serre else 0.75 * smoothstep(35.0, 100.0, d))))
			var mm := lo.mi.multimesh
			if mm.mesh != me:
				mm.mesh = me
			if mm.visible_instance_count != n:
				mm.visible_instance_count = n
	var w: Variant = arena.get_parent().get("weather") if arena.get_parent() else null
	if w is Weather:
		var v := 0.3 + float(w.get("c")) * 0.5 + float(w.get("r")) * 0.4
		if absf(v - _wind) > 0.01:
			_wind = v
			for m: ShaderMaterial in _mats.values():
				m.set_shader_parameter("wind", v)
				m.set_shader_parameter("soleil", 0.0 if Weather.night else 1.0 - 0.58 * float(w.get("c")))
