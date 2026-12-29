extends Node3D
## Vitres des portes arrachées : mêmes états que vitres_portes.js (vitre partie en entier avec sa porte, ou éclats restés au cadre).
## godot --headless --path . res://tools/regression/vitres_portes.tscn -- web=/chemin/etats.json [ids=ji,rd|all] [part=0/3] [q=1] [out=/chemin/vue.png : image, sans --headless]
## web : sortie json= de vitres_portes.js, même qualité. Chaque ouvrant latéral est arraché à son tour. Code de sortie 1 si un état diffère.

var A := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			A[kv[0]] = kv[1]
	SaveGame.load_game()
	SaveGame.data["quality"] = Quality.preset(int(A.get("q", "1")))
	Main.no_save = true
	var ids: Array = VehicleTypes.TYPES.keys() if A.get("ids", "all") == "all" else Array(String(A["ids"]).split(","))
	if A.has("part"):
		var pn := String(A["part"]).split("/")
		ids = ids.filter(func(id: String) -> bool: return ids.find(id) % int(pn[1]) == int(pn[0]))
	var web: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(A["web"])) if A.has("web") else {}
	var ko := 0
	for id: String in ids:
		var got := await _essai(id)
		var want: Array[String] = []
		for r: Dictionary in web.get(id, []):
			want.append(_ligne(String(r["p"]).rstrip("0123456789"), Vector3(r["c"][0], r["c"][1], r["c"][2]), r["z"]))
		got.sort()
		want.sort()
		var ok := not A.has("web") or (web.has(id) and got == want)
		ko += int(not ok)
		print(id, " ", got if not got.is_empty() else "aucune vitre emportée", " ok" if ok else " ÉCART, web : %s" % [want])
	print("VITRES PORTES ", "OK" if ko == 0 else "ECHEC %d" % ko, " : ", ids.size(), " véhicules")
	get_tree().quit(0 if ko == 0 else 1)


## Porte et côté, centre de la vitre à 5 cm près, état final.
func _ligne(p: String, c: Vector3, z: float) -> String:
	return "%s %.1f %.1f %s" % [p, c.y, c.z, "partie" if z > 1.5 else "éclats"]


func _essai(id: String) -> Array[String]:
	var arena := Arena.new()
	arena.setup(0)
	var fx := Fx.new(arena)
	add_child(fx)
	var car := Car.new()
	car.setup(id, arena, Color(0.17, 0.37, 0.68), "classic")
	car.hold = true
	car.freeze = true
	add_child(car)
	for i in 2:
		await get_tree().process_frame
	var d := car.damage
	var out: Array[String] = []
	for p in d._parts.duplicate():
		if p["done"] or not p.has("pid") or not (p["lo"]["k"] in ["door", "slide", "leaf"]):
			continue
		var av := d.pn.duplicate()
		d._drop_part(p, Vector3.UP)
		for i in d._panes.size():
			if d.pn[i].z != av[i].z and d._panes[i]["k"] != 1:
				out.append(_ligne(String(p["lo"]["k"]) + ("L" if p["lo"]["s"] > 0.0 else "R"), d._panes[i]["c"], d.pn[i].z))
	if A.has("out"):
		var cam := Camera3D.new()
		add_child(cam)
		cam.fov = 48.0
		cam.look_at_from_position(car.global_position + Vector3(4.4, 2.3, -0.9), car.global_position + Vector3(0.9, 1.6, -0.4))
		cam.make_current()
		var sun := DirectionalLight3D.new()
		add_child(sun)
		sun.look_at_from_position(Vector3(5.0, 6.0, 3.0), Vector3.ZERO)
		for i in 40:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png(A["out"])
	car.queue_free()
	fx.queue_free()
	await get_tree().process_frame
	return out
