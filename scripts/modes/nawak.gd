class_name Nawak
extends Node3D
## Mode Nawak (étape 5), repris de nwStep / nwUse / boom du jeu web :
## des caisses « ? » à ramasser donnent un objet, utilisé avec la touche E :
## lance-flammes, grenade, flaque d'huile, caisse de TNT, turbo, réparation,
## missile et missile téléguidé. L'IA s'en sert aussi (AIDriver).
## Un seul nœud Nawak par match, accessible par Nawak.inst.

signal message(text: String, hot: bool)

const G := 9.81
const NAMES := {"fl": "Lance-flammes", "gr": "Grenade", "pu": "Flaque d'huile", "tnt": "Caisse TNT",
	"tb": "Turbo", "rp": "Réparation", "ms": "Missile", "mt": "Missile téléguidé"}
## Probabilité relative de chaque objet dans une caisse.
const WEIGHTS := [["fl", 2.0], ["gr", 3.0], ["pu", 2.0], ["tnt", 2.0], ["tb", 2.0], ["rp", 1.0], ["ms", 2.0], ["mt", 1.5]]
const BOX_RESPAWN := 6.0

static var inst: Nawak

var arena: Arena
var cars: Array[Car] = []
var shake := 0.0              # secousse demandée à la caméra (lue par main.gd)
var demo := false             # match d'IA des menus : pas de bips

var _boxes: Array[Dictionary] = []
var _box_mm: MultiMeshInstance3D
var _gr: Array[Dictionary] = []
var _tnt: Array[Dictionary] = []
var _pud: Array[Dictionary] = []
var _ms: Array[Dictionary] = []
var _flash: OmniLight3D
var _flash_t := 0.0

static var _mesh := {}


func _init(p_arena: Arena) -> void:
	name = "Nawak"
	arena = p_arena
	inst = self


func _exit_tree() -> void:
	if inst == self:
		inst = null


func _ready() -> void:
	_build_meshes()
	# Caisses bonus : 5 sur un cercle intérieur, 7 sur un cercle extérieur (NWBP du jeu web).
	for ring in [[0.42, 5, 0.3], [0.8, 7, 0.0]]:
		for i in int(ring[1]):
			var a: float = float(ring[2]) + float(i) / float(ring[1]) * TAU
			var dx := cos(a)
			var dz := sin(a)
			var lo := 0.0
			var hi := 150.0
			for k in 18:
				var m := (lo + hi) * 0.5
				if arena.sdf(dx * m, dz * m) < -10.0:
					lo = m
				else:
					hi = m
			var x: float = dx * lo * float(ring[0])
			var z: float = dz * lo * float(ring[0])
			_boxes.append({"p": Vector3(x, arena.height_at(x, z) + 1.1, z), "t": 0.0})
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _mesh["box"]
	mm.instance_count = _boxes.size()
	_box_mm = MultiMeshInstance3D.new()
	_box_mm.multimesh = mm
	_box_mm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_box_mm.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_box_mm)
	_flash = OmniLight3D.new()
	_flash.light_color = Color(1.0, 0.7, 0.35)
	_flash.omni_range = 22.0
	_flash.visible = false
	add_child(_flash)


# ================================================================ maillages

func _build_meshes() -> void:
	if not _mesh.is_empty():
		return
	var bm := BoxMesh.new()
	bm.size = Vector3.ONE * 1.3
	var sm := ShaderMaterial.new()
	sm.shader = preload("res://shaders/nawak_box.gdshader")
	bm.material = sm
	_mesh["box"] = bm
	var k := KitMesh.new()
	k.sphere(Vector3.ZERO, Vector3.ONE * 0.24, Color(0.24, 0.29, 0.13, 0.5), 10, 7)
	_mesh["gr"] = k.commit()
	# Caisse de TNT : bois, bande rouge, cerclage.
	k = KitMesh.new()
	k.box(Vector3.ONE * 1.1, Transform3D(), Color(0.71, 0.4, 0.11, 0.85))
	k.box(Vector3(1.12, 0.38, 1.12), Transform3D(), Color(0.82, 0.11, 0.11, 0.6))
	for y in [-0.42, 0.42]:
		k.box(Vector3(1.13, 0.05, 1.13), Transform3D(Basis(), Vector3(0.0, y, 0.0)), Color(0.35, 0.18, 0.05, 0.85))
	_mesh["tnt"] = k.commit()
	for hm in [false, true]:
		k = KitMesh.new()
		var body := Color(0.87, 0.85, 0.82, 0.35) if hm else Color(0.31, 0.33, 0.19, 0.55)
		var nose := Color(0.75, 0.15, 0.1, 0.4) if hm else Color(0.95, 0.76, 0.1, 0.4)
		k.tube(Vector3(0.0, 0.0, -0.43), Vector3(0.0, 0.0, 0.43), 0.1, body)
		k.cone(Vector3(0.0, 0.0, 0.43), Vector3.BACK, 0.1, 0.0, 0.3, nose, 10)
		k.cone(Vector3(0.0, 0.0, -0.52), Vector3.BACK, 0.075, 0.09, 0.1, Color(0.15, 0.16, 0.17, 0.3), 8)
		for i in 4:
			var b := Basis(Vector3.BACK, i * PI * 0.5 + PI * 0.25)
			k.box(Vector3(0.02, 0.22, 0.2), Transform3D(b, b * Vector3(0.0, 0.13, -0.34)), nose if hm else Color(0.15, 0.16, 0.17, 0.5))
		_mesh["mt" if hm else "ms"] = k.commit()


func _node(mesh: Mesh, pos: Vector3, shadow := true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(mi)
	mi.global_position = pos
	return mi


static func pick() -> String:
	var tot := 0.0
	for w in WEIGHTS:
		tot += float(w[1])
	var t := randf() * tot
	for w in WEIGHTS:
		t -= float(w[1])
		if t <= 0.0:
			return w[0]
	return "gr"


static func _heading(c: Car) -> float:
	var f := c.global_basis.z
	return atan2(f.x, f.z)


static func _top(c: Car) -> float:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	return float(t["ride"]) + float(t["H"]) + float(t["cabH"])


# ================================================================ objets

## Utilise l'objet de la voiture (touche E pour le joueur).
func use_item(c: Car) -> void:
	var k := c.item
	if k == "" or not c.alive:
		return
	c.item = ""
	if not c.remote:
		Net.send_event("use", c.net_idx, k)   # multijoueur : les autres voient l'objet partir
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var L: float = t["L"]
	var h := _heading(c)
	var sh := sin(h)
	var ch := cos(h)
	var p := c.global_position
	var v := c.linear_velocity
	match k:
		"fl":
			c.fl_t = 3.5
			Sound.play_at("flame", p, 1.2 if c.is_player else 0.8, 1.0, c)
		"gr":
			var f := L * 0.5 + 0.6
			var pos := Vector3(p.x + sh * f, p.y + float(t["ride"]) + float(t["H"]) + 0.4, p.z + ch * f)
			_gr.append({"m": _node(_mesh["gr"], pos), "o": c, "t": 0.0, "p": pos, "v": Vector3(v.x + sh * 17.0, 6.5, v.z + ch * 17.0)})
			Sound.play_at("toss", pos, 0.8)
		"pu":
			var b := L * 0.5 + 2.4
			_add_puddle(p.x - sh * b, p.z - ch * b, 2.8)
		"tnt":
			var b := L * 0.5 + 1.3
			var x := p.x - sh * b
			var z := p.z - ch * b
			var y := arena.height_at(x, z)
			var mi := _node(_mesh["tnt"], Vector3(x, y + 0.55, z))
			mi.rotation.y = h
			var lab := Label3D.new()
			lab.text = "3"
			lab.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			lab.no_depth_test = true
			lab.font_size = 96
			lab.outline_size = 18
			lab.pixel_size = 0.008
			lab.modulate = Color(1.0, 0.88, 0.1)
			lab.position = Vector3(0.0, 1.35, 0.0)
			mi.add_child(lab)
			_tnt.append({"m": mi, "lab": lab, "o": c, "p": Vector3(x, y, z), "t": 3.0, "age": 0.0})
		"ms", "mt":
			var hm := k == "mt"
			var f := L * 0.5 - 0.3
			var pos := Vector3(p.x + sh * f, p.y + _top(c) + 0.25, p.z + ch * f)
			var q := {"m": _node(_mesh[k], pos), "o": c, "hm": hm, "p": pos, "a": h,
				"sp": maxf(8.0, c.speed + 6.0), "vm": 32.0 if hm else 46.0, "vy": 0.0, "t": 0.0, "tg": null, "n": 0, "bp": 0.0}
			if hm:
				q["tg"] = _target(pos, h, c)
				var tg: Car = q["tg"]
				if tg and tg.is_player and not c.is_player:
					message.emit("Missile téléguidé sur toi !", true)
			_ms.append(q)
			Sound.play_at("launch", pos, 1.3 if c.is_player else 0.9)
			var fx := Fx.inst
			for i in 14:
				fx.smoke.emit(pos - Vector3(sh, 0.0, ch) * 0.6, Vector3(-sh * randf_range(1.0, 4.0) + randf_range(-1.0, 1.0), randf_range(0.2, 1.2), -ch * randf_range(1.0, 4.0) + randf_range(-1.0, 1.0)),
					randf_range(0.8, 1.5), randf_range(0.5, 0.9), 2.0, Color(0.8, 0.78, 0.75, 0.5), -0.2)
			if c.is_player:
				shake = maxf(shake, 0.12)
		"tb":
			c.turbo = 2.6
			if c.is_player:
				shake = maxf(shake, 0.15)
		"rp":
			c.hp = minf(100.0, c.hp + 35.0)
			for i in 4:
				c.zd[i] = maxf(0.0, float(c.zd[i]) - 20.0)
			if c.is_player:
				message.emit("Réparé !", true)


## Cible du missile téléguidé : la plus proche, de préférence devant.
func _target(p: Vector3, a: float, o: Car) -> Car:
	var best: Car = null
	var bs := 1e9
	for c in cars:
		if c == o or not c.alive:
			continue
		var dx := c.global_position.x - p.x
		var dz := c.global_position.z - p.z
		var d := Vector2(dx, dz).length()
		var off := absf(wrapf(atan2(dx, dz) - a, -PI, PI))
		var sc := d * (1.0 + off * 1.6) + (60.0 if off > 1.6 else 0.0)
		if sc < bs:
			bs = sc
			best = c
	return best


func _add_puddle(x: float, z: float, r: float) -> void:
	# Disque qui épouse le sol (bosses, ornières).
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var h0 := arena.height_at(x, z)
	var seg := 20
	var rings := 3
	var pts: Array[Vector3] = [Vector3(0.0, arena.height_at(x, z) - h0 + 0.05, 0.0)]
	for j in range(1, rings + 1):
		var rr := r * j / rings
		for i in seg:
			var a := TAU * i / seg
			var px := cos(a) * rr
			var pz := sin(a) * rr
			pts.append(Vector3(px, arena.height_at(x + px, z + pz) - h0 + 0.05, pz))
	for p in pts:
		st.set_uv(Vector2(p.x, p.z) / r)
		st.set_normal(Vector3.UP)
		st.add_vertex(p)
	for i in seg:
		var i1 := (i + 1) % seg
		st.add_index(0)
		st.add_index(1 + i1)
		st.add_index(1 + i)
		for j in range(1, rings):
			var a0 := 1 + (j - 1) * seg
			var a1 := 1 + j * seg
			st.add_index(a0 + i)
			st.add_index(a0 + i1)
			st.add_index(a1 + i)
			st.add_index(a0 + i1)
			st.add_index(a1 + i1)
			st.add_index(a1 + i)
	var mesh := st.commit()
	if not _mesh.has("pud_mat"):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/oil.gdshader")
		_mesh["pud_mat"] = m
	mesh.surface_set_material(0, _mesh["pud_mat"])
	var mi := _node(mesh, Vector3(x, h0, z), false)
	mi.set_instance_shader_parameter("seed", randf() * 50.0)
	_pud.append({"m": mi, "x": x, "z": z, "r": r, "t": 18.0})


## Huile sous la voiture : 0 (sec) à 1 (en plein dedans).
func wet_at(x: float, z: float) -> float:
	var w := 0.0
	for p in _pud:
		var d := Vector2(x - float(p["x"]), z - float(p["z"])).length()
		if d < float(p["r"]):
			w = maxf(w, clampf((float(p["r"]) - d) / 0.7, 0.0, 1.0))
	return w


# ================================================================ boucle

func _physics_process(dt: float) -> void:
	_step_boxes(dt)
	for c in cars:
		if c.fl_t > 0.0:
			c.fl_t -= dt
			_flame_hit(c, dt)
		if c.burn_t > 0.0:
			c.burn_t -= dt
		if c.turbo > 0.0:
			c.turbo -= dt
	_step_grenades(dt)
	_step_tnt(dt)
	_step_missiles(dt)
	for i in range(_pud.size() - 1, -1, -1):
		var p: Dictionary = _pud[i]
		p["t"] = float(p["t"]) - dt
		var mi: MeshInstance3D = p["m"]
		if float(p["t"]) <= 0.0:
			mi.queue_free()
			_pud.remove_at(i)
		elif float(p["t"]) < 1.5:
			mi.scale = Vector3.ONE * (float(p["t"]) / 1.5)
			p["r"] = 2.8 * float(p["t"]) / 1.5


func _process(dt: float) -> void:
	# Caisses qui flottent et tournent.
	var t := Car.sim_t
	var mm := _box_mm.multimesh
	for i in _boxes.size():
		var b: Dictionary = _boxes[i]
		var bs := Basis.from_euler(Vector3(0.3, t * 1.6 + i, 0.2)).scaled(Vector3.ONE * (0.0 if float(b["t"]) > 0.0 else 1.0))
		mm.set_instance_transform(i, Transform3D(bs, (b["p"] as Vector3) + Vector3(0.0, sin(t * 2.0 + i) * 0.15, 0.0)))
	for g in _gr:
		var mi: MeshInstance3D = g["m"]
		mi.global_position = g["p"]
		mi.rotation.x += 12.0 * dt
	if _flash_t > 0.0:
		_flash_t -= dt
		_flash.light_energy = maxf(0.0, _flash_t / 0.45) * 9.0
		_flash.visible = _flash_t > 0.0


## Multijoueur : une caisse a été ramassée sur un autre ordinateur.
func box_taken(i: int) -> void:
	if i >= 0 and i < _boxes.size():
		_boxes[i]["t"] = BOX_RESPAWN


func _step_boxes(dt: float) -> void:
	for bi in _boxes.size():
		var b: Dictionary = _boxes[bi]
		if float(b["t"]) > 0.0:
			b["t"] = float(b["t"]) - dt
			continue
		var bp: Vector3 = b["p"]
		for c in cars:
			if not c.alive or c.item != "" or c.remote:
				continue
			var cp := c.global_position
			var W: float = VehicleTypes.TYPES[c.type_id]["W"]
			if Vector2(cp.x - bp.x, cp.z - bp.z).length() < 1.2 + W * 0.5 and absf(cp.y - bp.y) < 3.0:
				c.item = pick()
				b["t"] = BOX_RESPAWN
				Net.send_event("bx", bi)
				if c.is_player:
					message.emit("Bonus : " + NAMES[c.item], true)
					Sound.beep(880)
					get_tree().create_timer(0.09, false).timeout.connect(Sound.beep.bind(1320))
				break


## Lance-flammes : brûle les voitures dans un cône de 9 m devant.
func _flame_hit(c: Car, dt: float) -> void:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var h := _heading(c)
	var sh := sin(h)
	var ch := cos(h)
	var fp := c.global_position + Vector3(sh, 0.0, ch) * float(t["L"]) * 0.5
	for o in cars:
		if o == c or not o.alive or o.remote:
			continue
		var dx := o.global_position.x - fp.x
		var dz := o.global_position.z - fp.z
		var d := Vector2(dx, dz).length()
		var ow: float = VehicleTypes.TYPES[o.type_id]["W"]
		if d > 9.0 + ow * 0.5:
			continue
		if (dx * sh + dz * ch) / maxf(d, 0.01) < 0.88:
			continue
		var df: Dictionary = VehicleTypes.DIFFS[o.difficulty]
		var k := maxf(0.0, 1.0 - d / 10.0) * dt / o.res * (float(df["take"]) if o.is_player else (float(df["deal"]) if c.is_player else 1.0))
		var zn := o.zone_at(fp)
		o.hp -= 22.0 * k
		o.dmg_tot += 22.0 * k
		o.zd[zn] = minf(100.0, float(o.zd[zn]) + 30.0 * k)
		o.burn_t = 1.2
		o.last_by = c
		o.last_by_t = Car.sim_t
		o.last_hit_t = Car.sim_t
		c.last_hit_t = Car.sim_t
		c.dealt += 22.0 * k
		o.linear_velocity += Vector3(sh, 0.0, ch) * 6.0 * dt
		if o.hp <= 0.0:
			o.die()


func _step_grenades(dt: float) -> void:
	for i in range(_gr.size() - 1, -1, -1):
		var g: Dictionary = _gr[i]
		g["t"] = float(g["t"]) + dt
		var v: Vector3 = g["v"]
		v.y -= G * dt
		var p: Vector3 = (g["p"] as Vector3) + v * dt
		var gh := arena.height_at(p.x, p.z)
		if p.y < gh + 0.24:
			p.y = gh + 0.24
			v.y = absf(v.y) * 0.35
			v.x *= 0.6
			v.z *= 0.6
		g["p"] = p
		g["v"] = v
		var hit := float(g["t"]) > 1.9 or arena.sdf(p.x, p.z) > 0.0
		if not hit:
			for c in cars:
				if c == g["o"] and float(g["t"]) < 0.4:
					continue
				var W: float = VehicleTypes.TYPES[c.type_id]["W"]
				var cp := c.global_position
				if Vector2(cp.x - p.x, cp.z - p.z).length() < W * 0.6 and p.y < cp.y + 2.4:
					hit = true
					break
		if hit:
			boom(p, 6.5, 1.0, g["o"])
			(g["m"] as Node).queue_free()
			_gr.remove_at(i)


func _step_tnt(dt: float) -> void:
	for i in range(_tnt.size() - 1, -1, -1):
		var tn: Dictionary = _tnt[i]
		var prev: float = tn["t"]
		tn["t"] = prev - dt
		tn["age"] = float(tn["age"]) + dt
		var t: float = tn["t"]
		if ceili(t) != ceili(prev) and t > 0.0:
			(tn["lab"] as Label3D).text = str(maxi(1, ceili(t)))
			Sound.beep(660)
		# Clignote, de plus en plus vite.
		var mi: MeshInstance3D = tn["m"]
		mi.visible = sin(t * (34.0 if t < 1.0 else 12.0)) > -0.6
		var p: Vector3 = tn["p"]
		var touch := false
		if float(tn["age"]) > 0.6:
			for c in cars:
				var W: float = VehicleTypes.TYPES[c.type_id]["W"]
				var cp := c.global_position
				if Vector2(cp.x - p.x, cp.z - p.z).length() < W * 0.55 + 0.55 and absf(cp.y - p.y) < 2.0:
					touch = true
					break
		if t <= 0.0 or touch:
			boom(p + Vector3.UP * 0.5, 8.5, 1.3, tn["o"])
			mi.queue_free()
			_tnt.remove_at(i)


func _step_missiles(dt: float) -> void:
	var fx := Fx.inst
	for i in range(_ms.size() - 1, -1, -1):
		var q: Dictionary = _ms[i]
		var hm: bool = q["hm"]
		q["t"] = float(q["t"]) + dt
		var t: float = q["t"]
		q["sp"] = minf(float(q["vm"]), float(q["sp"]) + dt * (40.0 if hm else 90.0))
		var p: Vector3 = q["p"]
		var tg: Car = q["tg"]
		if hm and t > 0.2:
			if tg == null or not tg.alive:
				tg = _target(p, q["a"], q["o"])
				q["tg"] = tg
			if tg:
				var want := atan2(tg.global_position.x - p.x, tg.global_position.z - p.z)
				var da := wrapf(want - float(q["a"]), -PI, PI)
				q["a"] = float(q["a"]) + clampf(da, -2.3 * dt, 2.3 * dt)
		var a: float = q["a"]
		var sa := sin(a)
		var ca := cos(a)
		var sp: float = q["sp"]
		var gh := arena.height_at(p.x, p.z)
		var ty := gh + (p.y - gh if t < 0.25 else 1.0)
		if hm and tg:
			ty = maxf(gh + 0.55, tg.global_position.y + _top(tg) * 0.5)
		var vy := clampf((ty - p.y) * 5.0, -7.0, 9.0)
		p += Vector3(sa * sp, vy, ca * sp) * dt
		q["p"] = p
		var mi: MeshInstance3D = q["m"]
		mi.global_transform = Transform3D(Basis.looking_at(Vector3(sa * sp, vy, ca * sp), Vector3.UP, true) * Basis(Vector3.BACK, t * 9.0), p)
		# Traînée de feu et de fumée.
		var tail := p - Vector3(sa, 0.0, ca) * 0.6
		fx.fire.emit(tail, Vector3(-sa * 6.0 + randf_range(-0.6, 0.6), randf_range(-0.4, 0.4), -ca * 6.0 + randf_range(-0.6, 0.6)),
			randf_range(0.08, 0.16), randf_range(0.35, 0.55), 1.5, Color(1.0, randf_range(0.55, 0.8), 0.2, 1.0), 0.0)
		q["n"] = int(q["n"]) + 1
		if int(q["n"]) % 4 == 0:
			fx.smoke.emit(tail, Vector3(-sa * 1.2 + randf_range(-0.3, 0.3), randf_range(0.1, 0.5), -ca * 1.2 + randf_range(-0.3, 0.3)),
				randf_range(1.1, 1.8), randf_range(0.35, 0.55), 2.4, Color(0.82, 0.8, 0.78, 0.42), -0.1)
		var o: Car = q["o"]
		if hm and tg and tg.is_player and Car.sim_t - float(q["bp"]) > 0.32 and Vector2(tg.global_position.x - p.x, tg.global_position.z - p.z).length() < 45.0:
			q["bp"] = Car.sim_t
			Sound.beep(1500)
		var hit := t > (5.5 if hm else 2.4) or arena.sdf(p.x, p.z) > -0.2 or p.y < arena.height_at(p.x, p.z) + 0.05
		if not hit:
			for c in cars:
				if c == o and t < 0.35:
					continue
				var cp := c.global_position
				var dx := p.x - cp.x
				var dz := p.z - cp.z
				if dx * dx + dz * dz > (c.rad + 0.4) * (c.rad + 0.4):
					continue
				var ct: Dictionary = VehicleTypes.TYPES[c.type_id]
				var lp := c.global_transform.affine_inverse() * p
				if absf(lp.x) < float(ct["W"]) * 0.5 + 0.25 and absf(lp.z) < float(ct["L"]) * 0.5 + 0.25 and p.y > cp.y - 0.2 and p.y < cp.y + _top(c) + 0.4:
					hit = true
					var dir := Vector3(sa, 0.0, ca)
					c.hurt(p, 230000.0 if hm else 310000.0, o if o != c else null, false, c.mass_kg * 4.0, dir)
					c.linear_velocity += dir * 4.0
					if o and o.is_player and o != c:
						message.emit("Missile au but !" if hm else "Tir direct !", true)
					break
		if hit:
			boom(p, 6.5 if hm else 7.5, 1.05 if hm else 1.25, o)
			mi.queue_free()
			_ms.remove_at(i)


## Explosion : souffle les voitures et les accessoires, abîme, feu, fumée, éclair.
func boom(pos: Vector3, R: float, pw: float, o: Car) -> void:
	Sound.boom(pos)
	for c in cars:
		var cp := c.global_position
		var dx := cp.x - pos.x
		var dz := cp.z - pos.z
		var d := Vector2(dx, dz).length()
		if d > R or absf(cp.y - pos.y) > R * 0.6:
			continue
		var f := 1.0 - d / R
		var n := Vector3(dx / d, 0.0, dz / d) if d > 0.01 else Vector3.RIGHT
		var lv := c.linear_velocity
		lv += n * 14.0 * f * pw
		lv.y = maxf(lv.y, (3.0 + 6.0 * f) * pw)
		c.linear_velocity = lv
		var lat := n.dot(c.global_basis.x)
		c.angular_velocity += c.global_basis.z * (-lat * f * 4.5 * pw) + Vector3.UP * randf_range(-2.0, 2.0) * f
		var W: float = VehicleTypes.TYPES[c.type_id]["W"]
		c.hurt(cp - n * W * 0.5 + Vector3.UP * 0.6, 110000.0 * f * pw, o if o != c else null, false, c.mass_kg * 12.0 * f, n)
		if o and o != c:
			c.last_hit_t = Car.sim_t
			o.last_hit_t = Car.sim_t
	# Bottes de paille et plots.
	if arena.props:
		for b in arena.props.get_children():
			if b is RigidBody3D:
				var rb := b as RigidBody3D
				var dd := rb.global_position - pos
				var d2 := Vector2(dd.x, dd.z).length()
				if d2 < R:
					var f2 := 1.0 - d2 / R
					rb.apply_central_impulse((Vector3(dd.x, 0.0, dd.z).normalized() * 12.0 + Vector3.UP * 8.0) * f2 * rb.mass)
	var fx := Fx.inst
	for i in 40:
		var a := randf() * TAU
		var u := randf()
		var s := randf_range(3.0, 11.0) * pw
		fx.fire.emit(pos + Vector3.UP * 0.3, Vector3(cos(a) * s * (1.0 - u * 0.5), randf_range(2.0, 9.0), sin(a) * s * (1.0 - u * 0.5)),
			randf_range(0.35, 0.8), randf_range(0.6, 1.3), 1.2, Color(1.0, randf_range(0.45, 0.75), 0.12, 1.0), -1.0)
	for i in 18:
		var a := randf() * TAU
		var s := randf_range(1.0, 4.0)
		fx.smoke.emit(pos + Vector3.UP * 0.6, Vector3(cos(a) * s, randf_range(1.5, 4.0), sin(a) * s),
			randf_range(1.6, 2.8), randf_range(1.2, 2.0), 3.0, Color(0.2, 0.19, 0.18, 0.55), -0.3)
	for i in 20:
		var a := randf() * TAU
		var s := randf_range(4.0, 10.0)
		fx.spark.emit(pos + Vector3.UP * 0.5, Vector3(cos(a) * s, randf_range(2.0, 7.0), sin(a) * s),
			randf_range(0.4, 0.9), randf_range(0.05, 0.1), 0.0, Color(1.0, 0.75, 0.3, 1.0), 9.8)
	_flash.global_position = pos + Vector3.UP * 2.0
	_flash_t = 0.45
	_flash.visible = true
	arena.cheer(0.8)
	var cam := get_viewport().get_camera_3d()
	if cam:
		var dc := Vector2(cam.global_position.x - pos.x, cam.global_position.z - pos.z).length()
		if dc < R * 3.0:
			shake = maxf(shake, 0.7 * (1.0 - dc / (R * 3.0)))
