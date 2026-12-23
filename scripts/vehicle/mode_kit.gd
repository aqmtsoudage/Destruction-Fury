class_name ModeKit
extends RefCounted
## Accessoires ajoutés aux véhicules selon le mode (étape 5), repris de Car.build du jeu web :
## - Fury (façon Mad Max) : bélier à pointes devant, plaques de blindage rouillées sur les flancs,
##   pots verticaux qui crachent des flammes, grille sur le pare-brise,
##   compresseur chromé sur le capot (celui du moteur, à l'arrière pour rc) ;
## - Nawak : de gros yeux rigolos sur le toit.
## Chaque groupe est un seul maillage, partagé par toutes les voitures du même modèle,
## et se détache comme les autres pièces (car_damage.gd).

static var _cache := {}
# Bidons du jeu web (MAT.olive, MAT.red : couleur sRGB, rugosité).
const OLIVE := Color(0.31, 0.333, 0.188, 0.7)
const RED := Color(0.557, 0.114, 0.086, 0.6)
# Plaque de flanc par silhouette (K.side du jeu web) : hauteur et taille relatives à H,
# longueur, décalage depuis le milieu de la cabine.
const SIDE := {
	"suv": [0.5, 0.55, 1.25, 0.45], "jeep": [0.5, 0.6, 1.0, 0.15], "raid": [0.5, 0.6, 1.2, 0.4],
	"pickup": [0.5, 0.55, 0.95, 0.0], "coupe": [0.5, 0.5, 1.2, 0.2], "sedan": [0.5, 0.55, 1.4, 0.3],
	"hatch": [0.5, 0.55, 1.05, 0.25], "wagon": [0.5, 0.55, 1.4, 0.4], "box": [0.55, 0.6, 1.2, 0.0],
	"tow": [0.55, 0.6, 1.2, 0.0], "dump": [0.55, 0.6, 1.2, 0.0], "bus": [0.55, 0.6, 1.3, -0.1],
	"u6": [0.5, 0.55, 1.25, -0.55],   # par identifiant : cabine avancée, la plaque de « wagon » couvrirait la roue avant
}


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

	# ---- une plaque rouillée par flanc, à la hauteur des portières (K.side du jeu web).
	var shape: String = t["shape"]
	var g: Array = (m.get("boxes", {}) as Dictionary).get("glass", [0.0, 0.0, -L * 0.25, 0.0, 0.0, L * 0.25])
	var zcr: float = g[2]                               # arrière de la cabine
	var cz := (float(g[2]) + float(g[5])) * 0.5        # milieu de la cabine
	var sd: Array = SIDE.get(id, SIDE.get(shape, [0.5, 0.55, 1.2, 0.0]))
	for s in [1.0, -1.0]:
		k = KitMesh.new()
		k.box(Vector3(0.05, H * float(sd[1]), sd[2]), Transform3D(Basis(), Vector3(s * (W * 0.5 + 0.03), rd + H * float(sd[0]), cz + float(sd[3]))), KitMesh.RUST)
		out["plate_l" if s > 0.0 else "plate_r"] = k.commit()

	# ---- accessoires propres à chaque silhouette (Car.build du jeu web, branches F).
	var ryt: float = roof[0]
	var cw: float = cab["w"]
	var zfc: float = cab["zf"]
	k = KitMesh.new()
	var cans := KitMesh.new()
	var n_can := 0
	var lamp := Vector3.INF
	match shape:
		"suv":
			for i in 3:
				cans.box(Vector3(0.2, 0.36, 0.32), Transform3D(Basis(), Vector3((i - 1) * 0.36, ryt + 0.24, cz - 0.45)), OLIVE if i % 2 == 0 else RED)
			n_can = 3
			lamp = Vector3(0.0, ryt + 0.2, zfc - 0.75)
			for sx in [-1.0, 1.0]:
				k.spike(Vector3(sx * W * 0.34, ryt + 0.06, zfc - 0.62), Vector3(0.0, 0.3, 1.0), 0.04, 0.32)
		"jeep":
			for sx in [-1.0, 1.0]:
				cans.box(Vector3(0.2, 0.36, 0.32), Transform3D(Basis(), Vector3(sx * (W * 0.5 + 0.1), rd + H * 0.75, -L * 0.5 + 0.75)), OLIVE if sx > 0.0 else RED)
			n_can = 2
			for z in [zfc - 0.15, zcr + 0.2]:
				for sx in [-1.0, 1.0]:
					k.tube(Vector3(sx * W * 0.47, ryt - 0.1, z), Vector3(sx * W * 0.47, ryt + 0.12, z), 0.035, KitMesh.STEEL)
				k.tube(Vector3(-W * 0.47, ryt + 0.12, z), Vector3(W * 0.47, ryt + 0.12, z), 0.035, KitMesh.STEEL)
		"raid":
			var z0 := zcr + 0.18
			var z1 := zfc - 0.2
			for sx in [-1.0, 1.0]:
				for i in 3:
					k.spike(Vector3(sx * cw * 0.47, ryt + 0.16, z0 + 0.2 + i * (z1 - z0 - 0.4) * 0.5), Vector3(sx * 0.4, 1.0, 0.0), 0.04, 0.3)
		"pickup":
			var z0 := zcr - 0.04
			var z1 := -L * 0.5 + 0.12
			var bl := z0 - z1
			var bz := (z0 + z1) * 0.5
			var by := rd + H + 0.17
			cans.cone(Vector3(0.0, rd + H + 0.38, bz - 0.3 - (bl - 0.9) * 0.5), Vector3.BACK, 0.34, 0.34, bl - 0.9, KitMesh.RUST, 14)
			n_can = 1
			for sx in [-1.0, 1.0]:
				for i in 3:
					k.spike(Vector3(sx * (W * 0.5 - 0.05), by + 0.2, z1 + 0.25 + i * (bl - 0.4) * 0.5), Vector3(sx * 0.5, 1.0, 0.0), 0.035, 0.26)
		"coupe":
			for i in 3:
				k.spike(Vector3(0.0, ryt - 0.01, cz + 0.3 - i * 0.3), Vector3(0.0, 1.0, -0.4), 0.04, 0.28)
		"sedan":
			for sx in [-1.0, 1.0]:
				for i in 3:
					k.spike(Vector3(sx * cw * 0.3, ryt - 0.01, cz - 0.4 + i * 0.4), Vector3(sx * 0.35, 1.0, 0.0), 0.035, 0.25)
		"hatch":
			var y := ryt + 0.16
			var x := cw * 0.36
			var za := zfc - 0.7
			var zb := zcr + 0.45
			for sx in [-1.0, 1.0]:
				k.tube(Vector3(sx * x, y, za), Vector3(sx * x, y, zb), 0.03, KitMesh.STEEL)
				k.tube(Vector3(sx * x, y, za), Vector3(sx * x, ryt - 0.05, za + 0.1), 0.03, KitMesh.STEEL)
				k.tube(Vector3(sx * x, y, zb), Vector3(sx * x, ryt - 0.05, zb - 0.1), 0.03, KitMesh.STEEL)
				k.spike(Vector3(sx * x, y, za), Vector3(sx * 0.3, 0.6, 1.0), 0.035, 0.28)
			for z in [za, (za + zb) * 0.5, zb]:
				k.tube(Vector3(-x, y, z), Vector3(x, y, z), 0.03, KitMesh.STEEL)
		"wagon":
			var y := ryt + 0.18
			var x := cw * 0.38
			var za := zfc - 0.75
			var zb := zcr + 0.3
			for sx in [-1.0, 1.0]:
				k.tube(Vector3(sx * x, y, za), Vector3(sx * x, y, zb), 0.03, KitMesh.STEEL)
				for i in 4:
					var z := za + (zb - za) * i / 3.0
					k.tube(Vector3(sx * x, ryt - 0.02, z), Vector3(sx * x, y, z), 0.03, KitMesh.STEEL)
					k.spike(Vector3(sx * x, y, z), Vector3(sx * 0.4, 1.0, 0.0), 0.035, 0.28)
		"box":
			# Rambardes à pointes sur le fourgon et phare rond sur le toit.
			var cg: Array = (m.get("boxes", {}) as Dictionary).get("cargo", [-W * 0.5, rd, -L * 0.5, W * 0.5, rd + 2.2, 0.0])
			var ty := float(cg[4]) + 0.18
			var tx := W * 0.5 - 0.08
			var b0: float = cg[2]
			var bl := float(cg[5]) - b0
			for sx in [-1.0, 1.0]:
				k.tube(Vector3(sx * tx, ty, b0 + 0.1), Vector3(sx * tx, ty, b0 + bl - 0.1), 0.04, KitMesh.STEEL)
				for i in 5:
					var z := b0 + 0.3 + i * (bl - 0.6) / 4.0
					k.tube(Vector3(sx * tx, ty - 0.2, z), Vector3(sx * tx, ty, z), 0.035, KitMesh.STEEL)
					k.spike(Vector3(sx * tx, ty, z), Vector3(sx * 0.6, 1.0, 0.0), 0.05, 0.36)
			lamp = Vector3(0.0, float(cab["yt"]) + 0.2, zfc - 0.4)
		"tow":
			var dy := 2.0 * float(t["wr"]) + 0.16
			var d1 := -L * 0.5
			var dl := float(g[2]) - d1
			for sx in [-1.0, 1.0]:
				for i in 4:
					k.spike(Vector3(sx * W * 0.47, dy + 0.22, d1 + 0.3 + i * (dl - 0.6) / 3.0), Vector3(sx * 0.6, 1.0, 0.0), 0.05, 0.34)
		"dump":
			var bl := L - (float(cab["zf"]) - float(g[2])) - 0.3
			var bz := -L * 0.5 + bl * 0.5 + 0.08
			var ty := 2.0 * float(t["wr"]) + 0.16 + 1.25
			var tx := W * 0.9 * 1.12 * 0.5
			for sx in [-1.0, 1.0]:
				for i in 6:
					k.spike(Vector3(sx * tx, ty, bz - bl * 0.5 + 0.3 + i * (bl - 0.6) / 5.0), Vector3(sx * 0.7, 1.0, 0.0), 0.05, 0.4)
			lamp = Vector3(0.0, float(cab["yt"]) + 0.2, zfc - 0.4)
		"bus":
			# Tôles rouillées sur les vitres et pointes sur le toit.
			var yc := rd + H + cab_h * 0.5 - 0.03
			for s in [1.0, -1.0]:
				var bp := KitMesh.new()
				for i in 4:
					bp.box(Vector3(0.05, cab_h * 0.72, 1.5), Transform3D(Basis(), Vector3(s * (W * 0.49 + 0.03), yc, -L * 0.36 + i * 1.95)), KitMesh.RUST)
				out["bus_l" if s > 0.0 else "bus_r"] = bp.commit()
				for i in 7:
					k.spike(Vector3(s * W * 0.42, float(roof[0]) - 0.02, -L * 0.5 + 0.8 + i * 1.1), Vector3(s * 0.5, 1.0, 0.0), 0.05, 0.36)
	out["extras"] = k.commit()
	if n_can > 0:
		out["cans"] = cans.commit()
		out["cans_side"] = shape == "jeep"
	if lamp != Vector3.INF:
		out["lamp"] = lamp
		out["lamp_w"] = 0.26 if shape == "suv" else 0.3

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
	out["frame_ck"] = k.commit()   # même cadre sans la grille du pare-brise, pour la vue cockpit
	k.st.deindex()                 # commit() a figé les indices : à défaire avant d'ajouter la grille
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
	# (La crête de pointes sur le toit s'achète au garage depuis l'étape 6 : shop_kit.gd.)
	out["frame"] = k.commit()

	# ---- compresseur chromé sur le capot (voitures et 4x4).
	var hood := VehicleTypes.hood_anchor(m)
	if not hood.is_empty():
		var sc := 1.5 if big else 1.0     # camions : compresseur plus gros, avec sa courroie
		k = KitMesh.new()
		k.box(Vector3(0.42, 0.26, 0.55) * sc, Transform3D(Basis(), Vector3(0.0, 0.13 * sc, 0.0)), KitMesh.CHROME)
		k.box(Vector3(0.34, 0.16, 0.3) * sc, Transform3D(Basis(), Vector3(0.0, 0.34 * sc, 0.06 * sc)), KitMesh.DARK)
		for i in 3:
			k.box(Vector3(0.3 * sc, 0.02, 0.05), Transform3D(Basis(), Vector3(0.0, 0.43 * sc, (-0.04 + i * 0.09) * sc)), KitMesh.CHROME)
		if big:
			k.box(Vector3(0.06, 0.36 * sc, 0.12 * sc), Transform3D(Basis(), Vector3(0.16 * sc, 0.05 * sc, 0.3 * sc)), KitMesh.DARK)
		out["blower"] = k.commit()
		var cm: Array = m.get("capm", hood)      # capm : capot du moteur arrière
		out["blower_pos"] = Vector3(0.0, float(cm[0]) - 0.04, float(cm[1]))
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
	cs.set_meta("z", cs.position.z)
	car.add_child(cs)
	car.ram_box = cs                      # recule avec le nez enfoncé (Car.fit_crush)
	car.ram = true
	car.damage.add_part(ram, 0, 88.0, 0.35, func() -> void:
		car.ram = false
		cs.queue_free())
	car.damage.add_part(_mi(car, d["plate_l"], false), 2, 34.0, 0.05)
	car.damage.add_part(_mi(car, d["plate_r"], false), 3, 34.0, 0.05)
	# Vue cockpit : la grille du pare-brise est à hauteur des yeux, le cadre est montré sans elle (jeu web, ckBar).
	var fr := _mi(car, d["frame"], false)
	car.fury_frame = [fr, d["frame"], d["frame_ck"]]
	_mi(car, d["extras"], false)
	if d.has("cans"):
		if d["cans_side"]:
			car.damage.add_part(_mi(car, d["cans"], false), 2, 24.0, 0.15)
		else:
			car.damage.add_part(_mi(car, d["cans"], false), 1, 30.0, 0.15)
	if d.has("bus_l"):
		car.damage.add_part(_mi(car, d["bus_l"], false), 2, 33.0, 0.05)
		car.damage.add_part(_mi(car, d["bus_r"], false), 3, 33.0, 0.05)
	if d.has("lamp"):
		# Phare rond sur le toit : il éclaire comme les phares et casse avec eux.
		CarExtras.lamp(car, d["lamp"], d["lamp_w"])
	if d.has("blower"):
		var b := _mi(car, d["blower"], false)
		b.position = d["blower_pos"]
		car.damage.add_part(b, 1 if b.position.z < 0.0 else 0, 48.0, 0.2)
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
			k.metal = 0.0
			k.sphere(c0, Vector3(0.15, 0.1725, 0.1125), Color(1.0, 1.0, 1.0, 0.25))
			k.metal = -1.0
			k.sphere(c0 + Vector3(sx * 0.035, -0.03, 0.1), Vector3.ONE * 0.065, KitMesh.DARK, 8, 5)
		_cache[key] = k.commit()
	var mi := _mi(car, _cache[key], false)
	car.damage.add_part(mi, 0, 20.0, 0.12)
