extends SceneTree
## Mains, bras et volant de la vue cockpit, Godot : pendant de mains_web.js (mêmes scénarios, mêmes instants, même pas).
## godot --headless --path . --fixed-fps 60 --script tools/regression/mains.gd -- [id=ht] [q=1] [nuit=1] [arene=0] [fps=60] [web=/fichier.json]
##   [out=/dossier hors dépôt : captures, sans --headless, avec --fixed-fps 60] [scenes=repos,creneau,tenu,avant,lateral] [film=1]
## La voiture est immobile, le braquage suit la loi du jeu (yr x 1,17 par seconde). Mesures : longueur des bras, angle du
## poignet, saut d'une main, main serrée présente, réponse du volant, jeu et pénétration de la main serrée sur la jante.
## partie=20 : en plus, vraie partie de 20 s en vue cockpit (gaz, gauche-droite, chocs réels et forcés) : mêmes critères.
## web : fichier json de mains_web.js (même véhicule, même fps) ; écart de 2 degrés et 5 mm au plus aux mêmes instants.
## Branches, planche, portière et vue dégagée se mesurent sur le web : même maillage, mêmes os. Finit par « MAINS OK ».

const SCEN := [
	["repos", "fixe-1", 90], ["repos", "fixe-0.5", 90], ["repos", "fixe0", 90], ["repos", "fixe0.5", 90], ["repos", "fixe1", 90],
	["creneau", "creneau", 150], ["tenu", "tenu", 210], ["avant", "avant", 75], ["lateral", "lateral", 75],
]

var _bad := 0
var _a := {}
var _car: Node3D
var _ck: Node3D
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
	return 0.0


func _setup() -> void:
	_car.steer = 0.0
	for p: String in ["speed", "_ax_l", "_ay_x", "_vs_p", "_vs_pv", "_vs_r", "_vs_rv", "_vs_y", "_vs_yv", "mud", "slip_r"]:
		_car.set(p, 0.0)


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
		_car._body_vis(dt)
		_ck._process(dt)
		var o := {"w": arms.th, "st": _car.steer, "h": []}
		var ax: Transform3D = _in_ck(arms)
		var at: Vector3 = ax.origin / ax.basis.get_scale().x	# longueurs à l'échelle du kit (habitacle modelé : volant et bras agrandis ensemble)
		for h in arms.hands:
			o["h"].append({"sh": h.sh + at, "el": h.el + at, "wr": h.wr + at, "ax": h.ax,
				"gp": h.gp + at, "a": h.wa, "g": h.g, "m": h.m})
		out.append(o)
	return out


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


func _sd(p: Vector3, R: float, r: float, rz: float) -> float:
	var d := Vector2(p.x, p.y).length() - R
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
	var wheel := ""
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
		elif _a.get("film", "0") == "1" and n in ["creneau", "tenu"]:
			for i in range(0, cnt, 2):
				L += _play(n, i, 2, dt)
				await _shot("%s_%03d" % [n, i / 2])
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
					jump = maxf(jump, (h["gp"] as Vector3).distance_to(L[i - 1]["h"][k]["gp"]) * 100.0 * fps / 60.0)
			lone += 0 if tight else 1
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
			var z := _rim(truck)
			for k in 2:
				var h: Dictionary = L[-1]["h"][k]
				var lo: float = (z[k] as Dictionary).values().min()
				var far: float = (z[k] as Dictionary).values().max()
				if h["m"] == 0 and h["g"] >= 0.9 and (lo < -3.0 or far > 2.0):
					_ko("%s jante main %d" % [n, k], z[k])
			await _shot(n)
	print("MAINS %s q%s %s fps bras %.1f-%.1f avant-bras %.1f-%.1f mm, poignet %.1f tenue %.1f reprise, saut %.2f cm, sans main serrée %d%s" % [
		id, _a.get("q", "1"), int(fps), up.x * 1000.0, up.y * 1000.0, fo.x * 1000.0, fo.y * 1000.0, hold, free, jump, lone, wheel])
	if up.y / up.x > 1.01 or fo.y / fo.x > 1.01:
		_ko("longueur", [up, fo])
	if hold > 45.0 or free > 60.0:
		_ko("poignet", [hold, free])
	if jump > 5.0:
		_ko("saut", jump)
	if lone:
		_ko("main serrée", lone)
	if not web.is_empty():
		print("  écart avec le web : %.2f degrés (main), %.2f degrés (volant), %.2f mm" % [da, dw, dp])
		if da > 2.0 or dw > 2.0 or dp > 5.0:
			_ko("écart web", [da, dw, dp])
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
	var lone := 0
	var gap := 0.0
	var vmax := 0.0
	var n0: int = arms._nh
	var old: Array[Vector3] = [arms.hands[0].gp, arms.hands[1].gp]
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
				speed = maxf(speed, h.gp.distance_to(old[i]) / dt / 60.0 * 100.0)
			old[i] = h.gp
		lone += 0 if tight else 1
		gap = maxf(gap, absf(arms.th - _car.steer * arms.K.lock))
	for a: String in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	var hits: int = arms._nh - n0
	print("  partie : %d images, %.1f s, %d chocs, %.0f km/h au plus, longueur %.4f m, poignet %.1f tenue %.1f reprise, main %.2f cm par image, sans main serrée %d, écart volant %.2f rad" % [
		n, t, hits, vmax * 3.6, len_max, wrist, reach, speed, lone, gap])
	if len_max > 0.003 or wrist > 45.0 or reach > 60.0 or lone or speed > 5.0 or hits == 0 or n < 100:
		_ko("partie", [n, hits, len_max, wrist, reach, speed, lone])


func _press(a: String, on: bool) -> void:
	if on:
		Input.action_press(a)
	else:
		Input.action_release(a)
