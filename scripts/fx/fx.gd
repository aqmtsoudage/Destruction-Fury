class_name Fx
extends Node3D
## Effets visuels partagés par toutes les voitures (étape 3) :
## - particules : feu, fumée, étincelles, feux d'artifice, boue et confettis (PSY du jeu web) ;
## - débris : pièces arrachées qui volent, rebondissent et restent au sol (addDebris / updDebris) ;
## - deux lumières orangées posées sur les épaves en feu les plus proches de la caméra (FLP) ;
## - deux autres (HQ) pour les éclairs d'explosion, les feux moteur, les jets de flammes et le
##   lance-flammes (FPL, fireLights du jeu web) ;
## - gerbes d'étincelles et éclats de tôle des chocs (impactFx).
## Un seul nœud Fx par match, accessible par Fx.inst.
##
## Pour les autres scripts : Fx.inst.flash_light(pos, puissance, durée) pour un éclair qui
## décroît (explosion : 9 pendant 0,45 s), Fx.inst.fire_light(pos, puissance) à chaque image
## pour un feu qui scintille (jet de flammes : 2,2).

const MAX_DEBRIS := 80
const SOFT_DEBRIS := 40       # au-delà, les plus anciennes pièces posées s'enfoncent sans attendre
const SEEN: Array[float] = [80.0, 120.0, 200.0, 300.0]   # par niveau : distance de vue d'un détail de pièce tombée, en fois sa taille
const SHAPE_US := 1000      # temps par image (µs) pour relever la forme des pièces qui viennent de partir
const DEBRIS_SINK := 1.5    # s pour qu'une pièce arrachée s'enfonce, en fin de vie
const G := 9.81

static var inst: Fx

var arena: Arena
var fire: ParticlePool
var smoke: ParticlePool
var powder: ParticlePool     # Alaska, High et xHigh sur ordinateur
var spark: ParticlePool
var fw: ParticlePool       # feux d'artifice et jets de flammes (additif)
var mud: ParticlePool      # boue, paille, éclats (texChunk)
var conf: ParticlePool     # confettis (texChunk, freinage fort)
## Épaves en feu, remplies à chaque image (_process) par CarDamage : [{pos, power}].
var burning: Array[Dictionary] = []

var _debris: Array[Dictionary] = []
var _lights: Array[OmniLight3D] = []
var _fpl: Array[OmniLight3D] = []
var _fls: Array[Dictionary] = []      # éclairs en cours : {pos, i, t, t0}
var _fires: Array[Dictionary] = []    # feux de l'image : {pos, i}
var _hq := false
var _weather: Weather


func _init(p_arena: Arena) -> void:
	name = "Fx"
	arena = p_arena
	inst = self
	# Après les voitures : les feux de l'image sont déjà inscrits quand on place les lumières.
	process_priority = 10
	var tex: Texture2D = preload("res://assets/textures/fx.png")
	# Tailles du jeu web (PSY) ; HQ = réglage Matériaux High ou xHigh.
	var hq := Quality.hq()
	_hq = hq
	fire = ParticlePool.new(2200 if hq else 1400, preload("res://shaders/fx_fire.gdshader"), 1.2, tex)
	smoke = ParticlePool.new(1100 if hq else 700, preload("res://shaders/fx_smoke.gdshader"), 0.9, tex)
	if arena.kind == Arena.ALASKA and hq and not Quality._phone() and not Phone.app():
		powder = ParticlePool.new(256, preload("res://shaders/alaska_powder.gdshader"), 2.5)
		powder.arena = arena
		add_child(powder)
		powder.sorting_offset = -1.0
	spark = ParticlePool.new(360, preload("res://shaders/fx_spark.gdshader"), 0.4)
	fw = ParticlePool.new(2600, preload("res://shaders/fx_spark.gdshader"), 0.55)
	var chunk: Shader = preload("res://shaders/fx_chunk.gdshader")
	mud = ParticlePool.new(900, chunk, 0.25)
	conf = ParticlePool.new(1300, chunk, 1.6)
	for p in [smoke, mud, conf, fire, spark, fw]:
		(p as ParticlePool).arena = arena
		add_child(p)
	# La fumée (mélange) est dessinée avant le feu (additif).
	smoke.sorting_offset = -1.0
	mud.sorting_offset = -1.0
	conf.sorting_offset = -1.0
	# Couleurs des PointLight du jeu web (hex three.js r128 = linéaire) ; la décroissance
	# (1 - d/16)² de three.js est approchée par une atténuation 0,5 de Godot.
	for i in 4:
		var l := OmniLight3D.new()
		l.light_color = Weather.lin(0xff7a2a if i < 2 else 0xff8a2a)
		l.omni_range = 16.0
		l.omni_attenuation = 0.5
		l.light_energy = 0.0
		l.shadow_enabled = false
		l.visible = false
		add_child(l)
		if i < 2:
			_lights.append(l)
		else:
			_fpl.append(l)


func _exit_tree() -> void:
	if inst == self:
		inst = null


func _process(dt: float) -> void:
	fire.update(dt)
	smoke.update(dt)
	if powder:
		powder.update(dt)
	spark.update(dt)
	fw.update(dt)
	mud.update(dt)
	conf.update(dt)
	_update_debris(dt)
	_update_lights()
	_update_fpl(dt)
	burning.clear()
	_fires.clear()


# ---------------------------------------------------------------- débris

## Détache un nœud de la voiture et le laisse tomber (r = rayon d'une roue, pour rebondir au sol).
## kick : vitesse de départ (monde) d'une pièce arrachée par un choc ; sans elle, vitesse du jeu web.
## dmg : dégâts de la voiture ; la pièce garde la forme qu'elle avait en partant et se pose à plat (DebrisShape).
func add_debris(node: Node3D, r: float, car_vel: Vector3, wheel := false, kick := Vector3.ZERO, dmg: CarDamage = null) -> void:
	var shape: DebrisShape = null
	if not wheel and dmg:
		shape = DebrisShape.new(node, dmg, dmg.freeze(node))
	var xf := node.global_transform
	node.get_parent().remove_child(node)
	add_child(node)
	node.global_transform = xf
	# Ombre seulement pour les grosses pièces (panneaux, roues, pare-chocs) : une ombre = un appel de dessin de plus.
	var sh := GeometryInstance3D.SHADOW_CASTING_SETTING_ON if (wheel or r >= 0.2) else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for q in node.find_children("*", "GeometryInstance3D", true, false):
		var mi := q as GeometryInstance3D
		var sz := mi.get_aabb().get_longest_axis_size()
		mi.cast_shadow = sh if sz > 0.2 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Détail (vis, feu, support) : de loin, il ne vaut pas un dessin.
		if sz < 0.4:
			mi.visibility_range_end = maxf(8.0, sz * SEEN[Quality.level()])
	if node is GeometryInstance3D:
		(node as GeometryInstance3D).cast_shadow = sh
	if kick == Vector3.ZERO:
		kick = Vector3(car_vel.x * 0.7 + randf_range(-2.5, 2.5), randf_range(2.0, 4.5), car_vel.z * 0.7 + randf_range(-2.5, 2.5))
	throw(node, r, kick, wheel)
	if shape:
		_debris[-1]["s"] = shape


## Lance un nœud déjà placé dans Fx avec la vitesse vel (addDebris du jeu web) : plus il part vite,
## plus il tournoie.
func throw(node: Node3D, r: float, vel: Vector3, wheel := false) -> void:
	var av := Vector3.ZERO if wheel else Vector3(randf_range(-7.0, 7.0), randf_range(-4.0, 4.0), randf_range(-7.0, 7.0)) * clampf(vel.length() / 7.0, 0.8, 1.8)
	_debris.append({"o": node, "r": r, "v": vel, "av": av, "wheel": wheel, "rest": false})
	# Chaque morceau est un appel de dessin de plus : le curseur Particules limite leur nombre.
	if _debris.size() > maxi(48, roundi(MAX_DEBRIS * Quality.particles)):
		var d: Dictionary = _debris.pop_front()
		(d["o"] as Node3D).queue_free()


# ---------------------------------------------------------------- chocs

## Choc d'intensité I (m/s) au point pos (impactFx du jeu web) : gerbe d'étincelles au ras du
## sol (36 au plus) et, au-delà de 4, éclats de tôle (8 au plus) : des particules, pas des débris.
func impact(pos: Vector3, I: float) -> void:
	var gy := arena.height_at(pos.x, pos.z)
	if pos.y - gy > 2.5:
		gy = pos.y - 0.6              # choc en l'air ou sur un pont
	var n := mini(36, int(I * 2.6))
	for i in n:
		var a := randf() * TAU
		var s := randf_range(2.0, 7.0) * (0.5 + I / 15.0)
		spark.emit(Vector3(pos.x, gy + randf_range(0.3, 0.9), pos.z), Vector3(cos(a) * s, randf_range(1.5, 5.0), sin(a) * s),
			randf_range(0.25, 0.55), randf_range(0.06, 0.13), -0.04, Color(1.0, randf_range(0.55, 0.85), randf_range(0.15, 0.35), 1.0), 9.8)
	if I <= 4.0:
		return
	for i in mini(8, int(I / 2.5)):
		var a := randf() * TAU
		var s := randf_range(2.0, 6.0)
		var k := randf_range(0.7, 1.2)
		mud.emit(Vector3(pos.x + randf_range(-0.4, 0.4), gy + 0.7, pos.z + randf_range(-0.4, 0.4)), Vector3(cos(a) * s, randf_range(2.0, 5.0), sin(a) * s),
			randf_range(1.6, 3.0), randf_range(0.07, 0.15), 0.0, Color(0.07 * k, 0.065 * k, 0.06 * k, 1.0), 9.8)


## Éclats de verre ou de plastique (phares, feux, vitres) : n petits morceaux de taille sz (m) qui
## jaillissent autour de pos, retombent et restent un instant au sol ; quelques-uns brillent.
func shards(pos: Vector3, vel: Vector3, n: int, col: Color, sz := 0.03) -> void:
	for i in n:
		var a := randf() * TAU
		var s := randf_range(0.8, 3.2)
		var c := col * randf_range(0.8, 1.1)
		c.a = col.a
		mud.emit(pos + Vector3(randf_range(-0.08, 0.08), randf_range(-0.05, 0.05), randf_range(-0.08, 0.08)),
			vel + Vector3(cos(a) * s, randf_range(0.6, 3.0), sin(a) * s),
			randf_range(1.2, 2.4), sz * randf_range(0.6, 1.5), 0.0, c, 9.8)
		if i % 3 == 0:
			spark.emit(pos, vel + Vector3(cos(a) * s, randf_range(0.5, 2.5), sin(a) * s),
				randf_range(0.25, 0.5), randf_range(0.03, 0.05), 0.0, Color(0.9, 0.95, 1.0, 1.0), 9.8)


## Ampoule qui claque quand un phare allumé est arraché : gerbe blanche très brève, petit éclair (HQ).
func bulb_pop(pos: Vector3) -> void:
	for i in 7:
		var a := randf() * TAU
		var s := randf_range(1.0, 3.5)
		spark.emit(pos, Vector3(cos(a) * s, randf_range(0.3, 2.0), sin(a) * s),
			randf_range(0.08, 0.2), randf_range(0.04, 0.07), 0.0, Color(1.0, 0.95, 0.8, 1.0), 4.0)
	flash_light(pos, 2.5, 0.12)


## Pièce arrachée en pos : gerbe d'étincelles dans la direction out (horizontale, unitaire) et éclats
## de tôle de la couleur col ; k (0 à 1,5) : violence de l'arrachement.
func tear(pos: Vector3, out: Vector3, k: float, col: Color) -> void:
	for i in 4 + int(k * 9.0):
		var a := randf() * TAU
		var s := randf_range(1.5, 4.5) * (0.6 + 0.6 * k)
		spark.emit(pos + Vector3(randf_range(-0.1, 0.1), randf_range(-0.1, 0.1), randf_range(-0.1, 0.1)),
			out * s * 0.7 + Vector3(cos(a) * s * 0.5, randf_range(0.4, 3.5), sin(a) * s * 0.5),
			randf_range(0.2, 0.5), randf_range(0.04, 0.1), 0.0, Color(1.0, randf_range(0.55, 0.85), randf_range(0.2, 0.4), 1.0), 9.8)
	for i in 2 + int(k * 3.0):
		var a := randf() * TAU
		var s := randf_range(1.0, 3.5) * (0.6 + 0.6 * k)
		mud.emit(pos, out * s * 0.6 + Vector3(cos(a) * s * 0.5, randf_range(0.6, 3.0), sin(a) * s * 0.5),
			randf_range(0.9, 1.7), randf_range(0.05, 0.11), 0.0, col * randf_range(0.7, 1.05), 9.8)


## Pneu qui éclate (lambeaux de caoutchouc et fumée) ; big : il se déchire et quitte la jante,
## avec quelques lambeaux plus grands.
func rubber(pos: Vector3, vel: Vector3, big: bool) -> void:
	for i in (16 if big else 9):
		var a := randf() * TAU
		var s := randf_range(1.5, 5.0)
		mud.emit(pos + Vector3(randf_range(-0.2, 0.2), randf_range(-0.2, 0.2), randf_range(-0.2, 0.2)),
			vel * 0.7 + Vector3(cos(a) * s, randf_range(1.0, 4.0), sin(a) * s),
			randf_range(1.4, 2.6), randf_range(0.05, 0.12), 0.0, Color(0.03, 0.03, 0.03, 1.0), 9.8)
	for i in 6:
		smoke.emit(pos, Vector3(randf_range(-1.0, 1.0), randf_range(0.5, 1.5), randf_range(-1.0, 1.0)),
			randf_range(0.5, 0.9), 0.35, 1.2, Color(0.75, 0.75, 0.75, 0.3), -0.2)
	for i in 4 if big else 0:
		var a := randf() * TAU
		var s := randf_range(2.0, 5.0)
		mud.emit(pos + Vector3(randf_range(-0.2, 0.2), 0.0, randf_range(-0.2, 0.2)), vel * 0.7 + Vector3(cos(a) * s, randf_range(2.0, 4.0), sin(a) * s),
			randf_range(2.0, 3.4), randf_range(0.13, 0.22), 0.0, Color(0.025, 0.025, 0.025, 1.0), 9.8)


## Étincelles d'un coin qui frotte contre le mur (walls du jeu web) ; t = direction du
## frottement (horizontale), vt = vitesse de glissement (m/s).
func scrape(pos: Vector3, t: Vector3, vt: float, low := false) -> void:
	spark.emit(Vector3(pos.x, arena.height_at(pos.x, pos.z) + (randf_range(0.02, 0.12) if low else randf_range(0.2, 0.7)), pos.z),
		Vector3(t.x * vt * 0.4 + randf_range(-1.0, 1.0), randf_range(1.0, 3.0), t.z * vt * 0.4 + randf_range(-1.0, 1.0)),
		randf_range(0.2, 0.45), randf_range(0.05, 0.1), 0.0, Color(1.0, 0.7, 0.3, 1.0), 9.8)


## Nuages (Weather.c) : le jeu web s'en sert comme vent pour la fumée des épaves.
func wind() -> float:
	if _weather == null:
		for n in get_parent().get_children():
			if n is Weather:
				_weather = n
				break
	return _weather.c if _weather else 0.0


## Retire les débris dont la place répond à la question posée (volcan : tombés dans la lave).
func drop_debris(gone: Callable) -> void:
	for d in _debris.duplicate():
		var o: Node3D = d["o"]
		if gone.call(o.global_position):
			_debris.erase(d)
			o.queue_free()


func _update_debris(dt: float) -> void:
	var life := Quality.debris_life
	var end := Time.get_ticks_usec() + SHAPE_US
	var extra := _debris.size() - SOFT_DEBRIS if life > 0.0 else 0      # « Toujours » : gardées
	for d in _debris:
		if extra <= 0:
			break
		if d["rest"]:
			d["old"] = true
			extra -= 1
	for i in range(_debris.size() - 1, -1, -1):
		var d := _debris[i]
		if d["rest"]:
			# Fin de vie (réglage « Pièces au sol ») : la pièce s'enfonce de toute sa hauteur, puis elle est retirée.
			if life > 0.0 and dt > 0.0:
				d["t"] = float(d.get("t", 0.0)) + dt
				if (d.has("old") or float(d["t"]) > life) and _sink(d, dt):
					_debris.remove_at(i)
			continue
		if d.has("s"):
			var sh: DebrisShape = d["s"]
			if not sh.ready:
				sh.work(end)
				if sh.ready:
					end = 0                       # une forme finie par image
			_fall(d, sh, dt)
			continue
		var o: Node3D = d["o"]
		var v: Vector3 = d["v"]
		var r: float = d["r"]
		v.y -= G * dt
		var p := o.global_position + v * dt
		var wheel: bool = d["wheel"]
		if wheel:
			# Roue qui roule : elle tourne autour de son axe (X local).
			o.rotate_object_local(Vector3.RIGHT, Vector2(v.x, v.z).length() / maxf(r, 0.05) * dt)
		else:
			var av: Vector3 = d["av"]
			o.rotate_object_local(Vector3.RIGHT, av.x * dt)
			o.rotate_object_local(Vector3.UP, av.y * dt)
			o.rotate_object_local(Vector3.BACK, av.z * dt)
		var gy := arena.height_at(p.x, p.z) + r
		if p.y < gy:
			p.y = gy
			v.y = -v.y * 0.3 if v.y < -1.5 else 0.0
			var fr := 0.99 if wheel else 0.8
			v.x *= fr
			v.z *= fr
			d["av"] = (d["av"] as Vector3) * 0.7
			if Vector2(v.x, v.z).length() < 0.3 and v.y == 0.0:
				d["rest"] = true
				if wheel:
					# Roue couchée à plat.
					var yaw := o.global_rotation.y
					o.global_basis = Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI * 0.5)
					p.y = arena.height_at(p.x, p.z) + 0.2
		# Mur d'enceinte.
		var s := arena.sdf(p.x, p.z)
		if s > -0.5:
			var nn := arena.sdf_normal(p.x, p.z)
			p.x -= nn.x * (s + 0.5)
			p.z -= nn.y * (s + 0.5)
			var vn := v.x * nn.x + v.z * nn.y
			if vn > 0.0:
				v.x -= 1.5 * vn * nn.x
				v.z -= 1.5 * vn * nn.y
		d["v"] = v
		o.global_position = p


## Un pas d'une pièce arrachée de forme sh (dbStep du jeu web) : elle tourne autour de son centre, touche le sol par ses points
## extrêmes, glisse, bascule vers sa face stable la plus proche et se pose à plat, dans la pente.
func _fall(d: Dictionary, sh: DebrisShape, dt: float) -> void:
	if dt <= 0.0:
		return
	var o: Node3D = d["o"]
	var v: Vector3 = d["v"]
	var av: Vector3 = d["av"]
	var sc := o.scale
	var b := o.global_basis.orthonormalized()
	v.y -= G * dt
	var c := o.global_position + b * sh.c + v * dt
	b = b * Basis(Vector3.RIGHT, av.x * dt) * Basis(Vector3.UP, av.y * dt) * Basis(Vector3.BACK, av.z * dt)
	var y0 := arena.height_at(c.x, c.z)
	if c.y - y0 < sh.rad * 1.3 + 0.2:
		var e := clampf(sh.rad * 0.7, 0.25, 1.0)
		var gx := (arena.height_at(c.x + e, c.z) - arena.height_at(c.x - e, c.z)) / (2.0 * e)
		var gz := (arena.height_at(c.x, c.z + e) - arena.height_at(c.x, c.z - e)) / (2.0 * e)
		if gx * gx + gz * gz > 0.64:
			gx = 0.0
			gz = 0.0
		var k := 1.0 / Vector3(gx, 1.0, gz).length()
		var down := Vector3(gx * k, -k, gz * k)
		var u := b.transposed() * down
		var h := sh.low(u) / k
		if c.y < y0 + h + (0.15 if d.get("g", false) else 0.0):
			var hit := v.y < -1.5
			var sp := Vector2(v.x, v.z).length()
			if hit or sh.face == Vector3.ZERO:
				sh.choose(u)
			d["g"] = not hit
			# Tôle qui racle : étincelles.
			if sh.rad > 0.35 and (sp - v.y > 4.0 if hit else (sp > 3.0 and randf() < dt * 14.0)):
				for i in 4 if hit else 1:
					spark.emit(Vector3(c.x + randf_range(-0.2, 0.2), y0 + 0.05, c.z + randf_range(-0.2, 0.2)),
						Vector3(v.x * 0.5 + randf_range(-1.5, 1.5), randf_range(0.5, 2.5), v.z * 0.5 + randf_range(-1.5, 1.5)),
						randf_range(0.15, 0.4), randf_range(0.04, 0.08), 0.0, Color(1.0, randf_range(0.55, 0.85), randf_range(0.2, 0.4), 1.0), 9.8)
			v.y = -v.y * 0.3 if hit else 0.0
			var fr := maxf(0.0, 1.0 - (5.5 / maxf(sp, 0.01) + 1.2) * dt)
			v.x *= fr
			v.z *= fr
			sp *= fr
			av *= exp(-20.0 * dt)
			var w := b * sh.face
			var a := acos(clampf(w.dot(down), -1.0, 1.0))
			if a > 1e-4:
				var ax := w.cross(down)
				ax = ax.normalized() if ax.length_squared() > 1e-8 else b.x
				b = Basis(ax, minf(a, dt * sqrt(9.8 / sh.rad) * 1.3 * (1.2 - 0.95 * sin(minf(a, PI / 2.0))))) * b
			h = sh.low(b.transposed() * down) / k
			c.y = y0 + h if d["g"] else maxf(c.y, y0 + h)
			if d["g"] and sp < 0.3 and a < 0.02 and sh.ready:
				d["rest"] = true
				# Sol bosselé : posée sur le plus haut de ses points d'appui.
				var up := -0.5
				var top := -1e9
				for q in sh.pts:
					var g := b * q
					up = maxf(up, minf(0.25, arena.height_at(c.x + g.x, c.z + g.z) - c.y - g.y))
					top = maxf(top, g.y)
				c.y += up
				d["top"] = c.y + top + 0.2      # marge : un pli entre deux points relevés peut dépasser
				d.erase("s")
		else:
			d["g"] = false
	# Mur d'enceinte.
	var s := arena.sdf(c.x, c.z)
	if s > -0.5:
		var nn := arena.sdf_normal(c.x, c.z)
		c.x -= nn.x * (s + 0.5)
		c.z -= nn.y * (s + 0.5)
		var vn := v.x * nn.x + v.z * nn.y
		if vn > 0.0:
			v.x -= 1.5 * vn * nn.x
			v.z -= 1.5 * vn * nn.y
	d["v"] = v
	d["av"] = av
	o.global_transform = Transform3D(b.orthonormalized().scaled_local(sc), c - b * sh.c)


## Enfonce la pièce d dans le sol en DEBRIS_SINK s ; vrai quand elle est retirée.
func _sink(d: Dictionary, dt: float) -> bool:
	var o: Node3D = d["o"]
	if not d.has("sink"):
		var top := o.global_position.y
		if d.has("top"):
			top = d["top"]
		for n: Node in ([] if d.has("top") else [o] + o.find_children("*", "VisualInstance3D", true, false)):
			var v := n as VisualInstance3D
			if v:
				top = maxf(top, (v.global_transform * v.get_aabb()).end.y)
		d["sink"] = 0.0
		d["h"] = clampf(top - arena.height_at(o.global_position.x, o.global_position.z) + 0.05, 0.1, 2.5)
	var k := minf(1.0, float(d["sink"]) + dt / DEBRIS_SINK)
	if k >= 1.0:
		o.queue_free()
		return true
	o.global_position.y -= (k - float(d["sink"])) * float(d["h"])
	d["sink"] = k
	return false


# ---------------------------------------------------------------- lumières des feux

## Éclair qui décroît en dur secondes (explosion : 9 pendant 0,45 s). HQ seulement, comme le jeu web.
func flash_light(pos: Vector3, power: float, dur: float) -> void:
	if _hq and dur > 0.0:
		_fls.append({"pos": pos, "i": power, "t": dur, "t0": dur})


## Feu qui scintille pendant cette image (à rappeler à chaque _process). HQ seulement.
func fire_light(pos: Vector3, power: float) -> void:
	if _hq:
		_fires.append({"pos": pos, "i": power})


## Épaves en feu (FLP du jeu web) : les deux plus proches de la caméra.
func _update_lights() -> void:
	var cam := get_viewport().get_camera_3d()
	if burning.size() > 1 and cam:
		var cp := cam.global_position
		burning.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
			return cp.distance_squared_to(a["pos"]) < cp.distance_squared_to(b["pos"]))
	var t := Car.sim_t
	var on := Quality.value("li") >= 1          # réglage Éclairages : « Feux » ou « Tous »
	for i in _lights.size():
		var l := _lights[i]
		if i >= burning.size() or not on:
			l.visible = false
			continue
		var b: Dictionary = burning[i]
		l.visible = true
		l.global_position = b["pos"]
		l.light_energy = float(b["power"]) * (2.2 + 0.8 * sin(t * 23.0 + i) + 0.5 * sin(t * 37.0)) * (1.8 if Weather.night else 1.1)


## Éclairs et feux (FPL du jeu web, HQ) : les deux plus forts vus de la caméra
## (distance divisée par la puissance) ; les feux scintillent.
func _update_fpl(dt: float) -> void:
	for i in range(_fls.size() - 1, -1, -1):
		var f: Dictionary = _fls[i]
		f["t"] = float(f["t"]) - dt
		if float(f["t"]) <= 0.0:
			_fls.remove_at(i)
	var on := _hq and Quality.value("li") >= 1
	var cam := get_viewport().get_camera_3d()
	if not on or cam == null or (_fls.is_empty() and _fires.is_empty()):
		for l in _fpl:
			l.visible = false
		return
	var src: Array[Dictionary] = []
	for f in _fls:
		src.append({"pos": f["pos"], "i": float(f["i"]) * float(f["t"]) / float(f["t0"]), "fl": false})
	for f in _fires:
		src.append({"pos": f["pos"], "i": f["i"], "fl": true})
	var cp := cam.global_position
	if src.size() > 1:
		src.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
			var pa: Vector3 = a["pos"]
			var pb: Vector3 = b["pos"]
			return Vector2(pa.x - cp.x, pa.z - cp.z).length() / maxf(float(a["i"]), 0.001) \
				< Vector2(pb.x - cp.x, pb.z - cp.z).length() / maxf(float(b["i"]), 0.001))
	for i in _fpl.size():
		var l := _fpl[i]
		if i >= src.size():
			l.visible = false
			continue
		var q: Dictionary = src[i]
		l.visible = true
		l.global_position = q["pos"]
		l.light_energy = float(q["i"]) * (0.75 + 0.25 * randf() if q["fl"] else 1.0)
