class_name ModeKit
extends RefCounted
## Accessoires ajoutés aux véhicules selon le mode (étape 5), repris de Car.build du jeu web :
## - Fury (façon Mad Max) : bélier à pointes devant, plaques de blindage rouillées sur les flancs,
##   pots verticaux qui crachent des flammes, grille sur le pare-brise, crête de pointes sur le toit,
##   compresseur chromé sur le capot ;
## - Nawak : de gros yeux rigolos sur le toit.
## Chaque groupe est un seul maillage, partagé par toutes les voitures du même modèle,
## et se détache comme les autres pièces (car_damage.gd).

static var _cache := {}


static func _mi(car: Car, mesh: Mesh, shadow: bool) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	car.model.add_child(mi)
	return mi


static func _meshes(id: String, car: Car) -> Dictionary:
	var key := "fury_" + id
	if _cache.has(key):
		return _cache[key]
	var t: Dictionary = VehicleTypes.TYPES[id]
	var m: Dictionary = VehicleTypes.meta(id)
	var L: float = t["L"]
	var W: float = t["W"]
	var H: float = t["H"]
	var cab_h: float = t["cabH"]
	var rd: float = t["ride"]
	var big: bool = t["cat"] == "truck"
	var cab: Dictionary = m.get("cab", {"w": W * 0.9, "yb": rd + H, "yt": rd + H + cab_h, "zf": 0.5, "rf": 0.2})
	var roof: Array = m.get("roof", [rd + H + cab_h, 0.0])
	var fz: float = m.get("fz", L * 0.5)
	var out := {}

	# ---- bélier à pointes : deux plaques en V, pointes et deux tirants.
	var rw := W * (1.05 if big else 1.02)
	var rh := 0.75 if big else 0.5
	var ry := rd + (0.38 if big else 0.3)
	var zr := fz + (0.26 if big else 0.22)
	var dz := 0.34 if big else 0.26
	var ang := atan2(dz, rw * 0.5)
	var pl := Vector2(rw * 0.5, dz).length() + 0.03
	var s_l := 0.55 if big else 0.38
	var s_r := 0.07 if big else 0.05
	var k := KitMesh.new()
	for s in [-1.0, 1.0]:
		k.box(Vector3(pl, rh, 0.07), Transform3D(Basis(Vector3.UP, s * ang), Vector3(s * rw * 0.25, 0.0, 0.0)), KitMesh.RUST)
		for f in [0.3, 0.65, 0.95]:
			k.spike(Vector3(s * f * rw * 0.5, rh * 0.1, dz * 0.5 - f * dz + 0.03), Vector3(s * 0.25, 0.0, 1.0), s_r, s_l)
		k.tube(Vector3(-s * rw * 0.48, rh * 0.5, -dz * 0.5), Vector3(0.0, rh * 0.5, dz * 0.5), 0.035, KitMesh.STEEL)
	k.spike(Vector3(0.0, rh * 0.1, dz * 0.5 + 0.03), Vector3.BACK, s_r * 1.1, s_l * 1.2)
	out["ram"] = k.commit()
	out["ram_pos"] = Vector3(0.0, ry, zr)
	out["ram_box"] = Vector3(rw, rh, dz + 0.12)

	# ---- plaques de blindage sur chaque flanc (2 par côté).
	for s in [1.0, -1.0]:
		k = KitMesh.new()
		for zz in [0.26, -0.26]:
			k.box(Vector3(0.05, H * 0.46, L * 0.2), Transform3D(Basis(), Vector3(s * (W * 0.5 + 0.06), rd + H * 0.42, zz * L)), KitMesh.RUST)
			# rivets
			for i in 3:
				k.sphere(Vector3(s * (W * 0.5 + 0.09), rd + H * 0.42 + H * 0.15, zz * L + (i - 1) * L * 0.07), Vector3.ONE * 0.025, KitMesh.STEEL, 5, 3)
		out["plate_l" if s > 0.0 else "plate_r"] = k.commit()

	# ---- pots d'échappement verticaux (avec la direction des flammes), grille, crête, compresseur.
	k = KitMesh.new()
	var pipes: Array = []
	var a := car.a
	if id == "bs":
		for s in [-1.0, 1.0]:
			pipes.append([Vector3(s * W * 0.42, rd + H * 0.5, -L * 0.5 + 0.3), Vector3(s * W * 0.42, float(roof[0]) + 0.6, -L * 0.5 + 0.3)])
	elif big:
		var gz: float = a - 1.0
		var boxes: Dictionary = m.get("boxes", {})
		if boxes.has("glass"):
			gz = float((boxes["glass"] as Array)[2]) - 0.2
		for s in [-1.0, 1.0]:
			pipes.append([Vector3(s * (W * 0.5 + 0.06), rd + H * 0.4, gz), Vector3(s * (W * 0.5 + 0.06), rd + H + cab_h + 0.6, gz)])
	else:
		for s in [-1.0, 1.0]:
			pipes.append([Vector3(s * W * 0.46, rd + H * 0.5, a - 0.55), Vector3(s * W * 0.52, float(cab["yt"]) + 0.3, a - 0.85)])
	var flames: Array = []
	for p in pipes:
		k.tube(p[0], p[1], 0.08 if big else 0.06, KitMesh.CHROME)
		flames.append([p[1], ((p[1] as Vector3) - (p[0] as Vector3)).normalized()])
	out["flames"] = flames
	# Grille de protection sur le pare-brise.
	var yb: float = cab["yb"]
	var yt: float = cab["yt"]
	var zf: float = cab["zf"]
	var rf: float = cab["rf"]
	for i in range(1, 4):
		var f := i / 4.0
		var y := yb + f * (yt - yb)
		var z := zf - rf * f + 0.04
		var hx := float(cab["w"]) * 0.5 * (1.0 - 0.12 * f) - 0.03
		k.tube(Vector3(-hx, y, z), Vector3(hx, y, z), 0.022, KitMesh.DARK)
	# Crête de pointes sur le toit.
	for i in 5:
		k.spike(Vector3(0.0, float(roof[0]) - 0.01, float(roof[1]) + (i - 2) * 0.32), Vector3(0.0, 1.0, -0.3), 0.05, 0.36)
	out["frame"] = k.commit()

	# ---- compresseur chromé sur le capot (voitures et 4x4).
	if m.has("hood") and not big:
		var hood: Array = m["hood"]
		k = KitMesh.new()
		k.box(Vector3(0.42, 0.26, 0.55), Transform3D(Basis(), Vector3(0.0, 0.13, 0.0)), KitMesh.CHROME)
		k.box(Vector3(0.34, 0.16, 0.3), Transform3D(Basis(), Vector3(0.0, 0.34, 0.06)), KitMesh.DARK)
		for i in 3:
			k.box(Vector3(0.3, 0.02, 0.05), Transform3D(Basis(), Vector3(0.0, 0.43, -0.04 + i * 0.09)), KitMesh.CHROME)
		out["blower"] = k.commit()
		out["blower_pos"] = Vector3(0.0, float(hood[0]) - 0.04, float(hood[1]))
	_cache[key] = out
	return out


## Monte l'équipement Fury sur la voiture (après Car.setup, le modèle et CarDamage existent).
static func build_fury(car: Car) -> void:
	var d := _meshes(car.type_id, car)
	var ram := _mi(car, d["ram"], true)
	ram.position = d["ram_pos"]
	# Le bélier dépasse de la carrosserie : il a sa propre boîte de collision, retirée s'il tombe.
	var cs := CollisionShape3D.new()
	var bx := BoxShape3D.new()
	bx.size = d["ram_box"]
	cs.shape = bx
	cs.position = (d["ram_pos"] as Vector3) + Vector3(0.0, 0.0, 0.02)
	car.add_child(cs)
	car.ram = true
	car.damage.add_part(ram, 0, 88.0, 0.35, func() -> void:
		car.ram = false
		cs.queue_free())
	car.damage.add_part(_mi(car, d["plate_l"], false), 2, 32.0, 0.05)
	car.damage.add_part(_mi(car, d["plate_r"], false), 3, 32.0, 0.05)
	_mi(car, d["frame"], false)
	if d.has("blower"):
		var b := _mi(car, d["blower"], false)
		b.position = d["blower_pos"]
		car.damage.add_part(b, 0, 48.0, 0.2)
	car.flame_pipes = d["flames"]


## Gros yeux rigolos sur le toit (mode Nawak).
static func build_eyes(car: Car) -> void:
	var key := "eyes_" + car.type_id
	if not _cache.has(key):
		var t: Dictionary = VehicleTypes.TYPES[car.type_id]
		var m: Dictionary = VehicleTypes.meta(car.type_id)
		var rd: float = t["ride"]
		var ey: float
		var ez: float
		if m.has("cab"):
			var c: Dictionary = m["cab"]
			ey = float(c["yt"]) + 0.1
			ez = float(c["zf"]) - float(c["rf"]) + 0.06
		else:
			ey = rd + float(t["H"]) + float(t["cabH"]) + 0.1
			ez = 0.5
		var k := KitMesh.new()
		for sx in [-1.0, 1.0]:
			var c0 := Vector3(sx * 0.19, ey, ez)
			k.sphere(c0, Vector3(0.15, 0.17, 0.11), Color(0.97, 0.97, 0.95, 0.3))
			k.sphere(c0 + Vector3(sx * 0.035, -0.03, 0.08), Vector3.ONE * 0.065, Color(0.02, 0.02, 0.02, 0.2), 8, 5)
		_cache[key] = k.commit()
	var mi := _mi(car, _cache[key], false)
	car.damage.add_part(mi, 0, 20.0, 0.12)
