class_name Nawak
extends Node3D
## Mode Nawak (étape 5), repris de nwStep / nwUse / boom du jeu web :
## des caisses « ? » à ramasser donnent un objet, utilisé avec la touche E :
## lance-flammes, grenade, flaque d'huile, caisse de TNT, turbo, réparation,
## missile, missile téléguidé, bouclier, onde de choc, foudre, super saut et
## mitrailleuse. L'IA s'en sert aussi (AIDriver).
## Un seul nœud Nawak par match, accessible par Nawak.inst.

signal message(text: String, hot: bool)

const G := 9.81
const NAMES := {"fl": "Lance-flammes", "gr": "Grenade", "pu": "Flaque d'huile", "tnt": "Caisse TNT",
	"tb": "Turbo", "rp": "Réparation", "ms": "Missile", "mt": "Missile téléguidé",
	"sh": "Bouclier", "sw": "Onde de choc", "zp": "Foudre", "jm": "Super saut", "mg": "Mitrailleuse"}
## Probabilité relative de chaque objet dans une caisse.
const WEIGHTS := [["fl", 2.0], ["gr", 3.0], ["pu", 2.0], ["tnt", 2.0], ["tb", 2.0], ["rp", 1.0], ["ms", 2.0], ["mt", 1.5],
	["sh", 1.5], ["sw", 1.5], ["zp", 1.0], ["jm", 1.5], ["mg", 1.8]]
const BOX_RESPAWN := 6.0
const SHIELD_T := 5.0         # bouclier : durée (s)
const SW_R := 15.0            # onde de choc : rayon (m)
const ZAP_WARN := 0.6         # foudre : délai entre le cercle d'alerte et l'éclair (s)
const ZAP_RANGE := 140.0      # foudre : portée (m)
const GUN_T := 2.5            # mitrailleuse : durée du tir (s)
const GUN_DT := 0.07          # mitrailleuse : délai entre deux tirs (s)
const GUN_RANGE := 60.0       # mitrailleuse : portée (m)
## Bulle (bouclier, onde de choc) : liseré brillant sur les bords. Éclair, anneau, traceurs : aplat additif.
const SHIELD_SHADER := preload("res://shaders/nawak_shield.gdshader")
const GLOW_SHADER := preload("res://shaders/nawak_glow.gdshader")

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
var _dead_at := {}            # voiture -> instant de sa mort (les missiles ignorent les vieilles épaves)
var _pud_in := {}             # voiture -> déjà dans une flaque (éclaboussure à l'entrée)
var _shields := {}            # voiture -> bulle de son bouclier (enfant de la voiture)
var _fx: Array[Dictionary] = []   # effets courts : dôme de l'onde de choc, éclair, traceurs
var _zp: Array[Dictionary] = []   # éclairs annoncés (cercle d'alerte sur la cible)
var _wx: Weather              # météo, pour le flash du ciel quand la foudre tombe

static var _mesh := {}


func _init(p_arena: Arena) -> void:
	name = "Nawak"
	arena = p_arena
	inst = self


func _exit_tree() -> void:
	if inst == self:
		inst = null


## Caisses bonus : 5 sur un cercle intérieur, 7 sur un cercle extérieur (NWBP du jeu web).
## City : places fixes sur la place et dans les rues (un cercle tomberait dans les îlots).
static func box_places(ar: Arena) -> Array[Vector2]:
	var out: Array[Vector2] = []
	if ar.kind == Arena.CITY:
		out.assign(CityData.ITEMS)
		return out
	for ring in [[0.42, 5, 0.3], [0.8, 7, 0.0]]:
		for i in int(ring[1]):
			var a: float = float(ring[2]) + float(i) / float(ring[1]) * TAU
			var dx := cos(a)
			var dz := sin(a)
			var lo := 0.0
			var hi := 150.0
			for k in 18:
				var m := (lo + hi) * 0.5
				if (ar.sdf(dx * m, dz * m) if ar.kind != Arena.ALASKA and ar.kind != Arena.COTE else ar.asdf(dx * m, dz * m)) < -10.0:      # pas de caisse sur la glace fragile ni en zone militaire
					lo = m
				else:
					hi = m
			out.append(Vector2(dx * lo * float(ring[0]), dz * lo * float(ring[0])))
	return out


func _ready() -> void:
	_build_meshes()
	for q in box_places(arena):
		_boxes.append({"p": Vector3(q.x, arena.height_at(q.x, q.y) + 1.1, q.y), "t": 0.0})
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _mesh["box"]
	mm.instance_count = _boxes.size()
	_box_mm = MultiMeshInstance3D.new()
	_box_mm.multimesh = mm
	_box_mm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_box_mm.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_box_mm)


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
	# Caisse de TNT : cube de 1,1 m, la texture « TNT » du jeu web sur chaque face (shader).
	var tm := ShaderMaterial.new()
	tm.shader = preload("res://shaders/nawak_tnt.gdshader")
	_mesh["tnt"] = _cube(1.1, tm)
	# Lueur à la tuyère des missiles (sprite additif NFX.glow du jeu web, 1,1 m).
	var gq := QuadMesh.new()
	gq.size = Vector2(1.1, 1.1)
	var gm := StandardMaterial3D.new()
	gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	gm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	gm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	gm.disable_fog = true
	var gt := GradientTexture2D.new()
	var gg := Gradient.new()
	gg.offsets = PackedFloat32Array([0.0, 0.25, 1.0])
	gg.colors = PackedColorArray([Color8(255, 240, 200, 255), Color8(255, 210, 140, 153), Color8(255, 200, 120, 0)])
	gt.gradient = gg
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	gt.width = 64
	gt.height = 64
	gm.albedo_texture = gt
	gq.material = gm
	_mesh["glow"] = gq
	for hm in [false, true]:
		_mesh["mt" if hm else "ms"] = missile_mesh(hm)
	# Bouclier, onde de choc, foudre, mitrailleuse : bulle, demi-bulle, tube (éclair et traceurs), anneau plat.
	var spm := SphereMesh.new()
	spm.radius = 1.0
	spm.height = 2.0
	spm.radial_segments = 28
	spm.rings = 14
	_mesh["shield"] = spm
	var dmm := SphereMesh.new()
	dmm.radius = 1.0
	dmm.height = 1.0
	dmm.is_hemisphere = true
	dmm.radial_segments = 40
	dmm.rings = 8
	_mesh["dome"] = dmm
	var cym := CylinderMesh.new()
	cym.top_radius = 1.0
	cym.bottom_radius = 1.0
	cym.height = 1.0
	cym.radial_segments = 5
	cym.rings = 1
	cym.cap_top = false
	cym.cap_bottom = false
	_mesh["bolt"] = cym
	_mesh["ring"] = _ring_mesh(0.84, 1.0, 56)
	_mesh["tr_core"] = _glow_mat(Color(1.0, 0.88, 0.48, 0.95))
	_mesh["tr_glow"] = _glow_mat(Color(1.0, 0.32, 0.03, 0.4))
	# Compilés pendant l'écran de chargement (préchauffage), pas au premier tir.
	var wm := ShaderMaterial.new()
	wm.shader = SHIELD_SHADER
	Warmup.extra.append(wm)
	Warmup.extra.append(_mesh["tr_core"])


## Missile (corps, ogive, tuyère, quatre ailettes), nez vers +Z ; hm : le téléguidé, blanc à ogive rouge.
static func missile_mesh(hm: bool) -> ArrayMesh:
	var k := KitMesh.new()
	var body := Color(0.87, 0.85, 0.82, 0.35) if hm else Color(0.31, 0.33, 0.19, 0.55)
	var nose := Color(0.75, 0.15, 0.1, 0.4) if hm else Color(0.95, 0.76, 0.1, 0.4)
	k.tube(Vector3(0.0, 0.0, -0.43), Vector3(0.0, 0.0, 0.43), 0.1, body)
	k.cone(Vector3(0.0, 0.0, 0.43), Vector3.BACK, 0.1, 0.0, 0.3, nose, 10)
	k.cone(Vector3(0.0, 0.0, -0.52), Vector3.BACK, 0.075, 0.09, 0.1, Color(0.15, 0.16, 0.17, 0.3), 8)
	for i in 4:
		var b := Basis(Vector3.BACK, i * PI * 0.5 + PI * 0.25)
		k.box(Vector3(0.02, 0.22, 0.2), Transform3D(b, b * Vector3(0.0, 0.13, -0.34)), nose if hm else Color(0.15, 0.16, 0.17, 0.5))
	return k.commit()


static func _glow_mat(c: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = GLOW_SHADER
	m.set_shader_parameter("col", c)
	return m


## Anneau plat (couronne de r0 à r1), dessiné des deux côtés.
static func _ring_mesh(r0: float, r1: float, seg: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in seg:
		var a0 := TAU * i / seg
		var a1 := TAU * (i + 1) / seg
		var p00 := Vector3(cos(a0) * r0, 0.0, sin(a0) * r0)
		var p01 := Vector3(cos(a0) * r1, 0.0, sin(a0) * r1)
		var p10 := Vector3(cos(a1) * r0, 0.0, sin(a1) * r0)
		var p11 := Vector3(cos(a1) * r1, 0.0, sin(a1) * r1)
		for p: Vector3 in [p00, p01, p11, p00, p11, p10]:
			st.set_normal(Vector3.UP)
			st.add_vertex(p)
	return st.commit()


## Cube dont chaque face reçoit toute la texture (UV de 0 à 1, haut de la face en haut).
static func _cube(sz: float, mat: Material) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for n: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		var u: Vector3
		var v: Vector3
		if absf(n.y) > 0.5:
			u = Vector3.RIGHT
			v = Vector3.BACK if n.y > 0.0 else Vector3.FORWARD
		else:
			u = (-n).cross(Vector3.UP)
			v = Vector3.DOWN
		var c: Vector3 = n * sz * 0.5
		var q := [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]]
		for k in [0, 1, 2, 0, 2, 3]:
			var a: float = q[k][0]
			var b: float = q[k][1]
			st.set_normal(n)
			st.set_uv(Vector2(a + 0.5, b + 0.5))
			st.add_vertex(c + (u * a + v * b) * sz)
	st.generate_tangents()
	var m := st.commit()
	m.surface_set_material(0, mat)
	return m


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
	var W: float = t["W"]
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
			var px := p.x - sh * b
			var pz := p.z - ch * b
			_add_puddle(px, pz, 2.8)
			_scorch(Vector3(px, 0.0, pz), 1.7)
			splash(Vector3(px, arena.height_at(px, pz), pz), Vector3.ZERO)
		"tnt":
			var b := L * 0.5 + 1.3
			var x := p.x - sh * b
			var z := p.z - ch * b
			var y := arena.height_at(x, z)
			var mi := _node(_mesh["tnt"], Vector3(x, y + 0.55, z))
			mi.rotation.y = h
			# Chiffre du compte à rebours : à part (il ne clignote pas avec la caisse), toujours visible.
			var lab := Label3D.new()
			lab.text = "3"
			lab.font = UiTheme.anton()
			lab.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			lab.no_depth_test = true
			lab.render_priority = 5
			lab.outline_render_priority = 4
			lab.font_size = 54
			lab.outline_size = 8
			lab.pixel_size = 1.1 / 64.0
			lab.modulate = Color("ffe11a")
			lab.outline_modulate = Color.BLACK
			lab.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			add_child(lab)
			lab.global_position = Vector3(x, y + 1.9, z)
			_tnt.append({"m": mi, "lab": lab, "o": c, "p": Vector3(x, y, z), "t": 3.0, "age": 0.0})
		"ms", "mt":
			var hm := k == "mt"
			var f := L * 0.5 - 0.3
			var pos := Vector3(p.x + sh * f, p.y + _top(c) + 0.25, p.z + ch * f)
			var mnode := _node(_mesh[k], pos)
			var glow := MeshInstance3D.new()
			glow.mesh = _mesh["glow"]
			glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			glow.position = Vector3(0.0, 0.0, -0.62)
			mnode.add_child(glow)
			var q := {"m": mnode, "o": c, "hm": hm, "p": pos, "a": h,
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
		"sh":
			_shield_on(c)
		"sw":
			_shockwave(c)
		"zp":
			_zap(c)
		"jm":
			# Saut de 5 m : la sangle de suspension est lâchée pendant 1,4 s (jump_t), sinon elle rattrape la voiture.
			c.jump_t = 1.4
			v.y = maxf(v.y, 10.0)
			v.x += sh * 3.0
			v.z += ch * 3.0
			c.linear_velocity = v
			for i in 22:
				var a := randf() * TAU
				var s2 := randf_range(1.5, 4.5)
				Fx.inst.smoke.emit(p + Vector3(cos(a) * W * 0.6, 0.25, sin(a) * L * 0.35), Vector3(cos(a) * s2, randf_range(0.4, 1.6), sin(a) * s2),
					randf_range(0.7, 1.2), randf_range(0.5, 0.9), 2.2, Color(0.72, 0.68, 0.6, 0.5), -0.1)
			Sound.play_at("toss", p, 1.0 if c.is_player else 0.8, 0.7, c)
			if c.is_player:
				shake = maxf(shake, 0.2)
		"mg":
			c.gun_t = GUN_T
			c.gun_c = 0.0
			Sound.play_at("beep_880", p, 0.7, 1.0, c)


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


# ================================================================ bouclier, onde de choc, foudre, mitrailleuse

## Bouclier : 5 s sans aucun dégât (les poussées passent quand même). La bulle suit la voiture.
func _shield_on(c: Car) -> void:
	c.shield_t = SHIELD_T
	c.shield_f = 0.0
	var top := _top(c)
	var m: MeshInstance3D = _shields.get(c)
	if m == null or not is_instance_valid(m):
		var t: Dictionary = VehicleTypes.TYPES[c.type_id]
		m = MeshInstance3D.new()
		m.mesh = _mesh["shield"]
		var mat := ShaderMaterial.new()
		mat.shader = SHIELD_SHADER
		m.material_override = mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.scale = Vector3(float(t["W"]) * 0.82, top * 0.7 + 0.45, float(t["L"]) * 0.74)
		m.position = Vector3(0.0, top * 0.5, 0.0)
		c.add_child(m)
		_shields[c] = m
	m.visible = true
	var p := c.global_position
	Fx.inst.fw.emit(p + Vector3.UP * top * 0.5, Vector3.ZERO, 0.22, float(VehicleTypes.TYPES[c.type_id]["L"]) * 1.1, 2.0, Color(0.4, 0.75, 1.0, 0.7), 0.0)
	if c.is_player and not demo:
		Sound.beep(660)
		get_tree().create_timer(0.09, false).timeout.connect(Sound.beep.bind(1320))
		shake = maxf(shake, 0.1)
	else:
		Sound.play_at("beep_1320", p, 0.6, 1.0, c)


## Onde de choc : repousse, soulève et secoue tout ce qui est à moins de 15 m.
func _shockwave(c: Car) -> void:
	var R := SW_R
	var pw := 1.1
	var p := c.global_position
	for o in cars:
		if o == c or not o.alive or o.remote:
			continue
		var op := o.global_position
		var dx := op.x - p.x
		var dz := op.z - p.z
		var d := Vector2(dx, dz).length()
		if d > R or absf(op.y - p.y) > R * 0.6:
			continue
		var f := 1.0 - d / R
		var n := Vector3(dx / d, 0.0, dz / d) if d > 0.01 else Vector3.RIGHT
		var lv := o.linear_velocity
		lv += n * 17.0 * f * pw
		lv.y = maxf(lv.y, (4.0 + 5.0 * f) * pw)
		o.linear_velocity = lv
		var lat := n.dot(o.global_basis.x)
		o.angular_velocity += o.global_basis.z * (-lat * f * 4.5 * pw) + Vector3.UP * randf_range(-2.0, 2.0) * f
		var ow: float = VehicleTypes.TYPES[o.type_id]["W"]
		o.hurt(op - n * ow * 0.5 + Vector3.UP * 0.6, 45000.0 * f * pw, c, false, o.mass_kg * 8.0 * f, n)
		o.last_hit_t = Car.sim_t
		c.last_hit_t = Car.sim_t
	# Bottes de paille et plots.
	if arena.props:
		for b in arena.props.get_children():
			if b is RigidBody3D:
				var rb := b as RigidBody3D
				var dd := rb.global_position - p
				var d2 := Vector2(dd.x, dd.z).length()
				if d2 < R:
					var f2 := 1.0 - d2 / R
					rb.apply_central_impulse((Vector3(dd.x, 0.0, dd.z).normalized() * 14.0 + Vector3.UP * 6.0) * f2 * rb.mass)
	_dome(p, R, 0.5)
	var fx := Fx.inst
	var cw: float = VehicleTypes.TYPES[c.type_id]["W"]
	fx.fw.emit(p + Vector3.UP * 0.9, Vector3.ZERO, 0.28, R * 0.8, 2.0, Color(0.65, 0.88, 1.0, 0.8), 0.0)
	for i in 44:
		var a := float(i) / 44.0 * TAU + randf_range(-0.08, 0.08)
		var s2 := randf_range(11.0, 17.0)
		fx.smoke.emit(p + Vector3(cos(a) * cw * 0.6, 0.35, sin(a) * cw * 0.6), Vector3(cos(a) * s2, randf_range(0.3, 1.4), sin(a) * s2),
			randf_range(0.7, 1.1), randf_range(0.7, 1.1), 2.6, Color(0.8, 0.78, 0.74, 0.5), -0.2)
	fx.flash_light(p + Vector3.UP * 2.0, 5.0, 0.3)
	Sound.play_at("boom", p, 1.6 if c.is_player else 1.2, 0.55)
	if c.is_player:
		shake = maxf(shake, 0.55)
	else:
		_shake_near(p, R * 2.5, 0.5)


## Dôme (demi-sphère à liseré) et anneau au sol qui s'élargissent pendant dur secondes.
func _dome(p: Vector3, R: float, dur: float) -> void:
	var m1 := ShaderMaterial.new()
	m1.shader = SHIELD_SHADER
	m1.set_shader_parameter("tint", Vector3(0.48, 0.79, 1.0))
	var m2 := _glow_mat(Color(0.62, 0.86, 1.0, 0.95))
	var dm := _fx_node(_mesh["dome"], m1, p)
	var rg := _fx_node(_mesh["ring"], m2, p + Vector3.UP * 0.15)
	dm.scale = Vector3(0.4, 0.3, 0.4)
	rg.scale = Vector3.ONE * 0.5
	_fx.append({"k": "dome", "t": 0.0, "T": dur, "R": R, "nodes": [dm, rg], "mats": [m1, m2]})


## Foudre : cercle d'alerte sur l'ennemi le plus proche (à moins de 140 m), éclair 0,6 s plus tard.
func _zap(c: Car) -> void:
	var tg: Car = null
	var bd := ZAP_RANGE
	var cp := c.global_position
	for o in cars:
		if o == c or not o.alive:
			continue
		var d := Vector2(o.global_position.x - cp.x, o.global_position.z - cp.z).length()
		if d < bd:
			bd = d
			tg = o
	if tg == null:
		if c.is_player and not demo:
			message.emit("Aucune cible !", true)
		return
	_zp.append({"o": c, "tg": tg, "t": 0.0, "x": tg.global_position.x, "z": tg.global_position.z, "lk": false, "bp": false})
	if tg.is_player and not c.is_player and not demo:
		message.emit("Foudre sur toi !", true)
	Sound.play_at("beep_1320", tg.global_position, 0.6, 1.0, tg)


func _step_zaps(dt: float) -> void:
	var fx := Fx.inst
	for i in range(_zp.size() - 1, -1, -1):
		var z: Dictionary = _zp[i]
		var tg: Car = z["tg"]
		z["t"] = float(z["t"]) + dt
		var t: float = z["t"]
		var x: float = z["x"]
		var zz: float = z["z"]
		if not z["lk"]:
			# Le cercle suit la cible en anticipant sa trajectoire, puis se verrouille 0,2 s avant l'éclair.
			var r := maxf(0.0, ZAP_WARN - t)
			var tv := tg.linear_velocity
			x = tg.global_position.x + tv.x * r
			zz = tg.global_position.z + tv.z * r
			z["x"] = x
			z["z"] = zz
			if t >= ZAP_WARN - 0.2:
				z["lk"] = true
		if z["lk"] and not z["bp"]:
			z["bp"] = true
			if tg.is_player and not demo:
				Sound.beep(1500)
		var gy := arena.height_at(x, zz)
		var rr := 4.6 - 1.3 * t / ZAP_WARN
		for k in (10 if z["lk"] else 6):
			var a := randf() * TAU
			var px := x + cos(a) * rr
			var pz := zz + sin(a) * rr
			fx.spark.emit(Vector3(px, arena.height_at(px, pz) + 0.25, pz), Vector3(0.0, 0.4, 0.0), 0.12, 0.4, 0.0, Color(0.55, 0.85, 1.0, 1.0), 0.0)
		if t >= ZAP_WARN:
			_zp.remove_at(i)
			var g := Vector3(x, gy, zz)
			_bolt(g)
			boom(g + Vector3.UP * 0.3, 6.0, 1.25, z["o"])
			var wx := _weather()
			if wx:
				wx.flash = maxf(wx.flash, 0.85)
			fx.flash_light(g + Vector3.UP * 6.0, 14.0, 0.35)
			Sound.play_at("thunder", g, 2.0)


## Éclair : colonne en zigzag de 75 m de haut, cœur blanc et halo bleu, qui vacille 0,4 s.
func _bolt(g: Vector3) -> void:
	var top := Vector3(g.x + randf_range(-5.0, 5.0), g.y + 75.0, g.z + randf_range(-5.0, 5.0))
	var pts: Array[Vector3] = [top]
	for i in range(1, 10):
		var f := float(i) / 10.0
		pts.append(Vector3(g.x + (top.x - g.x) * (1.0 - f) + randf_range(-2.4, 2.4) * (1.0 - f * 0.5),
			g.y + 75.0 * (1.0 - f),
			g.z + (top.z - g.z) * (1.0 - f) + randf_range(-2.4, 2.4) * (1.0 - f * 0.5)))
	pts.append(g)
	var core := _glow_mat(Color(1.0, 1.0, 1.0, 1.0))
	var glow := _glow_mat(Color(0.16, 0.47, 1.0, 0.55))
	var nodes: Array = []
	for i in 10:
		var a := pts[i]
		var seg := pts[i + 1] - a
		var seg_len := seg.length()
		var dir := seg / seg_len
		if dir.y < 0.0:
			dir = -dir
		var q := Quaternion(Vector3.UP, dir)
		for cfg in [[core, 0.16], [glow, 0.65]]:
			var mat: Material = cfg[0]
			var rad: float = cfg[1]
			var mi := _fx_node(_mesh["bolt"], mat, a + seg * 0.5)
			mi.basis = Basis(q) * Basis.from_scale(Vector3(rad, seg_len, rad))
			nodes.append(mi)
	_fx.append({"k": "bolt", "t": 0.0, "T": 0.4, "nodes": nodes, "mats": [core, glow]})


## Un tir de la mitrailleuse : rayon instantané dans l'axe de la voiture, arrêté par les murs et par la
## première voiture touchée ; un tir sur deux blesse la cible.
func _gun_shot(c: Car) -> void:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var h := _heading(c)
	c.gun_n += 1
	var n := c.gun_n
	var cp := c.global_position
	var sx := cp.x + sin(h) * (float(t["L"]) * 0.5 + 0.3)
	var sz := cp.z + cos(h) * (float(t["L"]) * 0.5 + 0.3)
	var sy := cp.y + minf(1.1, float(t["ride"]) + float(t["H"]) * 0.62)
	var a := h + randf_range(-0.014, 0.014)
	var dx := sin(a)
	var dz := cos(a)
	var rl := GUN_RANGE
	var d := 2.0
	while d <= GUN_RANGE:
		if arena.psdf(sx + dx * d, sz + dz * d) > -0.2:
			rl = d - 1.0
			break
		d += 2.0
	var tg: Car = null
	for o in cars:
		if o == c or not o.alive:
			continue
		var op := o.global_position
		var rx := op.x - sx
		var rz := op.z - sz
		if absf(rx * dz - rz * dx) > o.rad + 0.3 or rx * dx + rz * dz < -o.rad or sy < op.y - 0.2 or sy > op.y + _top(o) + 0.2:
			continue
		# Rayon contre le rectangle de la voiture (méthode des plans), dans son repère.
		var oh := _heading(o)
		var s2 := sin(oh)
		var c2 := cos(oh)
		var ot: Dictionary = VehicleTypes.TYPES[o.type_id]
		var t0 := 0.0
		var t1 := rl
		for ax in 2:
			var po := (-rx * c2 + rz * s2) if ax == 0 else (-rx * s2 - rz * c2)
			var u := (dx * c2 - dz * s2) if ax == 0 else (dx * s2 + dz * c2)
			var hh := (float(ot["W"]) if ax == 0 else o.hf + o.hr) * 0.5 + 0.12
			if ax == 1:
				po -= (o.hf - o.hr) * 0.5          # la boîte suit la tôle enfoncée
			if absf(u) < 1e-5:
				if absf(po) > hh:
					t1 = -1.0
					break
			else:
				var ta := (-hh - po) / u
				var tb := (hh - po) / u
				if ta > tb:
					var sw := ta
					ta = tb
					tb = sw
				t0 = maxf(t0, ta)
				t1 = minf(t1, tb)
				if t0 > t1:
					t1 = -1.0
					break
		if t1 >= 0.0 and t0 < rl:
			rl = t0
			tg = o
	var hx := sx + dx * rl
	var hz := sz + dz * rl
	if tg != null and not tg.remote and n % 2 == 0:
		tg.hurt(Vector3(hx, sy, hz), 18000.0, c, false, tg.mass_kg * 0.5, Vector3(dx, 0.0, dz))
		tg.last_hit_t = Car.sim_t
		c.last_hit_t = Car.sim_t
	# Traceur : un trait lumineux de 8 à 12 m sur la trajectoire, 0,06 s.
	var a0 := randf() * maxf(0.0, rl - 8.0)
	var a1 := minf(rl, a0 + 8.0 + randf() * 4.0)
	var mid := Vector3(sx + dx * (a0 + a1) * 0.5, sy, sz + dz * (a0 + a1) * 0.5)
	var q := Quaternion(Vector3.UP, Vector3(dx, 0.0, dz))
	var nodes: Array = []
	for cfg in [["tr_core", 0.07], ["tr_glow", 0.22]]:
		var mat: Material = _mesh[cfg[0]]
		var rad: float = cfg[1]
		var mi := _fx_node(_mesh["bolt"], mat, mid)
		mi.basis = Basis(q) * Basis.from_scale(Vector3(rad, a1 - a0, rad))
		nodes.append(mi)
	_fx.append({"k": "tr", "t": 0.0, "T": 0.06, "nodes": nodes})
	var fx := Fx.inst
	for i in 3:
		var dd := (float(i) + randf()) * rl / 3.0
		fx.spark.emit(Vector3(sx + dx * dd, sy + randf_range(-0.04, 0.04), sz + dz * dd), Vector3.ZERO, 0.07, 0.16 + dd * 0.004, 0.0, Color(1.0, 0.9, 0.5, 1.0), 0.0)
	fx.fire.emit(Vector3(sx + dx * 0.3, sy, sz + dz * 0.3), Vector3(dx * 2.0, 0.0, dz * 2.0), 0.07, 0.55, 1.0, Color(1.0, 0.85, 0.4, 1.0), 0.0)
	fx.fw.emit(Vector3(sx + dx * 0.5, sy, sz + dz * 0.5), Vector3.ZERO, 0.05, 1.1, 1.0, Color(1.0, 0.9, 0.5, 0.8), 0.0)
	if tg != null or rl < GUN_RANGE - 1.0:
		for i in 4:
			var qa := randf() * TAU
			var s3 := randf_range(1.0, 4.0)
			fx.spark.emit(Vector3(hx, sy + randf_range(-0.2, 0.3), hz), Vector3(cos(qa) * s3 - dx * 2.0, randf_range(0.5, 3.0), sin(qa) * s3 - dz * 2.0),
				randf_range(0.15, 0.3), randf_range(0.05, 0.1), 0.0, Color(1.0, 0.75, 0.3, 1.0), 9.8)
	if n % 2 == 1 and _cam_dist(cp) < 90.0:
		Sound.play_at("pop", Vector3(sx, sy, sz), 0.5, 2.2)
	if c.is_player:
		shake = maxf(shake, 0.06)


## Avance les effets courts : dôme de l'onde de choc, éclair, traceurs.
func _step_fx(dt: float) -> void:
	for i in range(_fx.size() - 1, -1, -1):
		var f: Dictionary = _fx[i]
		f["t"] = float(f["t"]) + dt
		var p: float = float(f["t"]) / float(f["T"])
		var nodes: Array = f["nodes"]
		if p >= 1.0:
			for n in nodes:
				if is_instance_valid(n):
					(n as Node).queue_free()
			_fx.remove_at(i)
			continue
		var mats: Array = f.get("mats", [])
		match f["k"]:
			"dome":
				var R: float = f["R"]
				var e := 1.0 - (1.0 - p) * (1.0 - p)
				(nodes[0] as Node3D).scale = Vector3(R * e + 0.4, R * 0.5 * e + 0.3, R * e + 0.4)
				(nodes[1] as Node3D).scale = Vector3.ONE * (R * e + 0.5)
				(mats[0] as ShaderMaterial).set_shader_parameter("amp", 1.6 * (1.0 - p))
				(mats[1] as ShaderMaterial).set_shader_parameter("col", Color(0.62, 0.86, 1.0, 0.95 * (1.0 - p)))
			"bolt":
				var o := 1.0 if p < 0.1 else (0.25 if p < 0.2 else (1.0 if p < 0.35 else 1.0 - (p - 0.35) / 0.65))
				(mats[0] as ShaderMaterial).set_shader_parameter("col", Color(1.0, 1.0, 1.0, o))
				(mats[1] as ShaderMaterial).set_shader_parameter("col", Color(0.16, 0.47, 1.0, 0.55 * o))


func _fx_node(mesh: Mesh, mat: Material, pos: Vector3) -> MeshInstance3D:
	var mi := _node(mesh, pos, false)
	mi.material_override = mat
	return mi


func _weather() -> Weather:
	if _wx == null or not is_instance_valid(_wx):
		_wx = null
		for n in get_parent().get_children():
			if n is Weather:
				_wx = n
				break
	return _wx


## Distance de la caméra à un point (au sol).
func _cam_dist(pos: Vector3) -> float:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return 1e9
	return Vector2(cam.global_position.x - pos.x, cam.global_position.z - pos.z).length()


## Secousse de la caméra, de k au point pos jusqu'à 0 à rng mètres de là.
func _shake_near(pos: Vector3, rng: float, k: float) -> void:
	var dc := _cam_dist(pos)
	if dc < rng:
		shake = maxf(shake, k * (1.0 - dc / rng))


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
		if not c.alive and not _dead_at.has(c):
			_dead_at[c] = Car.sim_t
		# Entrée dans une flaque d'huile : éclaboussure de boue (la glissade et le son sont dans car.gd).
		var ip: Variant = c.get("_in_pud")
		var inp := ip != null and bool(ip)
		if inp and not _pud_in.get(c, false):
			splash(c.global_position, c.linear_velocity)
		_pud_in[c] = inp
	for c in cars:
		if c.fl_t > 0.0:
			c.fl_t -= dt
			_flame_hit(c, dt)
		if c.burn_t > 0.0:
			c.burn_t -= dt
		if c.turbo > 0.0:
			c.turbo -= dt
		if c.shield_t > 0.0:
			c.shield_t -= dt
			if not c.alive:
				c.shield_t = 0.0
		if c.shield_f > 0.0:
			c.shield_f = maxf(0.0, c.shield_f - dt * 4.0)
		if c.jump_t > 0.0:
			c.jump_t -= dt
		if c.gun_t > 0.0:
			c.gun_t -= dt
			c.gun_c -= dt
			if not c.alive:
				c.gun_t = 0.0
			else:
				var shots := 0
				while c.gun_c <= 0.0 and shots < 3:
					c.gun_c += GUN_DT
					_gun_shot(c)
					shots += 1
	_step_grenades(dt)
	_step_tnt(dt)
	_step_missiles(dt)
	_step_zaps(dt)
	_step_fx(dt)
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
	# Bulles des boucliers : cachées une fois finis (ou à la mort, ou vues de l'intérieur du cockpit),
	# qui clignotent pendant la dernière seconde, et s'illuminent quand elles encaissent un choc.
	for c: Car in _shields.keys():
		var m: MeshInstance3D = _shields[c]
		if not is_instance_valid(c) or not is_instance_valid(m):
			_shields.erase(c)
			continue
		var st := c.shield_t
		if st <= 0.0 or not c.alive or (c.cockpit != null and c.cockpit.visible):
			m.visible = false
			continue
		m.visible = true
		var amp := 1.0 if st > 1.3 else 0.2 + 0.8 * (1.0 if sin(t * 30.0) > 0.0 else 0.25) * st / 1.3
		(m.material_override as ShaderMaterial).set_shader_parameter("amp", amp + c.shield_f * 1.3)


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
		if o == c or not o.alive or o.remote or o.shield_t > 0.0:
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
		o.hp -= 22.0 * k / Car.HP_RES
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
		var hit := float(g["t"]) > 1.9 or arena.psdf(p.x, p.z) > 0.0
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
			if not demo:
				Sound.beep(660)
		# Clignote en rouge, de plus en plus vite.
		var mi: MeshInstance3D = tn["m"]
		mi.set_instance_shader_parameter("flash", 1.3 if sin(t * (34.0 if t < 1.0 else 12.0)) > 0.0 else 0.0)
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
			(tn["lab"] as Node).queue_free()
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
		if int(q["n"]) % 2 == 0:
			fx.smoke.emit(tail, Vector3(-sa * 1.2 + randf_range(-0.3, 0.3), randf_range(0.1, 0.5), -ca * 1.2 + randf_range(-0.3, 0.3)),
				randf_range(1.1, 1.8), randf_range(0.35, 0.55), 2.4, Color(0.82, 0.8, 0.78, 0.42), -0.1)
		var o: Car = q["o"]
		if hm and tg and tg.is_player and Car.sim_t - float(q["bp"]) > 0.32 and Vector2(tg.global_position.x - p.x, tg.global_position.z - p.z).length() < 45.0:
			q["bp"] = Car.sim_t
			Sound.beep(1500)
		var hit := t > (5.5 if hm else 2.4) or arena.psdf(p.x, p.z) > -0.2 or p.y < arena.height_at(p.x, p.z) + 0.05
		if not hit:
			for c in cars:
				if not c.alive and Car.sim_t - float(_dead_at.get(c, Car.sim_t)) > 8.0:
					continue           # vieille épave : le missile passe au-dessus
				if c == o and t < 0.35:
					continue
				var cp := c.global_position
				var dx := p.x - cp.x
				var dz := p.z - cp.z
				if dx * dx + dz * dz > (c.rad + 0.4) * (c.rad + 0.4):
					continue
				var ct: Dictionary = VehicleTypes.TYPES[c.type_id]
				var lp := c.global_transform.affine_inverse() * p
				if absf(lp.x) < float(ct["W"]) * 0.5 + 0.25 and lp.z < c.hf + 0.25 and lp.z > -c.hr - 0.25 and p.y > cp.y - 0.2 and p.y < cp.y + _top(c) + 0.4:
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


## Brûlure noire au sol (scorch du jeu web), si le sol de l'arène sait la dessiner.
func _scorch(pos: Vector3, r: float) -> void:
	if arena.has_method("scorch"):
		arena.call("scorch", pos, r)


## Éclaboussure de boue (splash du jeu web) : 16 gouttes autour du point, entraînées par vel.
func splash(pos: Vector3, vel: Vector3) -> void:
	var fx := Fx.inst
	if fx == null:
		return
	for i in 16:
		var a := randf() * TAU
		var s := randf_range(1.5, 4.0)
		fx.mud.emit(pos + Vector3(cos(a) * 0.8, 0.2, sin(a) * 0.8), Vector3(cos(a) * s + vel.x * 0.3, randf_range(1.5, 3.5), sin(a) * s + vel.z * 0.3),
			randf_range(0.5, 0.9), randf_range(0.06, 0.13), 0.0, Color(0.05, 0.045, 0.04, 1.0), 9.8)


## Explosion : souffle les voitures et les accessoires, abîme, feu, fumée, éclair.
func boom(pos: Vector3, R: float, pw: float, o: Car) -> void:
	shake = maxf(shake, blast(pos, R, pw, o, cars, arena))


## La même explosion hors du mode Nawak (missile de la zone militaire de Pacific Fury) ; renvoie la secousse de la caméra.
static func blast(pos: Vector3, R: float, pw: float, o: Car, cars: Array[Car], arena: Arena) -> float:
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
	for i in 50:
		var a := randf() * TAU
		var u := randf()
		var s := randf_range(3.0, 11.0) * pw
		fx.fire.emit(pos + Vector3.UP * 0.3, Vector3(cos(a) * s * (1.0 - u * 0.5), randf_range(2.0, 9.0), sin(a) * s * (1.0 - u * 0.5)),
			randf_range(0.35, 0.8), randf_range(0.6, 1.3), 1.2, Color(1.0, randf_range(0.45, 0.75), 0.12, 1.0), -1.0)
	for i in 24:
		var a := randf() * TAU
		var s := randf_range(1.0, 4.0)
		fx.smoke.emit(pos + Vector3.UP * 0.6, Vector3(cos(a) * s, randf_range(1.5, 4.0), sin(a) * s),
			randf_range(1.6, 2.8), randf_range(1.2, 2.0), 3.0, Color(0.2, 0.19, 0.18, 0.55), -0.3)
	# Boule de lumière, éclair (HQ), gerbe d'étincelles et éclats (impactFx(x, z, 13, true)),
	# sol brûlé (boom du jeu web).
	fx.fw.emit(pos + Vector3.UP, Vector3.ZERO, 0.18, R * 1.4, 2.0, Color(1.0, 0.9, 0.7, 0.9), 0.0)
	fx.flash_light(pos + Vector3.UP * 2.0, 9.0, 0.45)
	fx.impact(pos, 13.0)
	Car.crash(13.0, pos, true, arena)     # impactFx : fracas et public qui s'enflamme
	arena.scorch(pos, R * 0.45)
	var cam := arena.get_viewport().get_camera_3d()
	if cam:
		var dc := Vector2(cam.global_position.x - pos.x, cam.global_position.z - pos.z).length()
		if dc < R * 3.0:
			return 0.7 * (1.0 - dc / (R * 3.0))
	return 0.0
