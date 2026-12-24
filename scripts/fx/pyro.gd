class_name Pyro
extends Node3D
## Pyrotechnie de l'arène (jeu web, lignes 930-946 et 975-977) :
## - feux d'artifice : fusées qui montent en traînant des étincelles puis éclatent en gerbe de
##   130 particules (palette de 7 couleurs) avec un éclair, à chaque élimination (4, ou 6 si le
##   joueur a fait la victime) et à la victoire (10) ;
## - 18 buses de flammes posées sur la barrière, qui crachent en vague à chaque élimination ;
## - confettis lancés par le public à chaque élimination (HQ) ;
## - flashs d'appareils photo dans les tribunes, plus nombreux quand le public s'enflamme (HQ).
## Tout passe par les réserves de particules de Fx (fw, fire, smoke, conf, spark).
## Créé par ArenaDecor ; main.gd l'appelle par Pyro.inst (knockout, fireworks).

const G := 9.81
## Palette des gerbes (FWC du jeu web).
const FWC := [Color(1, 0.25, 0.2), Color(0.3, 0.6, 1), Color(1, 0.85, 0.2), Color(0.3, 1, 0.45),
	Color(1, 0.35, 0.9), Color(1, 1, 1), Color(1, 0.55, 0.12)]
const CONF := [Color(1, 0.3, 0.2), Color(1, 0.85, 0.2), Color(0.3, 0.6, 1), Color(0.3, 1, 0.45),
	Color(1, 0.4, 0.9), Color(1, 1, 1)]
const NJ := 18

static var inst: Pyro

var arena: Arena
var decor: ArenaDecor
var hq := false
## Fusées en vol : {p, v, t (âge, négatif = attente), b (âge de l'éclatement), c (couleur)}.
var _fw: Array[Dictionary] = []
## Buses de flammes : {p, t (durée restante), d (attente), a (accumulateur de particules), lit}.
var _jets: Array[Dictionary] = []
var _flash_acc := 0.0


func _init(p_decor: ArenaDecor) -> void:
	name = "Pyro"
	decor = p_decor
	arena = p_decor.arena
	hq = Quality.hq()
	inst = self


func _exit_tree() -> void:
	if inst == self:
		inst = null


func _ready() -> void:
	_build_jets()


## Rayon du bord de l'arène dans la direction (dx, dz) (sdf < s), par dichotomie.
func _edge(dx: float, dz: float, s: float, n: int) -> float:
	var lo := 0.0
	var hi := 150.0
	for k in n:
		var m := (lo + hi) * 0.5
		if arena.sdf(dx * m, dz * m) < s:
			lo = m
		else:
			hi = m
	return lo


## Buses posées sur la barrière tout autour de l'arène (JETS du jeu web).
func _build_jets() -> void:
	var bank := arena.data.bank
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.22
	cyl.bottom_radius = 0.3
	cyl.height = 0.5
	cyl.radial_segments = 10
	cyl.rings = 1
	var m := ArenaDecor.std()
	m.albedo_color = Color.hex(0x2b2a28ff)
	m.metallic = 0.7
	m.roughness = 0.4
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = cyl
	var cote := arena.kind == Arena.COTE
	var bois := arena.kind == Arena.BOIS
	for i in NJ:
		var a := float(i) / NJ * TAU + 0.09
		var dx := cos(a)
		var dz := sin(a)
		var r := _edge(dx, dz, 0.2, 22)
		var x := dx * r
		var z := dz * r
		# Pacific Fury : pas de buse en mer (aucune barrière, elle flotterait sur l'eau) ; au pied de la falaise,
		# où il n'y a pas de barrière non plus, elle est posée au sol.
		if cote and z < CoteData.shore_z(x):
			continue
		# Une promenade dans les bois : au sol, contre les troncs et les rochers du bord ; aucune dans la rivière.
		if bois and BoisData.water(x, z, arena.height_at(x, z)) > 0.02:
			continue
		if arena.kind == Arena.ALASKA and AlaskaData.thin_d(x, z) > -1.0:      # Alaska : aucune barrière au large du lac
			continue
		# Le réveil du volcan : pas de buse dans le tunnel.
		if arena.kind == Arena.VOLCAN and VolcanData.roof(x * 0.95, z) < 100.0:
			continue
		var up := 1.2 if bank > 3.0 else bank + 1.1
		if bois or (cote and x > 100.0 and z < 64.0):
			up = 0.45
		var y := arena.height_at(x - dx * 0.6, z - dz * 0.6) + up
		_jets.append({"p": Vector3(x, y, z), "t": 0.0, "d": 0.0, "a": 0.0, "lit": true})
	mm.instance_count = _jets.size()
	for i in _jets.size():
		mm.set_instance_transform(i, Transform3D(Basis(), (_jets[i]["p"] as Vector3) - Vector3(0.0, 0.2, 0.0)))
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "Buses"
	mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # immobiles
	mmi.multimesh = mm
	mmi.material_override = m
	add_child(mmi)


# ---------------------------------------------------------------- déclencheurs

## Élimination : vague de flammes, confettis et, si la victime n'est pas le joueur,
## feux d'artifice (6 si c'est le joueur qui l'a éliminée, sinon 4).
func knockout(fire_works: bool, by_player: bool) -> void:
	flame_jets()
	confetti()
	if fire_works:
		fireworks(6 if by_player else 4)


func fireworks(n: int) -> void:
	var dome := arena.kind == Arena.DOME
	for i in n:
		var a := randf() * TAU
		var dx := cos(a)
		var dz := sin(a)
		var r := _edge(dx, dz, 0.0, 20) + randf_range(8.0, 22.0)
		var x := randf_range(-38.0, 38.0) if dome else dx * r
		var z := randf_range(-18.0, 18.0) if dome else dz * r
		_fw.append({"p": Vector3(x, 3.0, z),
			"v": Vector3(-dx * randf_range(0.5, 2.5), randf_range(12.0, 14.5) if dome else randf_range(24.0, 30.0), -dz * randf_range(0.5, 2.5)),
			"t": -i * randf_range(0.22, 0.4), "b": randf_range(1.1, 1.5), "c": FWC.pick_random()})


func flame_jets() -> void:
	for i in _jets.size():
		_jets[i]["d"] = i * 0.055
		_jets[i]["t"] = 1.15
		_jets[i]["lit"] = false


func confetti() -> void:
	var pts := decor.crowd_points
	if not hq or pts.is_empty() or Fx.inst == null:
		return
	var pool := Fx.inst.conf
	for i in 5:
		var p := pts[randi() % pts.size()] + Vector3(0.0, 2.0, 0.0)
		for k in 40:
			var c: Color = CONF.pick_random()
			var a := randf() * TAU
			var s := randf_range(1.0, 4.0)
			pool.emit(p, Vector3(cos(a) * s, randf_range(3.0, 7.0), sin(a) * s), randf_range(3.0, 4.5),
				randf_range(0.09, 0.16), 0.0, c, 1.6)


# ---------------------------------------------------------------- mise à jour

func _process(dt: float) -> void:
	var fx := Fx.inst
	if fx == null or dt <= 0.0:
		return
	if not _fw.is_empty():
		_update_fireworks(dt, fx)
	_update_jets(dt, fx)
	# Flashs d'appareils photo (1,5 + HYPE x 28 par seconde).
	var pts := decor.crowd_points
	if hq and not pts.is_empty() and not decor.in_garage:
		_flash_acc += (1.5 + decor.hype * 28.0) * dt
		while _flash_acc >= 1.0:
			_flash_acc -= 1.0
			var p := pts[randi() % pts.size()]
			fx.spark.emit(p + Vector3(randf_range(-0.3, 0.3), 0.5, randf_range(-0.3, 0.3)), Vector3.ZERO,
				0.07, 0.45, 0.0, Color(1, 1, 1, 1), 0.0)


func _update_fireworks(dt: float, fx: Fx) -> void:
	var i := _fw.size() - 1
	while i >= 0:
		var f := _fw[i]
		f["t"] = float(f["t"]) + dt
		if float(f["t"]) < 0.0:
			i -= 1
			continue
		var v: Vector3 = f["v"]
		v.y -= G * 0.35 * dt
		var p: Vector3 = f["p"] + v * dt
		f["v"] = v
		f["p"] = p
		# Traînée d'étincelles.
		fx.fw.emit(p, Vector3(randf_range(-0.6, 0.6), -2.0, randf_range(-0.6, 0.6)), randf_range(0.3, 0.6), 0.4, -0.25,
			Color(1.0, 0.78, 0.45, 0.9), 2.0)
		if float(f["t"]) >= float(f["b"]):
			var c1: Color = f["c"]
			var c2: Color = FWC.pick_random()
			fx.fw.emit(p, Vector3.ZERO, 0.22, 9.0, 2.0, Color(1.0, 0.95, 0.85, 0.8), 0.0)
			for k in 130:
				var u := randf() * 2.0 - 1.0
				var ph := randf() * TAU
				var s2 := sqrt(1.0 - u * u)
				var inner := k > 95
				var sp := randf_range(4.0, 6.0) if inner else randf_range(10.0, 14.0)
				var c := c2 if inner else c1
				fx.fw.emit(p, Vector3(s2 * cos(ph) * sp, u * sp, s2 * sin(ph) * sp), randf_range(1.2, 1.9),
					randf_range(0.8, 1.15), -0.35, Color(c.r, c.g, c.b, 1.0), 3.0)
			_fw.remove_at(i)
		i -= 1


func _update_jets(dt: float, fx: Fx) -> void:
	for j in _jets:
		if float(j["t"]) <= 0.0:
			continue
		if float(j["d"]) > 0.0:
			j["d"] = float(j["d"]) - dt
			continue
		if not j["lit"]:
			j["lit"] = true
			_jet_light(j)
		j["t"] = float(j["t"]) - dt
		var p: Vector3 = j["p"]
		var a := float(j["a"]) + dt * 95.0
		while a >= 1.0:
			a -= 1.0
			fx.fire.emit(p + Vector3(randf_range(-0.2, 0.2), 0.0, randf_range(-0.2, 0.2)),
				Vector3(randf_range(-0.9, 0.9), randf_range(13.0, 19.0), randf_range(-0.9, 0.9)),
				randf_range(0.5, 0.8), randf_range(0.8, 1.25), 2.4, Color(1.0, randf_range(0.38, 0.7), 0.08, 1.0), -2.5)
		j["a"] = a
		if randf() < dt * 6.0:
			fx.smoke.emit(p + Vector3(0.0, 6.0, 0.0), Vector3(randf_range(-0.4, 0.4), randf_range(1.5, 3.0), randf_range(-0.4, 0.4)),
				randf_range(1.4, 2.2), randf_range(1.0, 1.6), 2.2, Color(0.18, 0.17, 0.16, 0.45), -0.3)


## Lumière de feu d'une buse qui s'allume (fireLights du jeu web), si Fx sait en poser une.
func _jet_light(j: Dictionary) -> void:
	if Fx.inst and Fx.inst.has_method("flash_light"):
		Fx.inst.call("flash_light", (j["p"] as Vector3) + Vector3(0.0, 2.0, 0.0), 2.2, 1.15)
