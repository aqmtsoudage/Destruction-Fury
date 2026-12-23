extends SceneTree
## Contrôle géométrique des vitres et de la garniture de la vue cockpit, 33 modèles, High et xHigh.
## godot --headless --path . --script tools/regression/cockpit_fit.gd
## La tôle qui ferme encore la vue derrière les vitres est mesurée sur chaque modèle, pas supposée d'après une liste.
## En option, après « -- » : identifiants à contrôler seuls.

var errs := 0
var what := ""


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	var ck := load("res://scripts/vehicle/car_cockpit.gd")
	var vt := load("res://scripts/data/vehicle_types.gd")
	var ids: Array = OS.get_cmdline_user_args() if OS.get_cmdline_user_args().size() > 0 else vt.TYPES.keys()
	for q in [2, 3]:
		save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
		for id: String in ids:
			what = "%d %s" % [q, id]
			var start := Time.get_ticks_usec()
			var w: Dictionary = ck._window(id)
			var mid := Time.get_ticks_usec()
			var tm: ArrayMesh = ck._trim(id) if w.has("rim") else null
			var end := Time.get_ticks_usec()
			var f: Dictionary = ck._fit(id)
			var e: Vector3 = f["eye"]
			ok(e.is_finite(), "œil")
			if not ok(w.has("rim") and w.has("side") and w.has("opening"), "vitres trouvées"):
				continue
			ok(f["y1"] > f["y0"] and e.y > f["y0"] and e.y < f["y1"], "œil à hauteur du pare-brise")
			ok(e.z <= float(f["zt"]) - 0.29, "recul de l'œil")
			# La correction de vue ne change pas la limite historique utilisée par les dégâts.
			ok(ck.eye(id, false).is_finite(), "limite des dégâts")
			# Coque pleine sous le vitrage : découpée. Sinon elle doit être réellement percée.
			var open: bool = w.has("texture")
			var tri := paint_faces(id, q)
			# Chaque flanc à part : un fourgon peut n'avoir une vitre que d'un côté.
			var shut := [blocked(w, tri, w["rim"], 0.0), 0.0]
			for s in [-1.0, 1.0]:
				shut[1] = maxf(shut[1], blocked(w, tri, side_glass(id, q, s), s))
			ok(shut[0] < 0.03, "pare-brise fermé par la tôle")
			ok(shut[1] < 0.03, "vitres latérales fermées par la tôle")
			if open:
				ok(w["texture"].get_size() == Vector2(256, 256), "texture")
				ok(w["fd"].y > 0.0 and w["sd"].y > 0.0, "découpe des côtés")
			# Garniture : devant la vitre, symétrique, à moins de 25 cm du bord du pare-brise.
			if not ok(tm != null and tm.get_surface_count() == 1, "garniture"):
				continue
			var bb := tm.get_aabb()
			ok(absf(bb.position.x + bb.end.x) < 0.001, "garniture symétrique")
			ok(bb.end.y < float(f["roof_in"]) + 0.12 and bb.position.y > float(f["y0"]) - 0.3, "garniture autour du pare-brise")
			print("FIT ", q, " ", id, " ", "OPEN" if open else "NATIVE", " tôle devant : pare-brise=", snappedf(shut[0], 0.001), " côtés=", snappedf(shut[1], 0.001),
				" vitres=", (mid - start) / 1000, " ms garniture=", (end - mid) / 1000, " ms œil=", e.snappedf(0.001))
	print("COCKPIT FIT OK" if errs == 0 else "COCKPIT FIT ÉCHEC : %d" % errs)
	quit(mini(errs, 1))


func ok(cond: bool, label: String) -> bool:
	if not cond:
		errs += 1
		printerr("ÉCHEC ", what, " : ", label)
	return cond


## Triangles de la tôle peinte de la caisse, dans le repère du véhicule.
func paint_faces(id: String, q: int) -> PackedVector3Array:
	var path := "res://assets/vehicles/xq/%s.glb" % id
	if q < 3 or not ResourceLoader.exists(path):
		path = "res://assets/vehicles/%s.glb" % id
	var root := (load(path) as PackedScene).instantiate() as Node3D
	var tri := PackedVector3Array()
	for n in root.find_children("*__paint*", "MeshInstance3D", true, false):
		var bits := String(n.name).split("__")
		if bits[0] != "def" and bits[0] != "static":
			continue
		var x: Transform3D = load("res://scripts/vehicle/car_cockpit.gd")._rel(n, root)
		tri.append_array(x * (n as MeshInstance3D).mesh.get_faces())
	root.free()
	return tri


## Vitres d'un seul flanc (s = signe de x) : même tri et même grille que CarCockpit._window.
func side_glass(id: String, q: int, s: float) -> Dictionary:
	var ck := load("res://scripts/vehicle/car_cockpit.gd")
	var cab: Dictionary = load("res://scripts/data/vehicle_types.gd").meta(id).get("cab", {})
	var path := "res://assets/vehicles/xq/%s.glb" % id
	if q < 3 or not ResourceLoader.exists(path):
		path = "res://assets/vehicles/%s.glb" % id
	var root := (load(path) as PackedScene).instantiate() as Node3D
	var panes: Array[Dictionary] = []
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var bits := String(n.name).split("__")
		if bits.size() > 2 and bits[2] == "glass" and (bits[0] == "static" or bits[0] == "def"):
			ck._panes((n as MeshInstance3D).mesh, ck._rel(n, root), false, panes)
	root.free()
	var tri := PackedVector3Array()
	for p in panes:
		if p["a"] < 0.08 or p["y"] < float(cab.get("yb", 0.9)) - 0.1 or p["y"] > float(cab.get("yt", 1.35)) + 0.1 or p["nx"] <= p["nz"] or p["nx"] <= 0.4:
			continue
		var t: PackedVector3Array = p["t"]
		for i in range(0, t.size(), 3):
			if (t[i].x + t[i + 1].x + t[i + 2].x) * s > 0.0:
				for k in 3:
					tri.append(Vector3(t[i + k].z, t[i + k].y, absf(t[i + k].x)))
	return ck._raster(tri)


## Même règle que ck_window (shaders/cockpit_window.gdshaderinc), avec la texture envoyée au shader.
func cut_at(w: Dictionary, im: Image, p: Vector3) -> bool:
	var a := (Vector2(p.x, p.y) - Vector2(w["rect"].x, w["rect"].y)) / Vector2(w["rect"].z, w["rect"].w)
	var b := (Vector2(p.z, p.y) - Vector2(w["rect_s"].x, w["rect_s"].y)) / Vector2(w["rect_s"].z, w["rect_s"].w)
	if a.x > 0.0 and a.y > 0.0 and a.x < 1.0 and a.y < 1.0:
		var f := im.get_pixelv(Vector2i(a * 256.0))
		var c: float = p.z - w["fd"].x - f.r * w["fd"].y
		if f.g > 0.5 and c > -0.4 and c < 0.22:
			return true
	if b.x > 0.0 and b.y > 0.0 and b.x < 1.0 and b.y < 1.0:
		var s := im.get_pixelv(Vector2i(b * 256.0))
		var d: float = absf(p.x) - w["sd"].x - s.b * w["sd"].y
		return s.a > 0.5 and d > -0.16 and d < 0.025
	return false


## Part du vitrage (pare-brise, ou vitres latérales) derrière laquelle une tôle non découpée ferme la vue, à moins de
## 25 cm du verre. Points espacés de 8, entourés de verre.
func blocked(w: Dictionary, tri: PackedVector3Array, grid: Dictionary, s: float) -> float:
	var side := s != 0.0
	if not ok(not grid.is_empty(), "vitres du flanc trouvées"):
		return 1.0
	var im: Image = w["texture"].get_image() if w.has("texture") else null
	var d: PackedFloat32Array = grid["d"]
	var lo: Vector2 = grid["lo"]
	var span: Vector2 = grid["span"]
	var hit := {}
	const S := 8
	for y in range(S, 256 - S, S):
		for x in range(S, 256 - S, S):
			var i := y * 256 + x
			if d[i] > -999.0 and d[i - S] > -999.0 and d[i + S] > -999.0 and d[i - S * 256] > -999.0 and d[i + S * 256] > -999.0:
				hit[Vector2i(x, y)] = false
	ok(hit.size() > 40, "assez de points de mesure")
	for t in range(0, tri.size(), 3):
		if (tri[t].x + tri[t + 1].x + tri[t + 2].x) * s < 0.0:
			continue
		var v0 := Vector3(tri[t].z, tri[t].y, absf(tri[t].x)) if side else tri[t]
		var v1 := Vector3(tri[t + 1].z, tri[t + 1].y, absf(tri[t + 1].x)) if side else tri[t + 1]
		var v2 := Vector3(tri[t + 2].z, tri[t + 2].y, absf(tri[t + 2].x)) if side else tri[t + 2]
		var a := (Vector2(v0.x, v0.y) - lo) / span * 256.0
		var b := (Vector2(v1.x, v1.y) - lo) / span * 256.0
		var c := (Vector2(v2.x, v2.y) - lo) / span * 256.0
		var mn := a.min(b).min(c) / S
		var mx := a.max(b).max(c) / S
		var det := (b - a).cross(c - a)
		if absf(det) < 1e-6 or mx.x < 0.0 or mx.y < 0.0 or mn.x > 32.0 or mn.y > 32.0:
			continue
		for y in range(maxi(0, ceili(mn.y - 0.1)), mini(32, floori(mx.y) + 1)):
			for x in range(maxi(0, ceili(mn.x - 0.1)), mini(32, floori(mx.x) + 1)):
				var k := Vector2i(x, y) * S
				if hit.get(k, true):
					continue
				var p := Vector2(k) + Vector2(0.5, 0.5) - a
				var u := p.cross(c - a) / det
				var v := (b - a).cross(p) / det
				if u < 0.0 or v < 0.0 or u + v > 1.0:
					continue
				var z := v0.z + u * (v1.z - v0.z) + v * (v2.z - v0.z)
				var e := z - d[k.y * 256 + k.x]
				if e < -0.25 or e > (0.02 if side else 0.12):
					continue
				var h := lo + (Vector2(k) + Vector2(0.5, 0.5)) / 256.0 * span
				if im == null or not cut_at(w, im, Vector3(z, h.y, h.x) if side else Vector3(h.x, h.y, z)):
					hit[k] = true
	return float(hit.values().count(true)) / maxi(hit.size(), 1)
