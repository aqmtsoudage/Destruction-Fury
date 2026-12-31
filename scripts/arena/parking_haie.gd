class_name ParkingHaie
extends Node3D
## Haie de buis aérée des îlots du Parking, au-delà de Low (assets/arenas/parking/haie.glb, tools/gen_haie.py) ;
## même règle que haieMk dans docs/index.html. Chaque bloc est fait de bouquets de branches sur deux étages, au-dessus
## de tiges plantées. La voiture arrache les bouquets qu'elle traverse : ils partent entiers, retombent couchés et
## restent au sol ; ceux qui tiennent ne changent ni de taille ni de hauteur. Aspect seul.

const NL := 700                    # rameaux tombés, au plus
const Y0 := 0.19                   # dessus des îlots

var _p: Array = []                 # bouquets
var _live: Array = []              # bouquets en l'air
var _mm: Dictionary = {}           # [îlot, variante] -> MultiMesh
var _litiere: MultiMesh
var _nl := 0
var _sd := 7
var _t := 0.0


func _rn(a: float, b: float) -> float:
	_sd = _sd * 16807 % 2147483647
	return a + (b - a) * float(_sd - 1) / 2147483646.0


static func _sol(x: float, z: float) -> float:
	return Y0 if ParkingZone.island_sdf(x, z) < 0.0 else 0.0


## Monte la haie sur les blocs « hedges » de ParkingZone (i, x, z, hx, hz, h0) ; ombres : en High et au-delà.
func build(hedges: Array, ombres: bool) -> void:
	var meshes := {}
	var scene: Node = (load("res://assets/arenas/parking/haie.glb") as PackedScene).instantiate()
	for n in scene.find_children("*", "MeshInstance3D", true, false):
		meshes[String(n.name)] = (n as MeshInstance3D).mesh
	scene.free()
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/haie.gdshader")
	mat.set_shader_parameter("tex", (meshes["morceau0"].surface_get_material(0) as BaseMaterial3D).albedo_texture)
	var tiges: Array = []          # [transformation, îlot]
	for h in hedges:
		var hx: float = h["hx"]
		var hz: float = h["hz"]
		var h0: float = h["h0"]
		var isl: int = h["i"]
		var nx := maxi(2, roundi(2.0 * hx / 0.41))
		var nz := maxi(2, roundi(2.0 * hz / 0.39))
		for l in 2:
			for i in nx:
				for j in nz:
					if l > 0 and _rn(0.0, 1.0) < 0.06:
						continue          # quelques jours dans l'étage du haut
					var v := int(_rn(0.0, 2.0)) + 2 * (isl & 1)
					var sc := _rn(0.92, 1.14)
					var x: float = float(h["x"]) - hx + (i + 0.5) * 2.0 * hx / nx + _rn(-0.06, 0.06)
					var y := Y0 + h0 * (0.68 if l > 0 else 0.31) + _rn(-0.035, 0.035)
					var z: float = float(h["z"]) - hz + (j + 0.5) * 2.0 * hz / nz + _rn(-0.06, 0.06)
					var rx := _rn(-0.22, 0.22)
					var ry := _rn(0.0, TAU)
					var rz := _rn(-0.22, 0.22)
					var hp := (1 if _rn(0.0, 1.0) < 0.65 else 2) if l > 0 else 1 + int(_rn(0.0, 1.0) * 2.6)
					var teinte := _rn(0.8, 1.12) * (1.0 if l > 0 else 0.86)
					_p.append({"isl": isl, "v": v, "s": sc, "pos": Vector3(x, y, z), "q": Quaternion.from_euler(Vector3(rx, ry, rz)),
						"st": 0, "hp": hp, "t": -9.0, "vel": Vector3.ZERO, "w": Vector3.UP, "wa": 0.0,
						"c": Color(teinte, teinte, teinte * 0.94)})
		var sx := maxi(2, roundi(2.0 * hx / 0.55))
		var sz := maxi(2, roundi(2.0 * hz / 0.55))
		for i in sx:
			for j in sz:
				var x: float = float(h["x"]) - hx + (i + 0.5) * 2.0 * hx / sx + _rn(-0.07, 0.07)
				var z: float = float(h["z"]) - hz + (j + 0.5) * 2.0 * hz / sz + _rn(-0.07, 0.07)
				var a := _rn(0.0, TAU)
				var s := h0 * _rn(1.3, 1.65)
				tiges.append([Transform3D(Basis(Vector3.UP, a) * Basis.from_scale(Vector3(1.0, s, 1.0)), Vector3(x, Y0 - 0.01, z)), isl])
	# Un groupe par îlot et par variante : hors champ, rien n'est dessiné.
	var groupes := {}
	for p in _p:
		var cle := [p["isl"], p["v"]]
		if not groupes.has(cle):
			groupes[cle] = []
		p["k"] = groupes[cle].size()
		groupes[cle].append(p)
	for cle in groupes:
		var mm := _groupe(meshes["morceau%d" % cle[1]], mat, groupes[cle].size(), ombres)
		_mm[cle] = mm
		for p in groupes[cle]:
			_place(p)
			mm.set_instance_color(p["k"], p["c"])
	for isl in ParkingZone.ISL.size():
		var liste := tiges.filter(func(t: Array) -> bool: return t[1] == isl)
		if liste.is_empty():
			continue
		var mm := _groupe(meshes["souche"], mat, liste.size(), ombres)
		for k in liste.size():
			mm.set_instance_transform(k, liste[k][0])
			mm.set_instance_color(k, Color.WHITE)
	_litiere = _groupe(meshes["brin"], mat, NL, false)
	_litiere.visible_instance_count = 0


func _groupe(mesh: Mesh, mat: Material, n: int, ombres: bool) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = n
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = mat
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if ombres else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	return mm


func _place(p: Dictionary) -> void:
	(_mm[[p["isl"], p["v"]]] as MultiMesh).set_instance_transform(p["k"],
		Transform3D(Basis(p["q"] as Quaternion) * Basis.from_scale(Vector3.ONE * float(p["s"])), p["pos"]))


## Un bouquet part : une part de l'élan de la voiture, vers le côté, en l'air, en tournant.
func _lance(p: Dictionary, v: Vector3, c: Vector3, side: Vector3, f: float) -> void:
	var o := randf_range(0.3, 2.0) * (-1.0 if ((p["pos"] as Vector3) - c).dot(Vector3(side.x, 0.0, side.z)) < 0.0 else 1.0)
	p["vel"] = Vector3(v.x * randf_range(0.4, 0.85) + side.x * o, randf_range(1.6, 4.0), v.z * randf_range(0.4, 0.85) + side.z * o) * f
	p["w"] = Vector3(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)).normalized()
	p["wa"] = randf_range(3.0, 10.0)
	p["st"] = 1
	_live.append(p)


## Une voiture (milieu c, axes fwd et side, demi-longueur hl, demi-largeur hw, vitesse v) sur l'îlot isl.
func choc(isl: int, c: Vector3, fwd: Vector3, side: Vector3, hl: float, hw: float, v: Vector3) -> void:
	var sp := Vector2(v.x, v.z).length()
	if sp < 1.2:
		return
	for p in _p:
		if int(p["isl"]) != isl or int(p["st"]) == 1 or (_t - float(p["t"]) < 1.3 and _t >= float(p["t"])):
			continue
		var pos: Vector3 = p["pos"]
		var d := Vector3(pos.x - c.x, 0.0, pos.z - c.z)
		if absf(d.dot(fwd)) > hl + 0.08 or absf(d.dot(side)) > hw - 0.02:
			continue
		p["t"] = _t
		if int(p["st"]) == 2:
			_lance(p, v, c, side, 0.55)        # une autre voiture le renvoie
			continue
		p["hp"] = int(p["hp"]) - (2 if sp > 11.0 else 1)
		if int(p["hp"]) > 0:
			continue                           # une partie des bouquets (surtout en bas) tient au premier choc
		_lance(p, v, c, side, 1.0)
		if Fx.inst:
			for k in 3:
				Fx.inst.mud.emit(pos + Vector3(randf_range(-0.15, 0.15), randf_range(-0.1, 0.15), randf_range(-0.15, 0.15)),
					Vector3(v.x * 0.35 + randf_range(-1.6, 1.6), randf_range(0.8, 3.0), v.z * 0.35 + randf_range(-1.6, 1.6)),
					randf_range(0.6, 1.2), randf_range(0.03, 0.06), 0.0, Color(0.2, 0.3, 0.09, 1.0), 6.0)
		for k in 3:       # rameaux tombés
			var x := pos.x + v.x * randf_range(0.0, 0.2) + randf_range(-0.6, 0.6)
			var z := pos.z + v.z * randf_range(0.0, 0.2) + randf_range(-0.6, 0.6)
			_litiere.set_instance_transform(_nl, Transform3D(Basis(Vector3.UP, randf_range(0.0, TAU)) * Basis.from_scale(Vector3.ONE * randf_range(0.09, 0.16)),
				Vector3(x, _sol(x, z) + 0.02 + randf_range(0.0, 0.012), z)))
			_litiere.set_instance_color(_nl, Color(1.0, 0.96, 0.82) * randf_range(0.55, 0.95))
			_nl = (_nl + 1) % NL
			_litiere.visible_instance_count = maxi(_litiere.visible_instance_count, NL if _nl == 0 else _nl)


## Chute des bouquets arrachés (appelé à chaque pas de physique par ParkingZone).
func step(dt: float) -> void:
	_t += dt
	var k := exp(-0.9 * dt)
	var i := _live.size() - 1
	while i >= 0:
		var p: Dictionary = _live[i]
		var vel: Vector3 = p["vel"]
		vel.y -= 9.8 * dt
		vel.x *= k
		vel.z *= k
		var pos: Vector3 = (p["pos"] as Vector3) + vel * dt
		var q: Quaternion = p["q"]
		var wa: float = p["wa"]
		if wa > 0.05:
			q = (Quaternion(p["w"] as Vector3, wa * dt) * q).normalized()
		var sol := _sol(pos.x, pos.z) + 0.11 * float(p["s"])
		var fini := false
		if pos.y < sol:
			pos.y = sol
			vel.y = -vel.y * 0.24 if vel.y < -1.4 else 0.0
			var f := exp(-7.0 * dt)
			vel.x *= f
			vel.z *= f
			wa *= f
			# Au sol, la branche se couche sur le flanc.
			var up := q * Vector3.UP
			var plat := Vector3(up.x, 0.0, up.z)
			plat = plat.normalized() if plat.length_squared() >= 1e-4 else Vector3.RIGHT
			if up.dot(plat) < 0.9999:
				q = (Quaternion.IDENTITY.slerp(Quaternion(up, plat), minf(1.0, dt * 9.0)) * q).normalized()
			fini = vel.y == 0.0 and vel.x * vel.x + vel.z * vel.z < 0.04 and absf(up.y) < 0.15
		p["vel"] = vel
		p["pos"] = pos
		p["q"] = q
		p["wa"] = wa
		_place(p)
		if fini:
			p["st"] = 2
			_live.remove_at(i)
		i -= 1
