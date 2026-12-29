extends SceneTree
## Mains, bras et volant de la vue cockpit, Godot : pendant de mains_web.js (mêmes scénarios, mêmes instants, même pas).
## godot --headless --path . --fixed-fps 60 --script tools/regression/mains.gd -- [id=ht] [q=1] [nuit=1] [arene=0] [fps=60] [web=/fichier.json]
##   [out=/dossier hors dépôt : captures, sans --headless, avec --fixed-fps 60] [scenes=repos,creneau,tenu,avant,lateral,vitesses] [film=1] [pas=2]
## La voiture est immobile, le braquage suit la loi du jeu (yr x 1,17 par seconde). Mesures : longueur des bras, angle du
## poignet, saut d'une main, main serrée présente, réponse du volant, jeu et pénétration de la main serrée sur la jante.
## partie=20 : en plus, vraie partie de 20 s en vue cockpit (gaz, gauche-droite, chocs réels et forcés) : mêmes critères.
## Passage des vitesses et geste humain : mêmes scénarios (vitesses, vitvirage) et mêmes seuils que mains_web.js.
## web : fichier json de mains_web.js (même véhicule, même fps) ; écart de 2 degrés, 5 mm et 0,05 de dose des correctifs de la manche au plus.
## Branches, planche, portière et vue dégagée se mesurent sur le web : même maillage, mêmes os. Finit par « MAINS OK ».

const SCEN := [
	["repos", "fixe-1", 90], ["repos", "fixe-0.5", 90], ["repos", "fixe0", 90], ["repos", "fixe0.5", 90], ["repos", "fixe1", 90],
	["creneau", "creneau", 150], ["tenu", "tenu", 210], ["avant", "avant", 75], ["lateral", "lateral", 75],
	["vitesses", "vitesses", 384], ["vitesses", "vitvirage", 384],
]

var _bad := 0
var _a := {}
var _car: Node3D
var _ck: Node3D
var _rim_line := PackedVector2Array()   # contour de la jante à méplat
var _m: Node


func _initialize() -> void:
	run.call_deferred()


func _ko(t: String, v: Variant = "") -> void:
	_bad += 1
	print("MAINS ECHEC ", t, " ", v)


## Braquage demandé à l'instant t.
func _cmd(n: String, t: float) -> float:
	if n.begins_with("fixe"):
		return float(n.trim_prefix("fixe"))
	if n == "creneau":
		return 0.0 if t < 0.1 else (-1.0 if t < 0.6 else (1.0 if t < 1.1 else (-1.0 if t < 1.35 else (1.0 if t < 1.6 else 0.0))))
	if n == "tenu":
		return 0.0 if t < 0.1 else (1.0 if t < 2.0 else 0.0)
	if n == "vitvirage":
		return 0.4 * sin(t * 2.6)
	return 0.0


## 1, 2, 3 en accélérant, 2, 1 en ralentissant, puis marche arrière : rapport et régime rapporté au seuil de montée.
func _gear(t: float) -> void:
	var g := 1
	var u := 0.0
	if t < 0.9:
		u = 0.55 + 0.45 * t / 0.9
	elif t < 2.1:
		g = 2
		u = 0.55 + 0.45 * (t - 0.9) / 1.2
	elif t < 3.3:
		g = 3
		u = 0.62 - 0.1635 * (t - 2.1) / 1.2
	elif t < 4.3:
		g = 2
		u = 0.75 - 0.2935 * (t - 3.3)
	elif t < 5.0:
		u = 0.6 - 0.4 * (t - 4.3) / 0.7
	else:
		g = -1
	g = mini(g, _car.gears.size())
	_car.gear = g
	_car.in_thr = 1.0 if g > 0 else 0.0
	_car.speed = u * 0.92 * _car.red * _car.wr / (_car.gears[g - 1] * _car.fin * 9.549) if g > 0 else -3.0


func _setup() -> void:
	_car.steer = 0.0
	for p: String in ["speed", "_ax_l", "_ay_x", "_vs_p", "_vs_pv", "_vs_r", "_vs_rv", "_vs_y", "_vs_yv", "mud", "slip_r"]:
		_car.set(p, 0.0)
	_car.gear = 1
	_car.in_thr = 0.0
	# Mêmes horloges à chaque scénario et dans les deux jeux.
	var A: Node = _ck.arms
	A.reset(0.0, 1)
	for p: String in ["_t", "_s", "_br"]:
		A.set(p, 0.0)
	for p: String in ["_rk", "_nr", "_ng"]:
		A.set(p, 0)
	A._rand = 0.4


## n images au pas dt à partir de l'image i0 ; choc = image du choc, ou -1.
func _play(n: String, i0: int, count: int, dt: float, choc := -1) -> Array:
	var q: float = float(load("res://scripts/data/vehicle_types.gd").TYPES[_car.type_id]["yr"]) * 1.17 * dt
	var out := []
	var arms: Node = _ck.arms
	for i in range(i0, i0 + count):
		if i == choc:
			var side := n == "lateral"
			var dv := 6.0 if side else 7.0
			var nl := Vector3(-1.0, 0.0, 0.0) if side else Vector3(0.0, 0.0, -1.0)
			_car._vs_pv -= nl.z * dv * 0.035
			_car._vs_rv += nl.x * dv * 0.03
			_car._vs_yv += dv * 0.06
			_ck.hit(nl.x, nl.z, dv)
		_car.steer += clampf(_cmd(n, i * dt) - _car.steer, -q, q)
		if n.begins_with("vit"):
			_gear(i * dt)
		_car._body_vis(dt)
		_ck._process(dt)
		var o := {"w": arms.th, "st": _car.steer, "h": [], "gs": arms._gs, "gk": arms.gk}
		var ax: Transform3D = _in_ck(arms)
		var at: Vector3 = ax.origin / ax.basis.get_scale().x	# longueurs à l'échelle du kit (habitacle modelé : volant et bras agrandis ensemble)
		for h in arms.hands:
			o["h"].append({"sh": h.sh + at, "el": h.el + at, "wr": h.wr + at, "ax": h.ax,
				"gp": h.gp + at, "a": h.wa, "g": h.g, "m": h.m, "ta": h.ta, "mc": Array(h.mc), "u": h.u, "gl": h.gl})
		# Pommeau affiché et creux de la main qui le tient, repère de la voiture.
		var li: int = arms.lever.i
		var lv: Dictionary = _ck._lever
		var kn: Vector3 = _ck.f["eye"] + arms.lever.k * Vector3(lv["x"], lv["z"], lv["z"])
		o["li"] = li
		o["pom"] = (lv["n"] as Node3D).transform * kn / float(lv["z"])
		o["pau"] = (arms.bones[li * 20 + 4] as Transform3D) * (CarArms._lvc * Vector3(-1.0 if li else 1.0, 1.0, 1.0)) + at
		out.append(o)
	return out


static func _wide(r: Vector2, v: float) -> Vector2:
	return Vector2(minf(r.x, v), maxf(r.y, v))


static func _v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## Place d'un nœud dans le poste de conduite, quel que soit son parent.
func _in_ck(n: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	while n != _ck:
		t = n.transform * t
		n = n.get_parent()
	return t


## Distance signée (mm) du gant à la jante, par main et par zone (1 main, 2 + k doigt k). Chaque facette est mesurée à ses
## sommets, au milieu de ses côtés et en son centre : en Low, elle touche la jante sans que ses sommets la touchent.
func _rim(truck: bool) -> Array:
	var arms: Node = _ck.arms
	var R := 0.235 if truck else 0.18
	var r := 0.0135 if truck else 0.0155
	var rz := 0.015 if truck else 0.019
	var inv: Transform3D = _in_ck(_ck._spin).affine_inverse() * _in_ck(arms)
	var out := [{}, {}]
	var bones: Array[Transform3D] = arms.bones
	for s in arms.mesh.get_surface_count():
		if arms.mesh.surface_get_material(s).resource_name != "ck_glove":
			continue
		var a: Array = arms.mesh.surface_get_arrays(s)
		var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var J: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var W: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
		var P := PackedVector3Array()
		for i in V.size():
			var p := Vector3.ZERO
			for k in 4:
				if W[i * 4 + k] > 0.0:
					p += (bones[J[i * 4 + k]] * V[i]) * W[i * 4 + k]
			P.append(inv * p)
		var I: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for f in range(0, I.size(), 3):
			var A := I[f]
			var B := I[f + 1]
			var C := I[f + 2]
			for q: Array in [[P[A], A], [P[B], B], [P[C], C], [(P[A] + P[B]) * 0.5, A], [(P[B] + P[C]) * 0.5, A], [(P[C] + P[A]) * 0.5, A],
					[(P[A] + P[B] + P[C]) / 3.0, A]]:
				var p: Vector3 = q[0]
				if absf(p.z) > 0.06:
					continue
				var bone := J[int(q[1]) * 4]
				var b := bone % 20
				var z := 1 if b < 5 else 2 + (b - 5) / 3
				var D: Dictionary = out[bone / 20]
				D[z] = minf(D.get(z, 1e9), _sd(p, R, r, rz))
	return out


## Écart au cercle de la jante ; volant à méplat (habitacle_ck.py, tore) : écart au contour, du côté de sa normale.
func _radial(p: Vector2, R: float) -> float:
	var x: Dictionary = _ck.hab["volant"]["x"] if _ck.hab.has("volant") else {}
	if not x.has("meplat") or p.y > float(x["meplat"][1]) - float(x["meplat"][0]) + 0.03:
		return p.length() - R
	if _rim_line.is_empty():
		var k := float(x["meplat"][1])
		var y0 := k - float(x["meplat"][0])
		for i in range(360, 721):
			var q := Vector2.from_angle(i * PI / 360.0) * R
			_rim_line.append(Vector2(q.x, y0 - k * tanh((y0 - q.y) / k) if q.y < y0 else q.y))
	var best := 1e9
	var side := 1.0
	for i in _rim_line.size() - 1:
		var a := _rim_line[i]
		var u := _rim_line[i + 1] - a
		var e := p - Geometry2D.get_closest_point_to_segment(p, a, a + u)
		if e.length() < best:
			best = e.length()
			side = -1.0 if e.cross(u) < 0.0 else 1.0
	return best * side


func _sd(p: Vector3, R: float, r: float, rz: float) -> float:
	var d := _radial(Vector2(p.x, p.y), R)
	var t := atan2(p.z / rz, d / r)
	for k in 4:
		var c := Vector2(r * cos(t), rz * sin(t))
		var e := Vector2(d, p.z) - c
		var tg := Vector2(-r * sin(t), rz * cos(t))
		t += e.dot(tg) / maxf(tg.length_squared() + e.dot(c), 1e-7)
	var l := Vector2(d - r * cos(t), p.z - rz * sin(t)).length() * 1000.0
	return -l if pow(d / r, 2.0) + pow(p.z / rz, 2.0) < 1.0 else l


func _shot(n: String) -> void:
	if not _a.has("out"):
		return
	_m.cam.shake = 0.0
	_m.cam._head = Vector3.ZERO
	_m.cam._head_v = Vector3.ZERO
	_m.cam._cockpit(1e-6, _car.global_transform, false)
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_viewport().get_texture().get_image().save_jpg("%s/%s_%s.jpg" % [_a["out"], _car.type_id, n], 0.92)
	RenderingServer.render_loop_enabled = false


func run() -> void:
	for s in OS.get_cmdline_user_args():
		_a[s.get_slice("=", 0)] = s.get_slice("=", 1)
	var id: String = _a.get("id", "ht")
	var fps := float(_a.get("fps", "60"))
	var dt := 1.0 / fps
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(_a.get("q", "1")))
	if _a.get("nuit", "0") == "1":
		save.data["prefs"]["night"] = true
	save.data["prefs"]["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.skip_menu = true
	main.no_save = true
	main.arena_kind = int(_a.get("arene", "0"))
	main.opponents = 3
	main.player_car = id
	# Rien à dessiner hors des captures (--fixed-fps 60 demandé avec out).
	RenderingServer.render_loop_enabled = false
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	_m = current_scene
	while _m.state != 2:                  # départ donné : la préparation sous l'écran de chargement est finie
		await physics_frame
	for i in 5:
		await physics_frame
	_car = _m.player
	_m.cam.mode = 3
	_car.set_interior_visible(true)
	# Les lots de pièces (CarLot) suivent à l'image d'après : figés avant, ils laissent l'habitacle du modèle dans les captures.
	for i in 2:
		await process_frame
	paused = true
	_ck = _car.cockpit
	for c in root.find_children("*", "CanvasLayer", true, false):
		c.visible = false
	var web := {}
	if _a.has("web"):
		web = JSON.parse_string(FileAccess.get_file_as_string(_a["web"]))["ids"][id]["serie"]
	var truck: bool = _ck.truck
	var only: PackedStringArray = String(_a["scenes"]).split(",") if _a.has("scenes") else PackedStringArray()
	var up := Vector2(9.0, 0.0)
	var fo := Vector2(9.0, 0.0)
	var hold := 0.0
	var free := 0.0
	var jump := 0.0
	var lone := 0
	var da := 0.0
	var dp := 0.0
	var dw := 0.0
	var dm := 0.0
	var wheel := ""
	var twist := 0.0
	var flex := Vector2(180.0, 0.0)
	var vit := 0.0
	var acc := 0.0
	var acl := 0.0
	var palm := 0.0
	var loose := 0
	var trips := 0
	var miss := 0
	for sc: Array in SCEN:
		if not only.is_empty() and not only.has(sc[0]):
			continue
		var n: String = sc[1]
		var cnt := roundi(int(sc[2]) * fps / 60.0)
		var choc := roundi(6.0 * fps / 60.0) if n in ["avant", "lateral"] else -1
		_setup()
		_play("fixe0", 0, roundi(fps), dt)
		var L := []
		if choc >= 0:
			var k := roundi(11.0 * fps / 60.0)
			L = _play(n, 0, k, dt, choc)
			await _shot(n)
			L += _play(n, k, cnt - k, dt)
		elif _a.get("film", "0") == "1" and n not in ["avant", "lateral"] and sc[0] != "repos":
			var pas := int(_a.get("pas", "2"))
			for i in range(0, cnt, pas):
				L += _play(n, i, pas, dt)
				await _shot("%s_%03d" % [n, i / pas])
		else:
			L = _play(n, 0, cnt, dt)
		for i in L.size():
			var tight := false
			for k in 2:
				var h: Dictionary = L[i]["h"][k]
				var u: float = (h["sh"] as Vector3).distance_to(h["el"])
				var f: float = (h["el"] as Vector3).distance_to(h["wr"])
				up = Vector2(minf(up.x, u), maxf(up.y, u))
				fo = Vector2(minf(fo.x, f), maxf(fo.y, f))
				if h["m"] == 0:
					hold = maxf(hold, rad_to_deg(h["a"]))
				else:
					free = maxf(free, rad_to_deg(h["a"]))
				tight = tight or (h["m"] == 0 and h["g"] >= 0.9)
				if i:
					# Main au levier : son poignet, elle n'est plus sur la jante.
					var q := "wr" if h["m"] == 3 or L[i - 1]["h"][k]["m"] == 3 else "gp"
					jump = maxf(jump, (h[q] as Vector3).distance_to(L[i - 1]["h"][k][q]) * 100.0 * fps / 60.0)
			lone += 0 if tight else 1
			for k in 2:
				var h: Dictionary = L[i]["h"][k]
				flex = _wide(flex, 180.0 - rad_to_deg(((h["sh"] as Vector3) - h["el"]).angle_to((h["wr"] as Vector3) - h["el"])))
				twist = maxf(twist, absf(rad_to_deg(h["ta"])))
				if i > 1:
					var p: Vector3 = L[i - 1]["h"][k]["wr"]
					var c := ((h["wr"] as Vector3) - p * 2.0 + (L[i - 2]["h"][k]["wr"] as Vector3)).length() * fps * fps
					vit = maxf(vit, (h["wr"] as Vector3).distance_to(p) * fps)
					if n not in ["avant", "lateral"]:
						acc = maxf(acc, c)
					if n == "vitesses":
						acl = maxf(acl, c)
			var ho: Dictionary = L[i]["h"][L[i]["li"]]
			var pr: Dictionary = L[maxi(i - 1, 0)]
			if ho["gl"] > 0.95:
				palm = maxf(palm, (L[i]["pom"] as Vector3).distance_to(L[i]["pau"]) * 1000.0)
			if (L[i]["gk"] as Vector2).distance_to(pr["gk"]) > 1e-6 and (ho["gl"] < 0.75 or ho["u"] < 0.98):
				loose += 1
			if i and ho["m"] == 3 and pr["h"][L[i]["li"]]["m"] != 3:
				trips += 1
		if n == "vitesses":
			for g: int in [2, 3, -1]:
				if not L.any(func(o: Dictionary) -> bool: return o["gs"] == mini(g, _car.gears.size())):
					miss += 1
			if L[-1]["gs"] != -1:
				miss += 1
		if web.has(n):
			var S: Array = web[n]
			if S.size() != L.size():
				_ko(n + " nombre d'images", [S.size(), L.size()])
			for i in mini(S.size(), L.size()):
				dw = maxf(dw, absf(rad_to_deg(float(S[i]["w"]) - float(L[i]["w"]))))
				for k in 2:
					var p: Dictionary = S[i]["h"][k]
					var h: Dictionary = L[i]["h"][k]
					for q: String in ["sh", "el", "wr", "gp"]:
						var e := (h[q] as Vector3).distance_to(_v3(p[q])) * 1000.0
						if e > 5.0 and dp <= 5.0:
							print("  premier écart : ", n, " image ", i, " main ", k, " ", q, " ", h, " web ", p)
						dp = maxf(dp, e)
					for r in 4:                   # manche : même dose de correctifs
						dm = maxf(dm, absf(float(h["mc"][r]) - float(p["mc"][r])))
					da = maxf(da, rad_to_deg((h["ax"] as Vector3).angle_to(_v3(p["ax"]))))
		if n == "tenu":
			var i0 := -1
			var i1 := -1
			var a := -1
			var b := -1
			var hi := 0.0
			for i in L.size():
				var w: float = L[i]["w"] / _ck.arms.K.lock
				hi = maxf(hi, w)
				if i0 < 0 and L[i]["st"] > 1e-6:
					i0 = i
				if i1 < 0 and w > 1e-6:
					i1 = i
				if a < 0 and L[i]["st"] >= 0.9:
					a = i
				if b < 0 and w >= 0.9:
					b = i
			wheel = " volant : départ +%d image, 90 %% %.0f ms après, dépasse de %.1f %%" % [i1 - i0, (b - a) * 1000.0 / fps, (hi - 1.0) * 100.0]
			if i1 != i0 or (b - a) * 1000.0 / fps > (120.0 if truck else 80.0) or hi > 1.05:
				_ko("volant", wheel)
		if sc[0] == "repos":
			var z := _rim(truck and (_ck.hab.is_empty() or _ck.hab["volant"]["x"]["bras"] == "truck"))      # camion à habitacle modelé et bras de voiture : jante du kit
			for k in 2:
				var h: Dictionary = L[-1]["h"][k]
				var lo: float = (z[k] as Dictionary).values().min()
				var far: float = (z[k] as Dictionary).values().max()
				if h["m"] == 0 and h["g"] >= 0.9 and (lo < -3.0 or far > 2.0):
					_ko("%s jante main %d" % [n, k], z[k])
			await _shot(n)
	print("MAINS %s q%s %s fps bras %.1f-%.1f avant-bras %.1f-%.1f mm, poignet %.1f tenue %.1f reprise, saut %.2f cm, sans main serrée %d%s" % [
		id, _a.get("q", "1"), int(fps), up.x * 1000.0, up.y * 1000.0, fo.x * 1000.0, fo.y * 1000.0, hold, free, jump, lone, wheel])
	print("  geste : torsion %.0f, coude %.0f-%.0f degrés, poignet %.2f m/s %.0f m/s² ; levier : %.0f m/s², paume %.2f mm, bougé seul %d, gestes %d, rapports manqués %d" % [
		twist, flex.x, flex.y, vit, acc, acl, palm, loose, trips, miss])
	if twist > 90.0 or flex.x < 20.0 or flex.y > 155.0:
		_ko("articulations", [twist, flex])
	if vit > 3.4 or acc > 240.0 or acl > 90.0:
		_ko("mouvement", [vit, acc, acl])
	if palm > 2.0 or loose or miss or (trips == 0 and (only.is_empty() or only.has("vitesses"))):
		_ko("levier", [palm, loose, trips, miss])
	if up.y / up.x > 1.01 or fo.y / fo.x > 1.01:
		_ko("longueur", [up, fo])
	if hold > 45.0 or free > 60.0:
		_ko("poignet", [hold, free])
	if jump > 5.0:
		_ko("saut", jump)
	if lone:
		_ko("main serrée", lone)
	if not web.is_empty():
		print("  écart avec le web : %.2f degrés (main), %.2f degrés (volant), %.2f mm, %.3f (dose de la manche)" % [da, dw, dp, dm])
		if da > 2.0 or dw > 2.0 or dp > 5.0 or dm > 0.05:
			_ko("écart web", [da, dw, dp, dm])
	if _a.has("partie"):
		await _match(float(_a["partie"]))
	print("MAINS ", "OK" if _bad == 0 else "ECHEC %d" % _bad)
	paused = false
	unload_current_scene()
	await process_frame
	await process_frame
	quit(0 if _bad == 0 else 1)


## Vraie partie : la voiture roule au clavier, chaque image de la vue intérieure est relevée.
func _match(sec: float) -> void:
	var arms: Node = _ck.arms
	_setup()
	paused = false
	_m.cam.mode = 3
	for i in 30:
		await process_frame
	var t := 0.0
	var last := 0.0
	var k := 0
	var n := 0
	var len_max := 0.0
	var wrist := 0.0
	var reach := 0.0
	var speed := 0.0
	var reach_l := 0.0                       # main au levier (m/s)
	var tors := 0.0
	var lone := 0
	var gap := 0.0
	var vmax := 0.0
	var n0: int = arms._nh
	var old: Array[Vector3] = [arms.hands[0].gp, arms.hands[1].gp]
	var owr: Array[Vector3] = [arms.hands[0].wr, arms.hands[1].wr]
	var om := [0, 0]
	var trips := 0
	while t < sec and _car.alive and _ck.visible:
		var dt := root.get_process_delta_time()
		t += dt
		_press("accelerate", fmod(t, 6.0) < 4.5)
		_press("brake", fmod(t, 6.0) >= 4.5)
		var s := int(t / 0.7) % 4
		_press("steer_left", s == 1)
		_press("steer_right", s == 3)
		_car.hp = maxf(_car.hp, 60.0)
		if t - last > 3.0:
			last = t
			k += 1
			var f := k % 2 == 1
			var tr := _car.global_transform
			var dir := tr.basis.z if f else tr.basis.x
			_car.hurt(tr.origin + dir * 1.2, 12.5 * _car.mass_kg, null, true, 5.0 * _car.mass_kg, -dir)
		await process_frame
		if not _ck.visible:
			break
		n += 1
		vmax = maxf(vmax, absf(_car.speed))
		var tight := false
		for i in 2:
			var h: RefCounted = arms.hands[i]
			len_max = maxf(len_max, maxf(absf(h.sh.distance_to(h.el) - 0.31), absf(h.el.distance_to(h.wr) - 0.28)))
			if h.m == 0:
				wrist = maxf(wrist, rad_to_deg(h.wa))
			else:
				reach = maxf(reach, rad_to_deg(h.wa))
			tight = tight or (h.m == 0 and h.g >= 0.9)
			if dt > 0.004:
				if h.m == 3 or om[i] == 3:
					reach_l = maxf(reach_l, h.wr.distance_to(owr[i]) / dt)
				else:
					speed = maxf(speed, h.gp.distance_to(old[i]) / dt / 60.0 * 100.0)
			tors = maxf(tors, absf(rad_to_deg(h.ta)))
			trips += 1 if h.m == 3 and om[i] != 3 else 0
			old[i] = h.gp
			owr[i] = h.wr
			om[i] = h.m
		lone += 0 if tight else 1
		gap = maxf(gap, absf(arms.th - _car.steer * arms.K.lock))
	for a: String in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	var hits: int = arms._nh - n0
	print("  partie : %d images, %.1f s, %d chocs, %.0f km/h au plus, longueur %.4f m, poignet %.1f tenue %.1f reprise, main %.2f cm par image, sans main serrée %d, écart volant %.2f rad, passages de vitesse %d, torsion %.0f, main du levier %.2f m/s" % [
		n, t, hits, vmax * 3.6, len_max, wrist, reach, speed, lone, gap, trips, tors, reach_l])
	if len_max > 0.003 or wrist > 45.0 or reach > 60.0 or lone or speed > 5.0 or reach_l > 3.6 or tors > 105.0 or hits == 0 or n < 100:
		_ko("partie", [n, hits, len_max, wrist, reach, speed, lone, reach_l, tors])


func _press(a: String, on: bool) -> void:
	if on:
		Input.action_press(a)
	else:
		Input.action_release(a)
