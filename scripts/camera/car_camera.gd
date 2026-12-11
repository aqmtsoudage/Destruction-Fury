class_name CarCamera
extends Camera3D
## Caméra qui suit la voiture (updCam du jeu web, reference/web/index.html l. 2339-2353).
## 4 vues (touche C ou bouton CAM), enregistrées dans la sauvegarde (clé « cam ») :
## 0 poursuite, 1 proche, 2 aérienne éloignée, 3 cockpit (voiture vivante seulement, sans roulis).
## Voiture HS ou fin du match : la caméra tourne lentement autour d'elle.
## Secousses : chocs (shake_hit, appelé par car.gd et main.gd), roulage sur les jantes, Nawak.

const NAMES := ["Poursuite", "Proche", "Aérienne", "Cockpit"]

## Caméra du match en cours (pour les secousses déclenchées par les voitures).
static var inst: CarCamera

var target: Car
var arena: Arena
var mode := 0
var shake := 0.0          # amplitude de la secousse (m), retombe en e^(-7t)
var _pos := Vector3.ZERO
var _look := Vector3.ZERO
var _orb := 0.0
var _ready_once := false
var _ck_on := false
var _head := Vector3.ZERO     # tête du pilote : décalage (repère de la voiture) et vitesse
var _head_v := Vector3.ZERO
var _yaw := 0.0               # regard tourné vers l'intérieur du virage (rad)
var _kick := Vector3.ZERO
var _sk_prev := 0.0


func _ready() -> void:
	inst = self
	# La caméra bouge à chaque image (et non à chaque pas de physique) : pas d'interpolation pour elle.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	near = 0.1
	far = 780.0 if arena and arena.kind == Arena.STADE_XL else 600.0
	fov = 60.0
	if not Main.no_save:
		SaveGame.load_game()
		mode = clampi(int((SaveGame.data["prefs"] as Dictionary).get("cam", 0)), 0, 3)


func _exit_tree() -> void:
	if inst == self:
		inst = null


## Secousse si a ou b est la voiture suivie (s = 0 : rien). Comme le jeu web, la nouvelle
## secousse remplace l'ancienne.
static func shake_hit(a: Car, b: Car, s: float) -> void:
	if s <= 0.0 or inst == null or not is_instance_valid(inst) or inst.target == null:
		return
	if inst.target == a or inst.target == b:
		inst.shake = s


func next_mode() -> void:
	mode = (mode + 1) % 4
	if not Main.no_save:
		SaveGame.set_pref("cam", mode)
	if target:
		target.set_interior_visible(mode == 3)
	_ck_on = mode == 3
	Diag.note("vue %d" % mode)


## Change de voiture suivie (mode spectateur).
func set_target(c: Car) -> void:
	if target == c:
		return
	if target:
		target.set_interior_visible(false)
	target = c
	if target:
		target.set_interior_visible(mode == 3)
	_ck_on = mode == 3
	_head = Vector3.ZERO
	_head_v = Vector3.ZERO


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("camera"):
		next_mode()


func _process(dt: float) -> void:
	if not target:
		return
	if not _ready_once:
		target.set_interior_visible(mode == 3)
		_ck_on = mode == 3
	var main := get_parent() as Main
	var ended := main != null and main.state == Main.State.END
	var tb := target.get_global_transform_interpolated()
	var b := tb.basis
	# Cap de la voiture (h du jeu web), même si elle pointe vers le ciel ou le sol.
	var hv := Vector2(b.z.x, b.z.z) - Vector2(b.y.x, b.y.z) * b.z.y
	var h := atan2(hv.x, hv.y)
	var vr := get_viewport().get_visible_rect().size
	var portrait := vr.y > vr.x
	var t: Dictionary = VehicleTypes.TYPES[target.type_id]
	var L: float = t["L"]
	var H: float = t["H"]
	_rims_shake()

	# Cockpit : voiture vivante seulement. Tête du pilote dans l'habitacle (car_cockpit.gd).
	var ck := mode == 3 and target.alive and not ended
	if ck != _ck_on:
		_ck_on = ck
		target.set_interior_visible(ck)
		near = 0.07 if ck else 0.1
	if ck and near != 0.07:
		near = 0.07
	elif not ck and near != 0.1:
		near = 0.1
	if ck:
		_cockpit(dt, tb, portrait)
		_ready_once = true
		return

	fov = (84.0 if portrait else 72.0) if mode == 2 else (74.0 if portrait else 60.0)
	var c := tb.origin
	var tp: Vector3
	var lp: Vector3
	if ended or not target.alive:
		# Voiture HS ou fin du match : tour lent autour de la voiture, sans sortir de l'arène.
		_orb += dt * 0.3
		var hh := h + 2.4 + _orb
		var r := L + 5.5
		tp = Vector3(c.x - sin(hh) * r, c.y + 3.2 + H, c.z - cos(hh) * r)
		lp = Vector3(c.x, c.y + float(t["ride"]) + H * 0.6, c.z)
		if arena:
			var s := arena.sdf(tp.x, tp.z)
			if s > -1.5:
				var n := arena.sdf_normal(tp.x, tp.z)
				tp.x -= n.x * (s + 1.5)
				tp.z -= n.y * (s + 1.5)
	else:
		_orb = 0.0
		var dist: float = [L * 1.05 + 5.2, L * 0.7 + 3.4, 17.0, 17.0][mode]
		var hg: float = [2.4 + H * 1.1, 1.7 + H * 0.7, 25.0, 25.0][mode]
		if portrait:
			dist *= 1.3
			hg *= 1.25
		tp = Vector3(c.x - sin(h) * dist, c.y + hg, c.z - cos(h) * dist)
		var la := 0.0 if mode == 2 else 4.0
		lp = Vector3(c.x + sin(h) * la, c.y + (0.0 if mode == 2 else 0.9), c.z + cos(h) * la)
		if arena:
			# Reste dans l'arène.
			var s := arena.sdf(tp.x, tp.z)
			if s > 2.5:
				var n := arena.sdf_normal(tp.x, tp.z)
				tp.x -= n.x * (s - 2.5)
				tp.z -= n.y * (s - 2.5)
	if arena:
		tp.y = maxf(tp.y, arena.height_at(tp.x, tp.z) + 1.3)
	if not _ready_once:
		_pos = tp
		_look = lp
		_ready_once = true
	# Lissage du jeu web : position au taux 5, visée 1,5 fois plus vite.
	var k := minf(1.0, 1.0 - exp(-dt * 5.0))
	_pos += (tp - _pos) * k
	_look += (lp - _look) * minf(1.0, k * 1.5)
	var sk := shake
	global_position = _pos + Vector3(randf_range(-sk, sk), randf_range(-sk, sk) * 0.6, randf_range(-sk, sk))
	shake *= exp(-dt * 7.0)
	if global_position.distance_to(_look) > 0.01:
		look_at(_look, Vector3.UP)


## Petite secousse quand la voiture suivie roule sur une jante (pneu arraché), au sol et à plus de 3 m/s.
func _rims_shake() -> void:
	var tf: Variant = target.get("tf")
	var lost: Variant = target.get("lost")
	var gnd: Variant = target.get("gnd")
	if not (tf is Array and lost is Array and gnd is float) or gnd < 0.05:
		return
	var spd := Vector2(target.linear_velocity.x, target.linear_velocity.z).length()
	if spd <= 3.0:
		return
	for k in 4:
		if int(tf[k]) == 2 and not bool(lost[k]):
			shake = maxf(shake, minf(0.06, spd * 0.003))
			return


## Vue cockpit : l'œil du pilote suit la caisse suspendue (tangage, roulis, rebonds de
## Car._body_vis). Pour le confort, la tête garde l'horizon à moitié droit (70 % du roulis et
## 30 % du tangage compensés) ; elle part doucement à l'opposé des accélérations (ressort amorti,
## 6 cm au plus), sursaute aux chocs (shake) et regarde un peu vers l'intérieur des virages.
func _cockpit(dt: float, tb: Transform3D, portrait: bool) -> void:
	fov = 88.0 if portrait else 68.0
	var mt := tb * target.model.transform if target.model else tb
	var b := mt.basis.orthonormalized()
	var d := minf(dt, 0.05)
	# Accélérations filtrées de la caisse (m/s²) : avant (_ax_l) et vers la gauche (_ay_x).
	var tg := Vector3(-target._ay_x * 0.0045, -absf(target._ax_l) * 0.0008, -target._ax_l * 0.0035)
	if shake > _sk_prev + 0.005:
		_kick = Vector3(randf_range(-1.0, 1.0), randf_range(-0.6, 0.6), randf_range(-1.0, 1.0)) * shake * 0.35
	_sk_prev = shake
	tg += _kick
	_kick *= exp(-d * 18.0)
	_head_v += ((tg - _head) * 110.0 - _head_v * 17.0) * d
	_head += _head_v * d
	_head = _head.limit_length(0.06)
	# Regard vers l'intérieur du virage : vitesse de lacet et braquage, au-delà de 2 m/s.
	var vz := absf(target.speed)
	var yr := target.angular_velocity.dot(b.y)
	var yt := clampf(yr * 0.1 + target.steer * 0.06, -0.16, 0.16) * clampf((vz - 2.0) / 6.0, 0.0, 1.0)
	_yaw += (yt - _yaw) * minf(1.0, d * 3.0)
	var eye := mt * (target.eye_position() + _head)
	# Axes de la tête : ceux de la caisse, ramenés vers l'horizontale.
	var fw := b.z
	var up := b.y
	if up.y > 0.3:
		var flat := Vector3(fw.x, 0.0, fw.z)
		if flat.length() > 0.2:
			fw = fw.lerp(flat.normalized(), 0.3).normalized()
		up = up.lerp(Vector3.UP, 0.7).normalized()
	fw = fw.rotated(up, _yaw)
	var look := eye + fw * 12.0 - up * 0.3
	global_position = eye
	look_at(look, up)
	_pos = eye
	_look = look
	shake *= exp(-dt * 7.0)
