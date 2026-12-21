class_name CartShelters
extends Node3D
## Parking : abris de chariots de l'enceinte (ParkingZone.SHELTERS), entièrement destructibles, en morceaux,
## sur le principe de la grange du Champ de maïs (ArenaBarn) : poteaux d'acier galvanisé, deux lisses de
## chaque côté par travée, toit en tôle translucide d'une pièce par travée.
## Intacts, les morceaux sont des RigidBody3D gelés sur la couche du monde : l'abri arrête une voiture lente
## comme un mur. Une voiture qui arrive vite (plus de SPEED m/s vers l'abri) libère les morceaux autour du
## point de choc ; ils deviennent des accessoires (couche 3). Une lisse ou un toit qui ne porte plus sur
## rien tombe à son tour, avec un petit délai. Même construction que SHELT dans docs/index.html.

const L := 5.6              # longueur (x, m), deux travées
const D := 2.2              # profondeur (z)
const H := 2.25             # hauteur sous le toit
const SPEED := 3.0          # vitesse de choc qui casse l'abri (m/s) : de l'acier léger, pas un mur

var arena: Arena
## Morceaux : {"p": centre (monde), "h": demi-dimensions, "rx": inclinaison, "m": masse, "k": 0 lisse,
## 1 poteau, 3 toit, "sup": porteurs, "need", "b": corps, "out", "t"} (comme ArenaBarn).
var _pc: Array = []
var _dirty := false
var _mats: Array = []


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "AbrisChariots"


## Morceaux de tous les abris, centres dans le repère du monde (sans le relief, plat au Parking).
static func pieces() -> Array:
	var P: Array = []
	for s in ParkingZone.SHELTERS:
		var o := Vector3(s[0], 0.0, s[1])
		var posts := {}
		for ix in 3:
			for sz in [-1.0, 1.0]:
				posts[ix * 2 + (0 if sz < 0.0 else 1)] = P.size()
				P.append({"p": o + Vector3(-L * 0.5 + ix * L * 0.5, H * 0.5, sz * D * 0.5), "h": Vector3(0.04, H * 0.5, 0.04),
					"rx": 0.0, "m": 14.0, "k": 1, "sup": [], "need": 1})
		for bay in 2:
			var xc := -L * 0.25 + bay * L * 0.5
			for sz in [-1.0, 1.0]:
				for y in [0.55, 0.95]:
					P.append({"p": o + Vector3(xc, y, sz * D * 0.5), "h": Vector3(L * 0.25 - 0.05, 0.025, 0.025), "rx": 0.0, "m": 6.0,
						"k": 0, "sup": [posts[bay * 2 + (0 if sz < 0.0 else 1)], posts[(bay + 1) * 2 + (0 if sz < 0.0 else 1)]], "need": 1})
			var sup: Array = [posts[bay * 2], posts[bay * 2 + 1], posts[bay * 2 + 2], posts[bay * 2 + 3]]
			P.append({"p": o + Vector3(xc, H + 0.06, 0.0), "h": Vector3(L * 0.25 + 0.06, 0.03, D * 0.5 + 0.25), "rx": 0.06, "m": 30.0,
				"k": 3, "sup": sup, "need": 2})
	return P


func _ready() -> void:
	var steel := ArenaDecor.mat(0x9aa1a6, 0.45, 0.6, false)
	var roof := ArenaDecor.mat(0xc8d2d6, 0.35, 0.1, true)
	roof.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	roof.albedo_color.a = 0.62
	_mats = [steel, steel, steel, roof]
	var base := arena.height_at(0.0, 0.0)
	_pc = pieces()
	for p in _pc:
		var b := RigidBody3D.new()
		b.mass = p["m"]
		b.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
		b.freeze = true
		b.collision_layer = Car.LAYER_WORLD
		b.collision_mask = 0
		b.linear_damp = 0.3
		b.angular_damp = 0.6
		var pm := PhysicsMaterial.new()
		pm.friction = 0.7
		pm.bounce = 0.1
		b.physics_material_override = pm
		var h: Vector3 = p["h"]
		var cs := CollisionShape3D.new()
		var bx := BoxShape3D.new()
		bx.size = h * 2.0
		cs.shape = bx
		b.add_child(cs)
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = h * 2.0
		mi.mesh = bm
		mi.material_override = _mats[p["k"]]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if Quality.hq() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b.add_child(mi)
		b.transform = Transform3D(Basis(Vector3.RIGHT, p["rx"]), p["p"] + Vector3(0.0, base, 0.0))
		add_child(b)
		p["b"] = b
		p["out"] = false
		p["t"] = -1.0


func _physics_process(dt: float) -> void:
	var m := arena.get_parent()
	var cs: Variant = m.get("cars") if m else null
	if cs is Array:
		for c in cs:
			if is_instance_valid(c) and c is Car:
				_hit(c as Car)
	if _dirty:
		_dirty = false
		for p in _pc:
			if p["out"] or p["t"] >= 0.0 or (p["sup"] as Array).is_empty():
				continue
			var n := 0
			for i in p["sup"]:
				if _pc[i]["out"]:
					n += 1
			if n >= int(p["need"]):
				p["t"] = randf_range(0.04, 0.22)
	for p in _pc:
		if p["t"] >= 0.0 and not p["out"]:
			p["t"] -= dt
			if p["t"] < 0.0:
				_free(p, Vector3(randf_range(-0.8, 0.8), -0.5, randf_range(-0.8, 0.8)))


## Une voiture rapide qui touche un abri libère les morceaux autour du point de choc (ArenaBarn._hit).
func _hit(c: Car) -> void:
	var p := c.global_position
	var near := false
	for s in ParkingZone.SHELTERS:
		if absf(p.x - s[0]) < L * 0.5 + 4.5 and absf(p.z - s[1]) < D * 0.5 + 4.5:
			near = true
	if not near:
		return
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var hl: float = (c.hf + c.hr) * 0.5 + 0.35      # longueur actuelle, tôle enfoncée comprise
	var hw: float = float(t["W"]) * 0.5 + 0.35
	var fwd := c.global_basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 1e-4:
		return
	fwd = fwd.normalized()
	var side := Vector3(fwd.z, 0.0, -fwd.x)
	var bc := p + fwd * (c.hf - c.hr) * 0.5         # milieu de la boîte de contact
	var v := c.linear_velocity
	var vh := Vector3(v.x, 0.0, v.z)
	var sp := vh.length()
	if sp < SPEED:
		return
	var base := arena.height_at(0.0, 0.0)
	var hit := -1
	var best := 1e9
	for i in _pc.size():
		var q: Dictionary = _pc[i]
		if q["out"] or q["k"] == 3:
			continue
		var h: Vector3 = q["h"]
		var d: Vector3 = q["p"] - Vector3(bc.x, 0.0, bc.z)
		d.y = 0.0
		if float(q["p"].y) - h.y + base > p.y + 2.0:
			continue
		if absf(d.x) > h.x + absf(fwd.x) * hl + absf(side.x) * hw:
			continue
		if absf(d.z) > h.z + absf(fwd.z) * hl + absf(side.z) * hw:
			continue
		if absf(d.dot(fwd)) > hl + absf(fwd.x) * h.x + absf(fwd.z) * h.z:
			continue
		if absf(d.dot(side)) > hw + absf(side.x) * h.x + absf(side.z) * h.z:
			continue
		if vh.dot(d) <= 0.0 and d.length_squared() > 0.25:
			continue
		if d.length_squared() < best:
			best = d.length_squared()
			hit = i
	if hit < 0:
		return
	var c0: Vector3 = _pc[hit]["p"]
	var r := 1.1 + sp * 0.12
	var freed := 0.0
	for q in _pc:
		if q["out"] or q["k"] == 3:
			continue
		var d: Vector3 = q["p"] - c0
		if Vector2(d.x, d.z).length() < r:
			_free(q, vh * randf_range(0.5, 0.85) + Vector3(randf_range(-1.0, 1.0), randf_range(0.8, 2.5), randf_range(-1.0, 1.0)))
			freed += float(q["m"])
	c.linear_velocity = v * (1.0 - minf(0.2, freed / c.mass * 0.8))
	Sound.crash(minf(sp, 12.0), c0 + Vector3(0.0, base + 1.0, 0.0), false)
	if Fx.inst:
		Fx.inst.impact(c0 + Vector3(0.0, base + 0.8, 0.0), sp)
	arena.cheer(0.3)


## Libère un morceau : il devient un accessoire (couche 3) qui tombe et roule.
func _free(q: Dictionary, vel: Vector3) -> void:
	q["out"] = true
	q["t"] = -1.0
	_dirty = true
	var b: RigidBody3D = q["b"]
	if not is_instance_valid(b):
		return
	b.collision_layer = ArenaProps.LAYER_PROPS
	b.collision_mask = Car.LAYER_WORLD | Car.LAYER_CARS | ArenaProps.LAYER_PROPS
	b.freeze = false
	b.linear_velocity = vel
	b.angular_velocity = Vector3(randf_range(-2.0, 2.0), randf_range(-1.0, 1.0), randf_range(-2.0, 2.0))
	b.sleeping = false
