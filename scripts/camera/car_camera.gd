class_name CarCamera
extends Camera3D
## Caméra qui suit la voiture (updCam du jeu web, reference/web/index.html l. 2339-2353).
## 5 vues (touche C ou bouton CAM), enregistrées dans la sauvegarde (clé « cam ») :
## 0 poursuite, 1 proche, 2 aérienne éloignée, 3 cockpit (voiture vivante seulement, sans roulis), 4 dynamique (plus basse et
## plus proche, focale plus longue, regard loin devant ; ajoutée ensuite, d'où son numéro). Ordre du bouton : ORDER.
## Voiture HS ou fin du match : la caméra tourne lentement autour d'elle.
## Tour au doigt (TouchControls) : un doigt qui glisse hors des commandes fait tourner la caméra à 360° autour
## de la voiture (lacet) et la monte ou la baisse (élévation) ; elle reste là où on la laisse tant que la voiture
## ne roule pas, puis revient derrière elle. En vue cockpit, le même doigt tourne la tête du pilote à gauche et à
## droite (LOOK_MAX au plus) ; le regard revient vers l'avant dans les mêmes conditions.
## Secousses : chocs (shake_hit, appelé par car.gd et main.gd), roulage sur les jantes, Nawak.

const NAMES := ["Poursuite", "Proche", "Aérienne", "Cockpit", "Dynamique"]
const ORDER := [0, 4, 1, 2, 3]     # ordre du bouton (CAMO du jeu web)
const ORBIT_YAW := TAU           # lacet (rad) d'un glissement sur toute la largeur de l'écran : un tour
const ORBIT_PITCH := 2.0         # élévation (rad) d'un glissement sur toute la hauteur
const EL_MIN := -0.1             # élévation de la caméra au-dessus du point visé (rad) : au ras du sol...
const EL_MAX := 1.45             # ... et presque à la verticale
const LOOK_MAX := 1.4            # vue cockpit : tête tournée de 80° au plus de chaque côté (au-delà, la roue arrière est à nu)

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
var _ob := Vector2.ZERO       # tour au doigt autour de la voiture : lacet et élévation (rad), voir orbit_drag
var _ob_prev := Vector2.ZERO  # le même à l'image précédente (la caméra suit le doigt sans retard)
var _ob_down := false         # un doigt est posé : la caméra reste où il la met
var _el0 := 0.2               # élévation au repos de la vue (borne le tour vertical)
var _rev_t := 0.0             # marche arrière : temps de recul continu (s, 1 au plus)
var _rev_k := 0.0             # avancement du demi-tour (0 à 1)
var _rev_on := false
var _rev_s := 1.0             # côté du demi-tour
var _sv := 0.0                # vue dynamique : vitesse lissée (0 à 1)
var _fx := 0.0                # vue dynamique : champ ajouté par la vitesse (degrés)


func _ready() -> void:
	inst = self
	# La caméra bouge à chaque image (et non à chaque pas de physique) : pas d'interpolation pour elle.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	near = 0.1
	# Pacific Fury : le cap ferme la baie à 900 m ; volcan : le cratère est à 1 km, les dernières montagnes à 1,9 km
	far = 780.0 if arena and (arena.kind == Arena.STADE_XL or arena.kind == Arena.ALASKA) else 1600.0 if arena and arena.kind == Arena.COTE else 1500.0 if arena and arena.kind == Arena.BOIS else 2600.0 if arena and arena.kind == Arena.VOLCAN else 600.0
	fov = 60.0
	if not Main.no_save:
		SaveGame.load_game()
		mode = clampi(int((SaveGame.data["prefs"] as Dictionary).get("cam", 0)), 0, 4)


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
	mode = ORDER[(ORDER.find(mode) + 1) % ORDER.size()]
	if mode == 3 or mode == 0:     # entrée ou sortie du cockpit : regard et tour repartent de zéro
		_ob = Vector2.ZERO
		_ob_prev = Vector2.ZERO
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
	_ob = Vector2.ZERO
	_ob_prev = Vector2.ZERO


## Le doigt (déplacement frac, en part de l'écran : 1 = toute la largeur ou toute la hauteur) fait tourner la caméra
## autour de la voiture : glisser vers la droite amène la caméra du côté gauche de la voiture, vers le bas la monte
## (comme si le doigt tenait la voiture). Cockpit : la tête tourne du côté où va le doigt, sans lever ni baisser.
func orbit_drag(frac: Vector2) -> void:
	if _ck_on:
		_ob = Vector2(clampf(_ob.x - frac.x * ORBIT_YAW, -LOOK_MAX, LOOK_MAX), 0.0)
		return
	_ob.x = wrapf(_ob.x - frac.x * ORBIT_YAW, -PI, PI)
	_ob.y = clampf(_ob.y + frac.y * ORBIT_PITCH, EL_MIN - _el0, EL_MAX - _el0)


## Doigt posé ou levé : tant qu'il est posé, la caméra ne revient pas derrière la voiture.
func orbit_hold(on: bool) -> void:
	_ob_down = on


## Position de la caméra autour du point visé (centre c, hauteur hy) : à distance d et hauteur hg au repos,
## sur la sphère de même rayon une fois tournée de ob (lacet, élévation) ; hd = cap de référence.
## Marche arrière (voiture du joueur, vues de poursuite) : après 1 s de recul la caméra pivote d'un demi-tour en 0,9 s,
## du côté du braquage, pour montrer où va la voiture ; elle revient en 0,6 s dès que la voiture repart en avant.
## À l'arrêt elle ne bouge pas. Renvoie l'angle à ajouter au cap (rad). Même loi que camRev du jeu web.
func _rev(dt: float, h: float, off := false) -> float:
	if off or not target.is_player or not target.alive:
		_rev_t = 0.0
		_rev_k = 0.0
		_rev_on = false
		return 0.0
	var main := get_parent() as Main
	if main != null and main.state == Main.State.PLAY and not get_tree().paused:
		var lv := target.linear_velocity
		var v := lv.x * sin(h) + lv.z * cos(h)
		if v < -1.5:
			_rev_t = minf(1.0, _rev_t + dt)
		elif not _rev_on:
			_rev_t = 0.0      # recul continu : un arrêt remet le compte à zéro
		elif v > 0.8 or (target.in_thr > 0.3 and v > -0.5):
			_rev_t = maxf(0.0, _rev_t - dt * 4.0)
		if _rev_t >= 1.0 and not _rev_on:
			_rev_on = true
			if _rev_k == 0.0:
				_rev_s = -1.0 if target.in_steer < 0.0 else 1.0
		elif _rev_t <= 0.0:
			_rev_on = false
		_rev_k = minf(1.0, _rev_k + dt / 0.9) if _rev_on else maxf(0.0, _rev_k - dt / 0.6)
	return PI * _rev_k * _rev_k * (3.0 - 2.0 * _rev_k) * _rev_s


func _arm(c: Vector3, hy: float, d: float, hg: float, hd: float, ob: Vector2) -> Vector3:
	var dy := hg - hy
	var r := sqrt(d * d + dy * dy)
	var el := clampf(atan2(dy, d) + ob.y, EL_MIN, EL_MAX)
	var a := hd + ob.x
	return Vector3(c.x - sin(a) * r * cos(el), c.y + hy + r * sin(el), c.z - cos(a) * r * cos(el))


## Ramène la caméra vers la voiture le long de son bras tant qu'elle sort de l'arène (jamais plus près que dmin).
func _arm_in(c: Vector3, tp: Vector3, lim: float, dmin: float) -> Vector3:
	var lo := 0.0
	var hi := 1.0
	for i in 7:
		var m := (lo + hi) * 0.5
		var q := c.lerp(tp, m)
		if arena.psdf(q.x, q.z) > lim:
			hi = m
		else:
			lo = m
	var d := Vector2(tp.x - c.x, tp.z - c.z).length()
	var t := lo if d < 0.01 else maxf(lo, minf(1.0, dmin / d))
	return c.lerp(tp, t)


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

	# Doigt levé : le tour revient derrière la voiture (le regard vers l'avant) dès qu'elle roule ou que le joueur accélère.
	if not _ob_down and _ob != Vector2.ZERO:
		var sp := Vector2(target.linear_velocity.x, target.linear_velocity.z).length()
		if sp > 3.0 or (target.is_player and target.in_thr > 0.3):
			_ob -= _ob * (1.0 - exp(-dt * 2.2))
			if _ob.length() < 0.004:
				_ob = Vector2.ZERO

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
		_ob_prev = _ob
		_rev(0.0, h, true)      # cockpit : le pivot repart de zéro
		_cockpit(dt, tb, portrait)
		_ready_once = true
		return

	var dy := mode == 4                    # vue dynamique : une poursuite, avec ses propres cotes
	var vm := 0 if mode >= 3 else mode     # cockpit d'une voiture HS ou match fini : vue de poursuite
	fov = (84.0 if portrait else 72.0) if vm == 2 else (69.0 if portrait else 55.0) + _fx if dy else (74.0 if portrait else 60.0)
	var c := tb.origin
	var tp: Vector3
	var lp: Vector3
	var shift := Vector3.ZERO              # déplacement de la caméra voulu par le doigt depuis l'image précédente
	if ended or not target.alive:
		# Voiture HS ou fin du match : tour lent autour de la voiture, sans sortir de l'arène.
		_orb += dt * 0.3
		var hy := float(t["ride"]) + H * 0.6
		var hg := 3.2 + H
		var r := L + 5.5
		_el0 = atan2(hg - hy, r)
		tp = _arm(c, hy, r, hg, h + 2.4 + _orb, _ob)
		shift = tp - _arm(c, hy, r, hg, h + 2.4 + _orb, _ob_prev)
		lp = Vector3(c.x, c.y + hy, c.z)
		if arena:
			var s := arena.psdf(tp.x, tp.z)
			if s > -1.5:
				var n := arena.psdf_normal(tp.x, tp.z)
				tp.x -= n.x * (s + 1.5)
				tp.z -= n.y * (s + 1.5)
	else:
		_orb = 0.0
		var dist: float = [L * 1.05 + 5.2, L * 0.7 + 3.4, 17.0, 17.0][vm]
		var hg: float = [2.4 + H * 1.1, 1.7 + H * 0.7, 25.0, 25.0][vm]
		var lean := 0.0
		if dy:
			# Vue dynamique (mêmes cotes que le jeu web) : plus basse et plus proche, 55° de champ, regard 8 m devant à
			# 1,2 m ; à pleine vitesse le champ s'ouvre de 4° et la caméra recule de 3 % ; en glisse le regard penche de
			# 30 % vers la trajectoire.
			dist = L * 0.9 + 4.4
			hg = 2.0 + H * 0.85
			var lv := target.linear_velocity
			var sp := Vector2(lv.x, lv.z).length()
			_sv += (clampf(sp / 26.0, 0.0, 1.0) - _sv) * minf(1.0, dt * 2.5)
			_fx = 4.0 * _sv
			dist *= 1.0 + 0.03 * _sv
			if sp > 4.0 and lv.x * sin(h) + lv.z * cos(h) > 0.0:
				lean = angle_difference(h, atan2(lv.x, lv.z)) * 0.3 * clampf((sp - 4.0) / 6.0, 0.0, 1.0)
		else:
			_fx = 0.0
		if portrait:
			dist *= 1.3
			hg *= 1.25
		var hy := 0.0 if vm == 2 else 1.2 if dy else 0.9     # hauteur visée au-dessus de la voiture
		_el0 = atan2(hg - hy, dist)
		var fh := h + _rev(dt, h, vm == 2)
		tp = _arm(c, hy, dist, hg, fh, _ob)
		shift = tp - _arm(c, hy, dist, hg, fh, _ob_prev)
		# Au repos la caméra regarde 4 m devant la voiture ; pendant un tour, la voiture revient au milieu de l'écran.
		var la := 0.0 if vm == 2 else 8.0 if dy else 4.0
		la *= 1.0 - clampf(maxf(absf(_ob.x) / 0.6, absf(_ob.y) / 0.4), 0.0, 1.0)
		lp = Vector3(c.x + sin(fh + _ob.x + lean) * la, c.y + hy, c.z + cos(fh + _ob.x + lean) * la)
		if arena:
			# Reste dans l'arène (pendant un tour : le bras se raccourcit, sans passer dans la voiture).
			# City : la caméra reste dans la rue, à 1,8 m des façades (hors des stores), jamais dans un immeuble.
			# Volcan : à 1 m des parois du tunnel, libre au-dessus des glissières ailleurs.
			var lim := 2.5 if arena.blocks.is_empty() else lerpf(-1.0, 1.6, smoothstep(-54.0, -44.0, tp.x)) if arena.kind == Arena.VOLCAN else -1.8
			var s := arena.psdf(tp.x, tp.z)
			if s > lim:
				if _ob == Vector2.ZERO and _rev_k <= 0.0:      # pendant le pivot, le bras se raccourcit comme pendant un tour
					var n := arena.psdf_normal(tp.x, tp.z)
					tp.x -= n.x * (s - lim)
					tp.z -= n.y * (s - lim)
				else:
					tp = _arm_in(c, tp, lim, L * 0.5 + 2.2)
	if arena:
		tp.y = maxf(tp.y, arena.height_at(tp.x, tp.z) + (1.3 if _ob == Vector2.ZERO else 0.7))
		tp.y = _under_roof(tp, vm, 0.7)
	if not _ready_once:
		_pos = tp
		_look = lp
		_ready_once = true
	else:
		_pos += shift      # le doigt déplace la caméra tout de suite, en arc autour de la voiture
	_ob_prev = _ob
	# Lissage du jeu web : position au taux 5, visée 1,5 fois plus vite.
	var k := minf(1.0, 1.0 - exp(-dt * 5.0))
	_pos += (tp - _pos) * k
	_look += (lp - _look) * minf(1.0, k * 1.5)
	if arena and _ob != Vector2.ZERO:
		# Garde-fous du tour : ni sous le sol, ni loin hors de l'arène, même quand le doigt va plus vite que le lissage.
		_pos.y = maxf(_pos.y, arena.height_at(_pos.x, _pos.z) + 0.5)
		var lq := 4.0 if arena.blocks.is_empty() else -1.5
		for i in 2:     # deux fois : un coin de rue a deux façades
			var sq := arena.psdf(_pos.x, _pos.z)
			if sq > lq:
				var nq := arena.psdf_normal(_pos.x, _pos.z)
				_pos.x -= nq.x * (sq - lq)
				_pos.z -= nq.y * (sq - lq)
		# Voiture contre un mur : la caméra passe au-dessus d'elle, jamais dedans.
		var dh := Vector2(_pos.x - c.x, _pos.z - c.z).length()
		var dm := L * 0.5 + 1.2
		if dh < dm:
			_pos.y = maxf(_pos.y, c.y + 0.9 + sqrt(dm * dm - dh * dh))
	if arena:
		_pos.y = _under_roof(_pos, vm, 0.45)
	var sk := shake
	global_position = _pos + Vector3(randf_range(-sk, sk), randf_range(-sk, sk) * 0.6, randf_range(-sk, sk))
	shake *= exp(-dt * 7.0)
	if global_position.distance_to(_look) > 0.01:
		look_at(_look, Vector3.UP)


## Volcan : hauteur de la caméra placée en p, ramenée sous la voûte du tunnel (marge m). La vue aérienne reste au-dessus : le
## massif s'efface (VolcanDecor).
func _under_roof(p: Vector3, vm: int, m: float) -> float:
	if arena.kind != Arena.VOLCAN or vm == 2:
		return p.y
	return minf(p.y, arena.height_at(p.x, p.z) + VolcanData.roof(p.x, p.z) - m)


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
## 6 cm au plus), sursaute aux chocs (shake), regarde un peu vers l'intérieur des virages et tourne à gauche ou à
## droite avec le doigt (_ob.x).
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
	fw = fw.rotated(up, _yaw + _ob.x)
	var look := eye + fw * 12.0 - up * 0.3
	global_position = eye
	look_at(look, up)
	_pos = eye
	_look = look
	shake *= exp(-dt * 7.0)
