class_name ShopKit
extends RefCounted
## Équipements achetés au garage (étape 6), repris de Car.build du jeu web :
## - Classique et Nawak : aileron, prise d'air de capot, jupes latérales, lame avant,
##   rampe de phares, jantes dorées, échappements chromés ;
## - Fury : clous sur les pneus, crête de pointes, plaques de blindage, crâne de capot, flammes bleues.
## Plus la rampe de gyrophares des skins (police, pompiers...).
## Seul le joueur porte ces équipements ; chaque groupe est un seul maillage (KitMesh)
## qui se détache comme les autres pièces.

const GOLD := Color(0.95, 0.72, 0.2, 0.2)
const LAMP := Color(1.0, 0.97, 0.85, 0.45)

static var _gold: StandardMaterial3D


static func _mi(car: Car, mesh: Mesh, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	car.model.add_child(mi)
	return mi


static func build(car: Car, kit: Array, liv: Dictionary) -> void:
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var m: Dictionary = VehicleTypes.meta(car.type_id)
	var L: float = t["L"]
	var W: float = t["W"]
	var H: float = t["H"]
	var rd: float = t["ride"]
	var wr: float = t["wr"]
	var shape: String = t.get("shape", "")
	var roof: Array = m.get("roof", [rd + H + float(t["cabH"]), 0.0])
	var fz: float = m.get("fz", L * 0.5)
	var body := Color(car.paint_color, 0.45)
	var k: KitMesh

	if kit.has("spoiler"):
		var rt: float = rd + H
		match shape:
			"box": rt = rd + 2.2
			"dump": rt = 2.0 * wr + 1.41
			"tow": rt = 2.0 * wr + 0.3
			"bus": rt = roof[0]
		var hg := 0.64 if shape == "coupe" else 0.3
		k = KitMesh.new()
		k.box(Vector3(W * 0.92, 0.05, 0.4), Transform3D(Basis(Vector3.RIGHT, -0.08), Vector3(0.0, hg + 0.03, 0.0)), body)
		for x in [-0.32, 0.32]:
			k.box(Vector3(0.05, hg, 0.18), Transform3D(Basis(), Vector3(x * W, hg * 0.5, 0.0)), KitMesh.DARK)
		for x in [-0.46, 0.46]:
			k.box(Vector3(0.03, 0.16, 0.44), Transform3D(Basis(), Vector3(x * W, hg + 0.06, 0.0)), body)
		var sp := _mi(car, k.commit(), Vector3(0.0, rt - 0.02, -L * 0.5 + (0.2 if shape == "coupe" else 0.4)))
		car.damage.add_part(sp, 1, 22.0, 0.2)

	if kit.has("scoop") and m.has("hood"):
		var hood: Array = m["hood"]
		k = KitMesh.new()
		k.box(Vector3(W * 0.3, 0.13, 0.55), Transform3D(), body)
		k.box(Vector3(W * 0.24, 0.08, 0.02), Transform3D(Basis(), Vector3(0.0, 0.0, 0.28)), KitMesh.DARK)
		car.damage.add_part(_mi(car, k.commit(), Vector3(0.0, float(hood[0]) + 0.05, float(hood[1]))), 0, 40.0, 0.15)

	if kit.has("skirts"):
		var z0 := (-car.b + 0.7 if t.get("tandem", false) else -car.b) + wr + 0.12
		var z1 := car.a - wr - 0.12
		if z1 > z0 + 0.3:
			for s in [1.0, -1.0]:
				k = KitMesh.new()
				k.box(Vector3(0.07, 0.16, z1 - z0), Transform3D(), body)
				car.damage.add_part(_mi(car, k.commit(), Vector3(s * (W * 0.5 + 0.02), rd + 0.06, (z0 + z1) * 0.5)), 2 if s > 0.0 else 3, 30.0, 0.05)

	if kit.has("splitter"):
		k = KitMesh.new()
		k.box(Vector3(W * 0.96, 0.035, 0.32), Transform3D(), KitMesh.DARK)
		car.damage.add_part(_mi(car, k.commit(), Vector3(0.0, rd + 0.03, fz + 0.04)), 0, 18.0, 0.03)

	if kit.has("lightbar"):
		var y: float = float(roof[0]) + 0.13
		var z: float = float(roof[1]) + 0.45
		k = KitMesh.new()
		k.box(Vector3(W * 0.62, 0.06, 0.08), Transform3D(Basis(), Vector3(0.0, y - 0.07, z)), KitMesh.DARK)
		for i in 4:
			k.cone(Vector3((i - 1.5) * W * 0.14, y, z + 0.01), Vector3.BACK, 0.085, 0.085, 0.06, LAMP, 12)
		car.damage.add_part(_mi(car, k.commit()), 0, 30.0, 0.1)

	if kit.has("pipes"):
		k = KitMesh.new()
		for s in [-1.0, 1.0]:
			k.cone(Vector3(s * W * 0.28, rd + 0.12, -L * 0.5 + 0.06 - 0.21), Vector3.BACK, 0.075, 0.065, 0.42, KitMesh.CHROME, 12)
		car.damage.add_part(_mi(car, k.commit()), 1, 25.0, 0.06)

	if kit.has("goldrims"):
		for w in car.wheels:
			for piv in w["nodes"]:
				var wm := (piv as Node3D).get_child(0) as MeshInstance3D
				if _gold == null:
					# Même jante, teintée or.
					_gold = (wm.mesh.surface_get_material(2) as StandardMaterial3D).duplicate()
					_gold.albedo_color = Color(1.0, 0.72, 0.22)
					_gold.metallic = 0.6
					_gold.roughness = 0.3
				wm.set_surface_override_material(2, _gold)

	if kit.has("studs"):
		var ww: float = t["ww"]
		k = KitMesh.new()
		for i in 12:
			var a := TAU * i / 12.0
			var d := Vector3(0.0, cos(a), sin(a))
			for x in [-ww * 0.25, ww * 0.25]:
				k.spike(Vector3(x, 0.0, 0.0) + d * (wr - 0.02), d, 0.025, 0.07)
		var sm := k.commit()
		for w in car.wheels:
			for piv in w["nodes"]:
				var wm := (piv as Node3D).get_child(0) as MeshInstance3D
				var st := MeshInstance3D.new()
				st.mesh = sm
				st.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				wm.add_child(st)

	if kit.has("roofspikes"):
		k = KitMesh.new()
		for i in 5:
			k.spike(Vector3(0.0, float(roof[0]) - 0.01, float(roof[1]) + (i - 2) * 0.32), Vector3(0.0, 1.0, -0.3), 0.05, 0.36)
		car.damage.add_part(_mi(car, k.commit()), 0, 60.0, 0.1)

	if kit.has("plates"):
		# Plaques supplémentaires, plus basses, devant et derrière les roues.
		for s in [1.0, -1.0]:
			k = KitMesh.new()
			for zz in [0.4, -0.4]:
				k.box(Vector3(0.05, H * 0.36, L * 0.14), Transform3D(Basis(Vector3.FORWARD, s * 0.06), Vector3(s * (W * 0.5 + 0.08), rd + H * 0.3, zz * L)), KitMesh.RUST)
				for i in 3:
					k.sphere(Vector3(s * (W * 0.5 + 0.11), rd + H * 0.42, zz * L + (i - 1) * L * 0.045), Vector3.ONE * 0.025, KitMesh.STEEL, 5, 3)
			car.damage.add_part(_mi(car, k.commit()), 2 if s > 0.0 else 3, 32.0, 0.05)

	if kit.has("skull"):
		k = KitMesh.new()
		k.sphere(Vector3(0.0, 0.2, 0.0), Vector3(0.17, 0.156, 0.187), KitMesh.BONE)
		k.box(Vector3(0.2, 0.09, 0.16), Transform3D(Basis(), Vector3(0.0, 0.06, 0.06)), KitMesh.BONE)
		for x in [-0.065, 0.065]:
			k.sphere(Vector3(x, 0.22, 0.15), Vector3.ONE * 0.045, KitMesh.DARK, 6, 4)
		var pos := Vector3(0.0, float(roof[0]), float(roof[1]) + 0.6)
		if m.has("hood"):
			pos = Vector3(0.0, float(m["hood"][0]), fz - 0.42)
		car.damage.add_part(_mi(car, k.commit(), pos), 0, 30.0, 0.15)

	if kit.has("blueflame"):
		car.flame_blue = true

	# Rampe de gyrophares des skins.
	var sk := Shop.skin(liv.get("sk", ""))
	if sk.has("bar"):
		var y: float = float(roof[0]) + 0.05
		var z: float = float(roof[1]) + 0.2
		var lc := Color(0.15, 0.35, 1.0, 0.3) if sk["bar"] == "blue" else Color(1.0, 0.5, 0.05, 0.3)
		k = KitMesh.new()
		k.box(Vector3(W * 0.5, 0.05, 0.22), Transform3D(Basis(), Vector3(0.0, y, z)), KitMesh.DARK)
		for s in [-1.0, 1.0]:
			k.box(Vector3(W * 0.2, 0.09, 0.18), Transform3D(Basis(), Vector3(s * W * 0.13, y + 0.07, z)), lc)
		k.box(Vector3(W * 0.05, 0.07, 0.18), Transform3D(Basis(), Vector3(0.0, y + 0.06, z)), LAMP)
		car.damage.add_part(_mi(car, k.commit()), 0, 30.0, 0.1)
