class_name ShopKit
extends RefCounted
## Équipements achetés au garage (étape 6), repris de Car.build du jeu web :
## - Classique et Nawak : aileron, prise d'air de capot, jupes latérales, lame avant,
##   rampe de phares, jantes dorées, échappements chromés ;
## - Fury : clous sur les pneus, crête de pointes, plaques de blindage, crâne de capot, flammes bleues.
## (La rampe de gyrophares des skins est posée par Livery.apply, voir car_extras.gd.)
## Seul le joueur porte ces équipements ; chaque groupe est un seul maillage (KitMesh)
## qui se détache comme les autres pièces.


static func _mi(car: Car, mesh: Mesh, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	car.model.add_child(mi)
	return mi


## Modèles dont le grand aileron occupe la place de celui de la boutique : ce dernier le remplace (web : KITSP).
const OWN_WING := ["ec", "w2", "u8"]


static func build(car: Car, kit: Array, _liv: Dictionary) -> void:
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
	var hood := VehicleTypes.hood_anchor(m)
	# Couleur de carrosserie unie (this.solid du jeu web : rugosité 0,42, 0,7 en Fury, métal 0,35).
	var body := Color(car.paint_color, 0.7 if car.fury else 0.42)
	var k: KitMesh

	if kit.has("spoiler"):
		if car.type_id in OWN_WING:
			car.damage.remove_part("spoiler")
		# Hauteur : haut du coffre mesuré sur le modèle, sinon d'après la forme.
		var rt: float = rd + H
		match shape:
			"box": rt = rd + 2.2
			"dump": rt = 2.0 * wr + 1.41
			"tow": rt = 2.0 * wr + 0.3
			"bus": rt = roof[0]
		if car.damage.rt > 0.0:
			rt = car.damage.rt
		var hg := 0.64 if shape == "coupe" else 0.3
		k = KitMesh.new()
		k.metal = 0.35
		k.box(Vector3(W * 0.92, 0.05, 0.4), Transform3D(Basis(Vector3.RIGHT, -0.08), Vector3(0.0, hg + 0.03, 0.0)), body)
		k.metal = -1.0
		for x in [-0.32, 0.32]:
			k.box(Vector3(0.05, hg, 0.16), Transform3D(Basis(), Vector3(x * W, hg * 0.5, 0.0)), KitMesh.DARK)
		for x in [-0.46, 0.46]:
			k.box(Vector3(0.03, 0.2, 0.48), Transform3D(Basis(), Vector3(x * W, hg + 0.06, 0.0)), KitMesh.DARK)
		var sp := _mi(car, k.commit(), Vector3(0.0, rt - 0.02, -L * 0.5 + (0.2 if shape == "coupe" else 0.4)))
		car.damage.add_part(sp, 1, 22.0, 0.2)

	if kit.has("scoop") and not hood.is_empty():
		k = KitMesh.new()
		k.metal = 0.35
		k.box(Vector3(W * 0.3, 0.13, 0.55), Transform3D(), body)
		k.metal = -1.0
		k.box(Vector3(W * 0.24, 0.08, 0.02), Transform3D(Basis(), Vector3(0.0, 0.0, 0.28)), KitMesh.DARK)
		car.damage.add_part(_mi(car, k.commit(), Vector3(0.0, float(hood[0]) + 0.05, float(hood[1]))), 0, 40.0, 0.15)

	if kit.has("skirts"):
		var z0 := (-car.b + float(t.get("tsp", 1.4)) * 0.5 if t.get("tandem", false) else -car.b) + wr + 0.12
		var z1 := car.a - wr - 0.12
		if z1 > z0 + 0.3:
			for s in [1.0, -1.0]:
				k = KitMesh.new()
				k.metal = 0.35
				k.box(Vector3(0.07, 0.16, z1 - z0), Transform3D(), body)
				car.damage.add_part(_mi(car, k.commit(), Vector3(s * (W * 0.5 + 0.02), rd + 0.06, (z0 + z1) * 0.5)), 2 if s > 0.0 else 3, 30.0, 0.05)

	if kit.has("splitter"):
		k = KitMesh.new()
		k.box(Vector3(W * 0.96, 0.035, 0.32), Transform3D(), KitMesh.DARK)
		car.damage.add_part(_mi(car, k.commit(), Vector3(0.0, rd + 0.03, fz + 0.04)), 0, 18.0, 0.03)

	if kit.has("lightbar"):
		var y: float = float(roof[0]) + 0.13
		var z: float = float(roof[1]) + 0.45
		# Barre fixe et 4 phares ronds, qui s'éteignent avec les phares (lamp du jeu web).
		k = KitMesh.new()
		k.box(Vector3(W * 0.62, 0.06, 0.08), Transform3D(Basis(), Vector3(0.0, y - 0.07, z)), KitMesh.DARK)
		_mi(car, k.commit())
		for i in 4:
			CarExtras.lamp(car, Vector3((i - 1.5) * W * 0.14, y, z + 0.04), 0.17)

	if kit.has("pipes"):
		k = KitMesh.new()
		for s in [-1.0, 1.0]:
			k.cone(Vector3(s * W * 0.28, rd + 0.12, -L * 0.5 + 0.06 - 0.21), Vector3.BACK, 0.075, 0.065, 0.42, KitMesh.CHROME, 12)
		car.damage.add_part(_mi(car, k.commit()), 1, 25.0, 0.06)

	if kit.has("goldrims"):
		# Jante (2e enfant de la partie tournante) en or : MAT.gold du jeu web.
		for w in car.wheels:
			for piv in w["nodes"]:
				((piv as Node3D).get_child(0).get_child(1) as MeshInstance3D).material_override = CarMats.gold()

	if kit.has("studs"):
		# Clous : 14 × 2 en quinconce (mkStuds du jeu web), sur la partie tournante.
		var sm := WheelMesh.studs(wr, float(t["ww"]))
		for w in car.wheels:
			for piv in w["nodes"]:
				var st := MeshInstance3D.new()
				st.mesh = sm
				st.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				(piv as Node3D).get_child(0).add_child(st)

	if kit.has("roofspikes"):
		k = KitMesh.new()
		for i in 5:
			k.spike(Vector3(0.0, float(roof[0]) - 0.01, float(roof[1]) + (i - 2) * 0.32), Vector3(0.0, 1.0, -0.3), 0.05, 0.36)
		_mi(car, k.commit())     # fixées au toit, comme dans le jeu web

	if kit.has("plates"):
		# Deux plaques de rouille par flanc (jeu web : Hh·0,46 de haut, L·0,2 de long, à ±0,26 L).
		for s in [1.0, -1.0]:
			for zz in [0.26, -0.26]:
				k = KitMesh.new()
				k.box(Vector3(0.05, H * 0.46, L * 0.2), Transform3D(), KitMesh.RUST)
				car.damage.add_part(_mi(car, k.commit(), Vector3(s * (W * 0.5 + 0.06), rd + H * 0.42, zz * L)), 2 if s > 0.0 else 3, 32.0, 0.05)

	if kit.has("skull"):
		k = KitMesh.new()
		k.sphere(Vector3(0.0, 0.2, 0.0), Vector3(0.17, 0.156, 0.187), KitMesh.BONE)
		k.box(Vector3(0.2, 0.09, 0.16), Transform3D(Basis(), Vector3(0.0, 0.06, 0.06)), KitMesh.BONE)
		for x in [-0.065, 0.065]:
			k.sphere(Vector3(x, 0.22, 0.15), Vector3.ONE * 0.045, KitMesh.DARK, 6, 4)
		var pos := Vector3(0.0, float(roof[0]), float(roof[1]) + 0.6)
		if not hood.is_empty():
			pos = Vector3(0.0, float(hood[0]), fz - 0.42)
		car.damage.add_part(_mi(car, k.commit(), pos), 0, 30.0, 0.15)

	if kit.has("blueflame"):
		car.flame_blue = true
