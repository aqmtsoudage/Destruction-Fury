extends Node3D
## Enfoncement de la carrosserie et moteur rigide : mêmes chocs que enfoncement_web.js.
## xvfb-run -a godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 res://tools/regression/enfoncement.tscn --
##   [ids=g1,rv|all] [part=0/3] [q=0] [out=/chemin/res.json] [boites=/chemin/boites.json] [web=/chemin/web.json]
## boites : bloc moteur à mesurer (sortie « boite » d'une version qui le connaît), pour une version plus ancienne.
## web : résultats de enfoncement_web.js ; le recul sans hasard (net) doit être le même à 2 cm près.
## Mêmes relevés que le web (av, ar, fl, blx, bly, blz, rec, ecart, net, cg), sur la tôle déplacée par CarDamage.disp_at, plis compris ;
## cg : écart en mm entre disp_at et la carte graphique, hors plis (avec --headless : non mesuré). Code de sortie 1 si une cible est manquée.

const PT := 2.2
const MO := 10.4
const GR := 28.6
const N := 400

var A := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			A[kv[0]] = kv[1]
	SaveGame.load_game()
	SaveGame.data["quality"] = Quality.preset(int(A.get("q", "0")))
	Main.no_save = true
	var ids: Array = VehicleTypes.TYPES.keys() if A.get("ids", "all") == "all" else Array(String(A["ids"]).split(","))
	if A.has("part"):
		var pn := String(A["part"]).split("/")
		ids = ids.filter(func(id: String) -> bool: return ids.find(id) % int(pn[1]) == int(pn[0]))
	var boxes: Dictionary = _json("boites", {})
	var web := {}
	for o: Dictionary in _json("web", []):
		web[o["id"]] = o
	var out := []
	var ko := 0
	for id: String in ids:
		var r: Dictionary = await _essai(id, boxes.get(id))
		out.append(r)
		ko += int(not _bilan(r, web.get(id, {})))
	if A.has("out"):
		var f := FileAccess.open(A["out"], FileAccess.WRITE)
		f.store_string(JSON.stringify(out))
		f.close()
	print("ENFONCEMENT ", "OK" if ko == 0 else "ECHEC %d" % ko, " : ", out.size(), " véhicules")
	get_tree().quit(0 if ko == 0 else 1)


func _json(k: String, def: Variant) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string(A[k])) if A.has(k) else def


func _essai(id: String, box: Variant) -> Dictionary:
	var arena := Arena.new()
	arena.setup(0)
	var fx := Fx.new(arena)
	add_child(fx)
	var car := Car.new()
	car.setup(id, arena, Color(0.17, 0.37, 0.68), "classic")
	car.hold = true
	car.freeze = true
	add_child(car)
	await get_tree().process_frame
	var d: Variant = car.damage      # sans type : une version plus ancienne n'a pas toutes ces variables
	var T: Dictionary = VehicleTypes.TYPES[id]
	var V: Dictionary = d._m
	var hl := float(T["L"]) * 0.5
	var hw := float(T["W"]) * 0.5
	var zf: float = hl - float(V["hz"][0]) if V.get("hz") != null else 1.0
	var zr: float = hl + float(V["tz"][0]) if V.get("tz") != null else 1.0
	zf = maxf(zf, 0.6 if V.get("cabover", false) else 0.9)
	zr = maxf(zr, 0.9)
	# Tôle : caisse et ouvrants ; moteur : _engine, ou bac trunkin derrière les sièges.
	var P := PackedVector3Array()
	var sheets: Array[MeshInstance3D] = []
	for mi: MeshInstance3D in car.model.find_children("*", "MeshInstance3D", true, false):
		var m := mi.material_override as ShaderMaterial
		if mi.mesh and m and m.shader and m.shader.resource_path.ends_with("car_paint.gdshader"):
			sheets.append(mi)
	var tris := PackedInt32Array()
	for mi in sheets:
		var off: Variant = mi.get_instance_shader_parameter("lpos_off")
		var o: Vector3 = off if off != null else Vector3.ZERO
		for i in mi.mesh.get_surface_count():
			var a := mi.mesh.surface_get_arrays(i)
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var b := P.size()
			for p in v:
				P.append(p + o)
			var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(v.size()))
			for t in ix:
				tris.append(b + t)
	var M := PackedVector3Array()
	var em: Mesh = d._engine.mesh if d._engine else null
	var hid: Dictionary = CarDamage._hid_cache.get(id, {})
	if em == null and hid.has("trunkin") and hid.has("malle"):
		em = hid["trunkin" if d._eng.z < 0.0 else "malle"]
	if em:
		for i in em.get_surface_count():
			M.append_array(em.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
	var bx: Variant = box
	if bx == null and "_core_b" in d and d._core_b.w != 0.0:
		bx = [d._core_a.x, d._core_a.y, d._core_a.z, d._core_b.x, d._core_b.y, d._core_b.z, d._core_a.w]
	var Q := PackedVector3Array()
	var ca := Vector3.ZERO
	var cb := Vector3.ZERO
	if bx != null:
		ca = Vector3(bx[0], bx[1], bx[2])
		cb = Vector3(bx[3], bx[4], bx[5])
		var g := AABB(ca, cb - ca).grow(0.002)
		var st := maxi(1, M.size() / 1500)
		var B := AABB()
		for i in M.size():
			if g.has_point(M[i]):
				B = AABB(M[i], Vector3.ZERO) if Q.is_empty() else B.expand(M[i])
				if Q.is_empty() or i % st == 0 or B.position.x == M[i].x or B.end.x == M[i].x or B.position.y == M[i].y or B.end.y == M[i].y or B.position.z == M[i].z or B.end.z == M[i].z:
					Q.append(M[i])
	var front := ca.z + cb.z > 0.0
	# Tôle devant le bloc : points tous les 6 cm sur les triangles qui le couvrent.
	var near := []
	for t in range(0, tris.size() if not Q.is_empty() else 0, 3):
		var a := P[tris[t]]
		var b := P[tris[t + 1]]
		var c := P[tris[t + 2]]
		if (maxf(a.z, maxf(b.z, c.z)) < cb.z) if front else (minf(a.z, minf(b.z, c.z)) > ca.z):
			continue
		if maxf(a.x, maxf(b.x, c.x)) < ca.x or minf(a.x, minf(b.x, c.x)) > cb.x or maxf(a.y, maxf(b.y, c.y)) < ca.y or minf(a.y, minf(b.y, c.y)) > cb.y:
			continue
		near.append([a, b, c, clampi(ceili(maxf(a.distance_to(b), maxf(b.distance_to(c), c.distance_to(a))) / 0.06), 1, 24)])
	# Tôle mesurée : un point tous les 8 cm (la suite entière prend trop de temps en GDScript).
	var seen := {}
	var S := PackedVector3Array()
	for p in P:
		var k := Vector3i((p / 0.08).round())
		if not seen.has(k):
			seen[k] = true
			S.append(p)
	var y1: float = maxf(V["belt"][0], V["belt"][1]) if V.has("belt") else float(T["ride"]) + float(T["H"])
	var py := float(T["ride"])
	var CH := [["av_leger", 0.0, hl, 0.0, -1.0, PT, 1], ["av_moyen", 0.0, hl, 0.0, -1.0, MO, 1], ["av_gros", 0.0, hl, 0.0, -1.0, GR, 1],
		["ar_leger", 0.0, -hl, 0.0, 1.0, PT, 1], ["ar_moyen", 0.0, -hl, 0.0, 1.0, MO, 1], ["ar_gros", 0.0, -hl, 0.0, 1.0, GR, 1],
		["coin_moyen", hw * 0.84, hl * 0.92, -0.6, -0.8, MO, 1], ["coin_gros", hw * 0.84, hl * 0.92, -0.6, -0.8, GR, 1], ["coinar_gros", -hw * 0.84, -hl * 0.92, 0.6, 0.8, GR, 1],
		["cote_leger", hw, 0.1, -1.0, 0.0, PT, 1], ["cote_moyen", hw, 0.1, -1.0, 0.0, MO, 1], ["cote_gros", hw, 0.1, -1.0, 0.0, GR, 1],
		["av_cumul", 0.0, hl, 0.0, -1.0, GR, 5], ["ar_cumul", 0.0, -hl, 0.0, 1.0, GR, 5], ["cote_cumul", hw, 0.1, -1.0, 0.0, GR, 5]]
	var R := {}
	var wr := Vector3(4.0, 1.0, 0.0)
	for h: Array in CH:
		var nom: String = h[0]
		# Voiture remise à neuf (déformation seulement).
		for i in CarDamage.MAX_DENTS:
			d._dc[i] = Vector4.ZERO
			d._dv[i] = Vector4.ZERO
		d._crush = Vector4.ZERO
		d._bend = Vector4.ZERO
		d._roof_x = 0.0
		d._zv.fill(0.0)
		if "_core_r" in d:
			d._core_r = Vector4.ZERO
			d._core_lr = Vector2.ZERO
		for i in 4:
			car.zd[i] = 0.0
		for g in int(h[6]):
			seed(4242 + g * 97)
			var lx: float = h[1]
			var lz: float = h[2]
			var z := (0 if lz > 0.0 else 1) if absf(lz / hl) > absf(lx / hw) * 0.85 else (2 if lx > 0.0 else 3)
			var dd: float = h[5]
			var dg := dd * CarDamage.vis_gain(dd)
			car.zd[z] = minf(100.0, car.zd[z] + dd * 1.5)
			d._zv[z] = minf(100.0, d._zv[z] + dg * 1.5)
			d._dent_hit(Vector3(lx, py + 0.5, lz), Vector3(h[3], 0.0, h[4]).normalized(), null, dg)
			d.callv("_crush_step", [lx] if "_core_r" in d else [])
		var r := {"av": 0.0, "ar": 0.0, "fl": 0.0, "net": 0.0}
		for p in S:
			var e: Vector3 = d.disp_at(p, wr)
			if p.z > hl - zf:
				r["av"] = maxf(r["av"], -e.z)
			if p.z < -hl + zr:
				r["ar"] = maxf(r["ar"], e.z)
			if absf(p.x) > 0.6 * hw and p.y < y1:
				r["fl"] = maxf(r["fl"], -signf(p.x) * e.x)
		r["av_p"] = r["av"] / zf * 100.0
		r["ar_p"] = r["ar"] / zr * 100.0
		if not Q.is_empty():
			var b0 := AABB(Q[0], Vector3.ZERO)
			var b1 := AABB(Q[0] + d.disp_at(Q[0]), Vector3.ZERO)
			var rec := 0.0
			for p in Q:
				var e: Vector3 = d.disp_at(p, wr)
				b0 = b0.expand(p)
				b1 = b1.expand(p + e)
				rec = maxf(rec, absf(e.z))
			r["blx"] = b1.size.x / b0.size.x * 100.0
			r["bly"] = b1.size.y / b0.size.y * 100.0
			r["blz"] = b1.size.z / b0.size.z * 100.0
			r["rec"] = rec
			r["ecart"] = _ecart(d, near, ca, cb, front, b1, wr)
		# Sans hasard : graines fixes, petites bosses ôtées (comparé au web).
		for i in CarDamage.MAX_DENTS:
			if d._dc[i].w < 0.18:
				d._dc[i].w = 0.0
			d._dv[i].w = 7.3
		var side := nom.begins_with("cote")
		var ds := -1.0 if nom.contains("ar") else 1.0
		for i in range(-4, 5):
			for y: float in [0.3, 0.5, 0.7]:
				var p := Vector3(hw, py + float(T["H"]) * y, 0.1 + i * 0.2) if side else Vector3(i * 0.2 * hw, py + float(T["H"]) * y, ds * hl)
				var e: Vector3 = d.disp_at(p)
				r["net"] = maxf(r["net"], -e.x if side else -ds * e.z)
		d._crush.w = 0.02
		d._crush.z = 0.1
		d._bend = Vector4(-0.02, 0.03, 0.04, 0.01)
		if DisplayServer.get_name() != "headless" and nom in ["av_gros", "coinar_gros", "cote_cumul", "av_cumul"]:
			r["cg"] = await _carte(d, hl, hw, float(T["ride"]), float(T["H"]) + float(T["cabH"]))
		R[nom] = r
	var o := {"id": id, "LF": zf, "LR": zr, "av": front, "boite": bx, "nb": Q.size(), "R": R}
	car.queue_free()
	fx.queue_free()
	Fx.inst = null
	for i in 2:      # les effets partent avant l'arène qu'ils lisent
		await get_tree().process_frame
	arena.free()
	return o


## Plus petite place entre la tôle et la face du bloc (négative : la tôle est passée au travers).
func _ecart(d: Variant, near: Array, ca: Vector3, cb: Vector3, front: bool, b1: AABB, wr: Vector3) -> float:
	var gap := 9.0
	var new: bool = "_core_r" in d
	var xc := (ca.x + cb.x) * 0.5
	for t: Array in near:
		var a: Vector3 = (t[0] as Vector3) + d.disp_at(t[0], wr)
		var b: Vector3 = (t[1] as Vector3) + d.disp_at(t[1], wr)
		var c: Vector3 = (t[2] as Vector3) + d.disp_at(t[2], wr)
		var n: int = t[3]
		for i in n + 1:
			for j in n + 1 - i:
				var u := float(i) / n
				var w := float(j) / n
				var x := a * (1.0 - u - w) + b * u + c * w
				if x.x < b1.position.x + 0.01 or x.x > b1.end.x - 0.01 or x.y < b1.position.y + 0.01 or x.y > b1.end.y - 0.01:
					continue
				var z: float = (t[0] as Vector3).z * (1.0 - u - w) + (t[1] as Vector3).z * u + (t[2] as Vector3).z * w
				if z < cb.z + 0.04 if front else z > ca.z - 0.04:
					continue
				var r: float = d._core_r.x + d._core_r.y * (x.x - xc) if new else 0.0
				gap = minf(gap, (x.z - cb.z + r if front else ca.z + r - x.z) if new else (x.z - b1.end.z if front else b1.position.z - x.z))
	return gap


## Écart (mm) entre disp_at et dent_disp, sur N points au hasard, hors plis : la carte graphique écrit chaque composante sur 24 bits.
func _carte(d: Variant, hl: float, hw: float, ride: float, h: float) -> float:
	var img := Image.create_empty(N, 1, false, Image.FORMAT_RGBAF)
	var P := PackedVector3Array()
	for i in N:
		var p := Vector3(randf_range(-hw, hw), ride + randf() * h, randf_range(-hl, hl))
		P.append(p)
		img.set_pixel(i, 0, Color(p.x, p.y, p.z, 1.0))
	var sh := Shader.new()
	sh.code = "shader_type canvas_item;\nrender_mode unshaded, blend_disabled;\n#include \"res://shaders/car_dent.gdshaderinc\"\nuniform sampler2D pts : filter_nearest;\nvoid fragment() {\n\tivec2 c = ivec2(FRAGCOORD.xy);\n\tfloat a = 0.0;\n\tfloat b = 0.0;\n\tvec3 d = dent_disp(texelFetch(pts, ivec2(c.x, 0), 0).xyz, a, b);\n\tfloat v = clamp((d[c.y] + 2.0) / 4.0, 0.0, 0.999999) * 256.0;\n\tfloat r = floor(v);\n\tfloat g = floor((v - r) * 256.0);\n\tCOLOR = vec4(r / 255.0, g / 255.0, floor(((v - r) * 256.0 - g) * 256.0) / 255.0, 1.0);\n}\n"
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("pts", ImageTexture.create_from_image(img))
	_regle(d, m)
	m.set_shader_parameter("dent_wr", Vector3(4.0, 0.0, 0.0))
	var vp := SubViewport.new()
	vp.size = Vector2i(N, 3)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var q := ColorRect.new()
	q.size = Vector2(N, 3)
	q.material = m
	vp.add_child(q)
	add_child(vp)
	for i in 3:
		await RenderingServer.frame_post_draw
	var im := vp.get_texture().get_image()
	im.convert(Image.FORMAT_RGBA8)
	var by := im.get_data()
	var w := 0.0
	for i in N:
		var e := Vector3.ZERO
		for c in 3:
			var k := (c * N + i) * 4
			e[c] = (by[k] + (by[k + 1] + by[k + 2] / 256.0) / 256.0) / 256.0 * 4.0 - 2.0
		w = maxf(w, e.distance_to(d.disp_at(P[i])))
	vp.queue_free()
	return w * 1000.0


func _regle(d: Variant, m: ShaderMaterial) -> void:
	var u := {"dent_c": d._dc, "dent_v": d._dv, "dent_n": CarDamage.MAX_DENTS, "crush": d._crush, "crush_g": d._crush_g, "crush_h": d._crush_h, "frame_y": d._frame_y,
		"roof_front": d._roof_front, "roof_x": d._roof_x, "bend": d._bend}
	for k: String in ["dent_gain", "crush_k", "dent_cap", "posts", "core_a", "core_b", "core_r"]:
		if "_" + k in d:
			u[k] = d.get("_" + k)
	var l: Variant = d.get("_dent_lim")
	if l != null:
		u["dent_lim"] = l
	for k: String in u:
		m.set_shader_parameter(k, u[k])


func _bilan(o: Dictionary, web: Dictionary) -> bool:
	var R: Dictionary = o["R"]
	var F := PackedStringArray()
	var av: bool = o["av"]
	var ext := func(k: String, big: bool) -> float:
		var v := -999.0 if big else 999.0
		for r: Dictionary in R.values():
			if r.has(k):
				v = maxf(v, r[k]) if big else minf(v, r[k])
		return v
	if R["av_cumul"]["av_p"] > (43.0 if av else 53.0):
		F.append("avant")
	if R["ar_cumul"]["ar_p"] > (53.0 if av else 43.0):
		F.append("arrière")
	if R["cote_moyen"]["fl"] > 0.08 or R["cote_cumul"]["fl"] > 0.2:
		F.append("flanc")
	for q: Array in [["leger", 10.0], ["moyen", 20.0], ["gros", 30.0]]:
		if maxf(R["av_" + q[0]]["av_p"], R["ar_" + q[0]]["ar_p"]) > q[1]:
			F.append("choc %s trop profond" % q[0])
	if o["nb"] > 0:
		if minf(ext.call("blx", false), minf(ext.call("bly", false), ext.call("blz", false))) < 95.0:
			F.append("bloc écrasé")
		if ext.call("rec", true) > 0.101:
			F.append("recul du bloc")
		if ext.call("ecart", false) < 0.005:
			F.append("tôle dans le bloc")
	if ext.call("cg", true) > 5.0:
		F.append("processeur ≠ carte graphique")
	var dw := 0.0
	for k: String in web.get("R", {}):
		dw = maxf(dw, absf(float(web["R"][k]["net"]) - float(R[k]["net"])))
	if dw > 0.02:
		F.append("web ≠ Godot")
	var l := func(k: String, f: float, n: Array) -> String:
		return "/".join(n.map(func(q: String) -> String: return "%d" % roundi(R[q][k] * f)))
	print(o["id"], "  av% ", l.call("av_p", 1.0, ["av_leger", "av_moyen", "av_gros", "av_cumul"]), " ar% ", l.call("ar_p", 1.0, ["ar_leger", "ar_moyen", "ar_gros", "ar_cumul"]),
		" flanc cm ", l.call("fl", 100.0, ["cote_leger", "cote_moyen", "cote_gros", "cote_cumul"]),
		" bloc%% %d/%d/%d recul %d cm écart %d cm" % [roundi(ext.call("blx", false)), roundi(ext.call("bly", false)), roundi(ext.call("blz", false)), roundi(ext.call("rec", true) * 100.0), roundi(ext.call("ecart", false) * 100.0)] if o["nb"] > 0 else " moteur non affiché",
		" cpu/gpu %.1f mm" % ext.call("cg", true) if ext.call("cg", true) > -1.0 else " cpu/gpu non vérifié", " web %.1f cm" % (dw * 100.0) if not web.is_empty() else "", " ✗ " + ", ".join(F) if not F.is_empty() else " ok")
	return F.is_empty()
