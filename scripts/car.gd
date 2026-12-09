extends RigidBody3D
## Voiture pilotable.
## Le corps est un RigidBody3D (objet physique de Godot). Chaque roue est un
## « rayon » lancé vers le sol : s'il touche, un ressort + amortisseur pousse la
## voiture vers le haut. Les pneus, le moteur et la boîte reprennent les formules
## et les valeurs du jeu web (classe Car, fonctions step et vert).

const VehicleData := preload("res://scripts/vehicle_data.gd")

const G := 9.81
const S0 := 0.1            # écrasement du ressort au repos (m)
const RAY_UP := 0.5        # le rayon part 50 cm au-dessus du point de contact
const DROOP := 0.25        # débattement vers le bas quand la roue est en l'air
const ROLL_CENTRE := 0.55  # les forces des pneus agissent un peu sous le centre de gravité

@export var vehicle_id := "rc"

var T: Dictionary
var a := 0.0   # centre de gravité -> essieu avant
var b := 0.0   # centre de gravité -> essieu arrière
var hc := 0.0  # hauteur du centre de gravité au-dessus du sol
var wheels: Array[Dictionary] = []

# État lisible par la caméra et l'affichage.
var steer := 0.0
var delta_steer := 0.0
var gear := 1
var rpm := 800.0
var speed_kmh := 0.0
var flipped := false

var _shift_t := 0.0
var _spin := 0.0
var _flip_t := 0.0
var _vf := 0.0
var _arena = null  # arène (scripts/arena_stade.gd)


func _ready() -> void:
	T = VehicleData.vehicle(vehicle_id)
	var wb: float = T["wb"]
	b = T["cgF"] * wb
	a = wb - b
	hc = T["ride"] * 0.7 + T["H"] * 0.5 + T["cabH"] * 0.1
	rpm = T["idle"]

	mass = T["mass"]
	var L: float = T["L"]
	var W: float = T["W"]
	var ht: float = T["H"] + T["cabH"] + T["ride"] * 0.5
	# Inertie : x = tangage, y = lacet, z = roulis (mêmes formules que le jeu web).
	inertia = Vector3(
		mass * (L * L + ht * ht) / 12.0 * 1.1,
		mass * (L * L + W * W) / 12.0 * 1.15,
		mass * (W * W + ht * ht) / 12.0 * 1.25)
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3.ZERO
	can_sleep = false
	continuous_cd = true
	physics_material_override = PhysicsMaterial.new()
	physics_material_override.friction = 0.5
	physics_material_override.bounce = 0.05

	_build_body()
	_build_wheels()
	_arena = get_tree().get_first_node_in_group("arena")


# ---------- construction (formes simples en attendant les vrais modèles .glb) ----------

func _build_body() -> void:
	var L: float = T["L"]
	var W: float = T["W"]
	var H: float = T["H"]
	var cab_h: float = T["cabH"]
	var ride: float = T["ride"]

	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.78, 0.1, 0.08)
	paint.metallic = 0.3
	paint.roughness = 0.35
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.1, 0.13, 0.17)
	glass.roughness = 0.1

	# Bas de caisse.
	var low_size := Vector3(W, H, L)
	var low_pos := Vector3(0, ride + H * 0.5 - hc, 0)
	_add_box("Caisse", low_size, low_pos, paint)
	# Habitacle (un peu en arrière du centre).
	var cab_size := Vector3(W * 0.86, cab_h, L * 0.46)
	var cab_pos := Vector3(0, ride + H + cab_h * 0.5 - hc, L * 0.06)
	_add_box("Habitacle", cab_size, cab_pos, glass)


func _add_box(n: String, size: Vector3, pos: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	mi.name = n
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	add_child(mi)
	var cs := CollisionShape3D.new()
	cs.name = n + "Collision"
	var sh := BoxShape3D.new()
	sh.size = size
	cs.shape = sh
	cs.position = pos
	add_child(cs)


func _build_wheels() -> void:
	var W: float = T["W"]
	var wr: float = T["wr"]
	var ww: float = T["ww"]
	var offroad: bool = T["shape"] in ["jeep", "dump", "raid", "tow"]
	var wx: float = W / 2.0 - ww * (0.12 if offroad else 0.3)

	var tyre := StandardMaterial3D.new()
	tyre.albedo_color = Color(0.06, 0.06, 0.06)
	tyre.roughness = 0.9
	var cyl := CylinderMesh.new()
	cyl.top_radius = wr
	cyl.bottom_radius = wr
	cyl.height = ww
	cyl.radial_segments = 16

	# Ordre : avant gauche, avant droite, arrière gauche, arrière droite.
	# L'avant de la voiture est vers -Z (convention de Godot).
	for k in 4:
		var front := k < 2
		var x := -wx if k % 2 == 0 else wx
		var z := -a if front else b
		var pivot := Node3D.new()
		pivot.name = "Roue%d" % k
		add_child(pivot)
		var spin := Node3D.new()
		pivot.add_child(spin)
		var mi := MeshInstance3D.new()
		mi.mesh = cyl
		mi.material_override = tyre
		mi.rotation.z = PI / 2.0
		spin.add_child(mi)
		wheels.append({
			"x": x, "z": z, "front": front,
			"pivot": pivot, "spin": spin, "angle": 0.0,
			"contact": false, "dist": RAY_UP + S0 + DROOP, "load": 0.0,
		})


# ---------- physique ----------

func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	var dt := state.step
	var xf := state.transform
	var bs := xf.basis
	var fwd := -bs.z
	var right := bs.x
	var up := bs.y
	var v := state.linear_velocity
	var w := state.angular_velocity
	var m := mass
	var wb: float = T["wb"]
	var wr: float = T["wr"]

	flipped = up.y < 0.35
	var act := not flipped
	var st_in := Controls.steer if act else 0.0
	var thr := Controls.throttle if act else 0.0
	var brk := Controls.brake if act else 0.0
	var hb := Controls.handbrake and act

	var vf := v.dot(fwd)
	var vr := v.dot(right)
	var spd := absf(vf)
	_vf = vf

	# Direction : le volant suit la commande à vitesse limitée,
	# et braque moins à haute vitesse.
	steer += clampf(st_in - steer, -7.0 * dt, 7.0 * dt)
	var max_st: float = T["steer"] * 1.2 * (0.62 + 0.38 / (1.0 + spd * 0.035))
	var dl := steer * max_st
	delta_steer = dl

	# --- Suspension : un rayon par roue ---
	var space := state.get_space_state()
	var kA := m * G / (2.0 * S0 * wb)
	var wf := clampf((up.y - 0.3) / 0.25, 0.0, 1.0)
	var Nf := 0.0
	var Nr := 0.0
	for wh in wheels:
		var mount := xf * Vector3(wh["x"], -hc + RAY_UP, wh["z"])
		var ray_len := RAY_UP + S0 + DROOP
		var q := PhysicsRayQueryParameters3D.create(mount, mount - up * ray_len)
		q.exclude = [get_rid()]
		var hit := space.intersect_ray(q)
		wh["contact"] = false
		wh["load"] = 0.0
		wh["dist"] = ray_len
		if hit.is_empty():
			continue
		var dist := mount.distance_to(hit["position"])
		wh["dist"] = dist
		var pen := RAY_UP + S0 - dist
		if pen <= 0.0 or wf <= 0.0:
			continue
		var rel: Vector3 = hit["position"] - xf.origin
		var vpy := (v + w.cross(rel)).dot(up)
		var kk := kA * (b if wh["front"] else a)
		var f := kk * (pen - 0.085 * vpy)
		if pen > S0 + 0.13:
			f += kk * 8.0 * (pen - S0 - 0.13)  # butée de fin de course
		if f <= 0.0:
			continue
		f *= wf
		state.apply_force(up * f, rel)
		wh["contact"] = true
		wh["load"] = f
		if wh["front"]:
			Nf += f
		else:
			Nr += f

	var N := Nf + Nr
	var gnd := clampf(N / (m * G), 0.0, 1.3)
	var air := gnd < 0.05

	# --- Adhérence selon le sol (goudron = 1.3, terre = 1) ---
	var pF := xf.origin + fwd * a
	var pR := xf.origin - fwd * b
	var tF := 0.0
	var tR := 0.0
	if _arena:
		tF = _arena.tar_at(pF.x, pF.z)
		tR = _arena.tar_at(pR.x, pR.z)
	var muF: float = lerpf(1.0, 1.3, tF) * T["grip"]
	var muR: float = lerpf(1.0, 1.3, tR) * T["grip"]

	# --- Boîte de vitesses automatique et marche arrière ---
	if gear > 0:
		if brk > 0.1 and thr < 0.1 and vf < 0.7:
			gear = -1
	elif thr > 0.1 and vf > -0.7:
		gear = 1
	var drive := thr if gear > 0 else brk
	var brake := brk if gear > 0 else thr
	var gears: Array = T["gears"]
	var ratio: float = (gears[gear - 1] if gear > 0 else gears[0] * 1.15) * T["fin"]
	var rpm_w: float = spd / wr * ratio * 9.549
	var red: float = T["red"]
	var idle: float = T["idle"]
	_shift_t -= dt
	if act and gear > 0 and _shift_t <= 0.0:
		if rpm_w > red * 0.92 and gear < gears.size() and drive > 0.3:
			gear += 1
			_shift_t = 0.14
		elif gear > 1 and rpm_w < red * 0.42:
			gear -= 1
			_shift_t = 0.1

	# --- Moteur ---
	var slip1 := absi(gear) == 1 and rpm_w < idle * 1.7
	var tgt: float
	if air:
		tgt = idle + drive * (red * 0.86 - idle)
	elif slip1:
		tgt = maxf(rpm_w * (1.0 + _spin * 0.45), idle + drive * (red * 0.55 - idle))
	else:
		tgt = maxf(rpm_w * (1.0 + _spin * 0.45), idle)
	if tgt > red:
		tgt = red * randf_range(0.96, 1.0)
	rpm += (tgt - rpm) * (1.0 - exp(-dt * (14.0 if tgt > rpm else 8.0)))
	var xr := minf(rpm / red, 1.0)
	var tq: float = T["tq"] * (0.72 + 0.28 * sin(PI * xr * 0.88))
	var Fd := 0.0
	if act and not air:
		Fd = tq * ratio * 0.85 / wr * drive * (0.35 if _shift_t > 0.0 else 1.0) * (1.0 if gear > 0 else -1.0)
	if rpm_w > red * 1.01:
		Fd = 0.0

	# --- Motricité : la force ne dépasse pas ce que les pneus peuvent tenir ---
	var awd: bool = T["drive"] == "awd"
	var fwd_drive: bool = T["drive"] == "fwd"
	var capFL := muF * Nf
	var capRL := muR * Nr
	var cap := (capFL + capRL) if awd else (capFL if fwd_drive else capRL)
	var dem := absf(Fd) / maxf(cap, 1.0)
	_spin += (clampf((dem - 1.0) * 1.4, 0.0, 2.0) * gnd - _spin) * (1.0 - exp(-dt * 5.0))
	if absf(Fd) > cap:
		Fd = signf(Fd) * (cap * 0.92 + (absf(Fd) - cap) * 0.35)
	var FxF := Fd * 0.45 if awd else (Fd if fwd_drive else 0.0)
	var FxR := Fd * 0.55 if awd else (0.0 if fwd_drive else Fd)
	var Fa := 0.0

	# --- Freins et frein à main ---
	if brake > 0.0 and not air:
		var Ft := (capFL + capRL) * 0.6 * brake
		var Fm := m * 7.5 * brake
		var k := minf(1.0, spd * m / dt * 0.8 / (Ft + Fm))
		var Fb := -signf(vf) * Ft * k
		FxF += Fb * 0.6
		FxR += Fb * 0.4
		Fa = -signf(vf) * Fm * k
	var hbk := 1.0
	if hb:
		hbk = 0.3
		FxR += -signf(vf) * minf(capRL * 0.75, spd * m / dt * 0.4)

	# --- Résistance au roulement, air et frein moteur ---
	var crr := 0.016
	var Fo: float = -crr * N * clampf(vf / 0.6, -1.0, 1.0) - T["cd"] * vf * spd + Fa
	if act and drive < 0.05:
		Fo += -vf * m * 0.3 * gnd
	var lat: float = -vr * absf(vr) * T["cd"] * 2.0

	# --- Pneus : force latérale de chaque essieu ---
	var cdl := cos(dl)
	var sdl := sin(dl)
	var fwdF := fwd * cdl + right * sdl
	var latF := right * cdl - fwd * sdl
	var relF := pF - xf.origin - up * hc * ROLL_CENTRE
	var relR := pR - xf.origin - up * hc * ROLL_CENTRE
	var vF := v + w.cross(relF)
	var vR := v + w.cross(relR)
	var vlatF := vF.dot(latF)
	var vlonF := vF.dot(fwdF)
	var vrR := vR.dot(right)
	var capF := sqrt(maxf(0.0, capFL * capFL - FxF * FxF)) * 1.2
	var capR := sqrt(maxf(0.0, capRL * capRL - FxR * FxR)) * hbk * 1.2
	var FyF := clampf(-Nf * 13.0 * atan(vlatF / maxf(absf(vlonF), 3.0)), -capF, capF)
	var FyR := clampf(-Nr * 14.0 * atan(vrR / maxf(spd, 3.0)), -capR, capR)

	if Nf > 0.0:
		state.apply_force(fwdF * FxF + latF * FyF, relF)
	if Nr > 0.0:
		state.apply_force(fwd * FxR + right * FyR, relR)
	if not air:
		state.apply_central_force(fwd * Fo + right * lat)
	else:
		state.apply_central_force(fwd * (-T["cd"] * vf * spd))

	# --- Aides arcade du jeu web ---
	var yaw := w.dot(up)
	if act and not air and not hb and spd > 1.0:
		# Le lacet tend vers celui que donne le braquage.
		var mu := (muF + muR) * 0.5
		var wM := mu * G * 1.7 / maxf(spd, 2.5)
		var wK := clampf(-vf * tan(dl) / wb, -wM, wM)
		var er := absf(wK - yaw)
		var dyaw := (wK - yaw) * minf(1.0, dt * 6.0 * clampf(1.4 - er * 0.3, 0.25, 1.0) * (1.0 - _spin * 0.3))
		w += up * dyaw
		yaw += dyaw
	if not air and not hb:
		# Les pneus « mangent » une partie de la glisse latérale.
		var v2 := v.dot(right)
		var kk := (1.0 - exp(-dt * (4.5 if act else 2.5) * clampf(1.0 - _spin * 0.3, 0.4, 1.0))) * minf(1.0, gnd)
		v -= right * v2 * kk
	w -= up * yaw * (0.1 if air else 0.35) * dt
	if air and act:
		# En l'air : gaz = nez vers le bas, frein = nez vers le haut.
		w += right * (brk - thr) * 1.4 * dt

	# --- Commissaires : une voiture sur le toit ou le flanc est remise sur ses roues ---
	var spd_h := Vector2(v.x, v.z).length()
	if flipped and spd_h < 3.0 and w.length() < 1.5:
		_flip_t += dt
	elif up.y > 0.6:
		_flip_t = 0.0
	if _flip_t > 2.0:
		var axis := up.cross(Vector3.UP)
		if axis.length() < 0.01:
			axis = fwd
		state.apply_torque(axis.normalized() * m * G * (T["W"] * 0.5 + 0.3) * 1.7)
		state.apply_central_force(Vector3.UP * m * G * 0.3)
		w = w.limit_length(2.4)

	state.linear_velocity = v
	state.angular_velocity = w
	speed_kmh = vf * 3.6


func _process(delta: float) -> void:
	# Position et rotation des roues (visuel seulement).
	var wr: float = T["wr"]
	for wh in wheels:
		var pivot: Node3D = wh["pivot"]
		var y: float = -hc + RAY_UP - wh["dist"] + wr
		pivot.position = Vector3(wh["x"], y, wh["z"])
		pivot.rotation.y = -delta_steer if wh["front"] else 0.0
		wh["angle"] = wrapf(wh["angle"] - _vf / wr * delta, -PI, PI)
		(wh["spin"] as Node3D).rotation.x = wh["angle"]
