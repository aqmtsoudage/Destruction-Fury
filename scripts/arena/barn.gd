class_name ArenaBarn
extends Node3D
## Grange du Champ de maïs, dans le chaume à l'ouest (MaisData.BARN) : bois patiné au vieux rouge écaillé, poteaux
## d'angle à la chaux, toit de tôle à deux pans. Elle est entièrement destructible, en morceaux : planches de mur, pignons,
## pans de toit et poteaux. Le nombre de morceaux suit le niveau graphique (pieces() : environ 30
## en Low, 140 en xHigh).
## Intacts, les morceaux sont des RigidBody3D gelés sur la couche du monde : la grange arrête une
## voiture lente comme un mur. Une voiture qui arrive vite (plus de 3,5 m/s vers la grange) libère
## les morceaux autour du point de choc ; ils deviennent des accessoires (couche 3, comme les bottes
## de paille). Un morceau qui ne porte plus sur rien (planche du dessous, mur sous le toit) tombe
## à son tour, avec un petit délai. Même construction que BARN dans docs/index.html.

const L := 12.0             # longueur (x, m)
const D := 8.0              # largeur (z, m)
const HW := 4.0             # hauteur des murs
const HR := 2.6             # hauteur du pignon au-dessus des murs
const T := 0.2              # épaisseur
const SPEED := 3.5          # vitesse de choc qui casse la grange (m/s)

var arena: Arena
## Morceaux : {"p": centre, "h": demi-dimensions, "rx": inclinaison du toit, "m": masse, "k": 0 mur,
## 1 poteau, 2 pignon, 3 toit, "sup": morceaux porteurs, "need": nombre de porteurs tombés pour
## tomber, "b": corps, "out": libéré, "t": délai avant de tomber (< 0 : pas prévu)}.
var _pc: Array = []
var _dirty := false
var _mats: Array = []


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Grange"


## Liste des morceaux pour le niveau graphique lv (0 Low à 3 xHigh), sans les corps.
static func pieces(lv: int) -> Array:
	var cw: float = [3.0, 2.0, 1.5, 1.0][lv]     # largeur d'une planche de mur
	var nr: int = [1, 2, 2, 3][lv]                # rangées de planches sur la hauteur
	var ns: int = [3, 4, 6, 8][lv]                # pans de toit par côté
	var ng: int = [1, 2, 3, 4][lv]                # bandes de pignon par demi-pignon
	var P: Array = []
	var top := {}                                  # rangée du haut : clé "côté" -> indices
	var rh := HW / nr
	# Murs : longs (z = ±) puis pignons (x = ±), entre les poteaux d'angle.
	for wall in 4:
		var long := wall < 2
		var s := -1.0 if wall % 2 == 0 else 1.0
		var span := (L if long else D) - 0.6
		var nc := maxi(1, roundi(span / cw))
		var w := span / nc
		top[wall] = []
		var below: Array = []
		for r in nr:
			var row: Array = []
			for c in nc:
				var u := -span * 0.5 + (c + 0.5) * w
				var pos := Vector3(u, rh * (r + 0.5), s * (D * 0.5 - T * 0.5)) if long else Vector3(s * (L * 0.5 - T * 0.5), rh * (r + 0.5), u)
				var h := Vector3(w * 0.5, rh * 0.5, T * 0.5) if long else Vector3(T * 0.5, rh * 0.5, w * 0.5)
				var sup: Array = [] if r == 0 else [below[c]]
				row.append(P.size())
				P.append({"p": pos, "h": h, "rx": 0.0, "m": 25.0 * w * rh, "k": 0, "sup": sup, "need": 1, "u": u, "w": w, "wall": wall})
			below = row
		top[wall] = below
	# Poteaux d'angle blancs.
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			P.append({"p": Vector3(sx * (L * 0.5 - 0.15), HW * 0.5, sz * (D * 0.5 - 0.15)), "h": Vector3(0.15, HW * 0.5, 0.15),
				"rx": 0.0, "m": 60.0, "k": 1, "sup": [], "need": 1})
	# Pignons : bandes verticales en escalier au-dessus des murs courts.
	var gab := {2: [], 3: []}
	for wall in [2, 3]:
		var s := -1.0 if wall == 2 else 1.0
		var n := ng * 2
		var w := D / n
		for c in n:
			var zc := -D * 0.5 + (c + 0.5) * w
			var hh := HR * (1.0 - absf(zc) / (D * 0.5)) + HR * w / D
			var sup: Array = []
			for i in top[wall]:
				if absf(float(P[i]["u"]) - zc) < float(P[i]["w"]) * 0.5 + w * 0.5:
					sup.append(i)
			gab[wall].append(P.size())
			P.append({"p": Vector3(s * (L * 0.5 - T * 0.5), HW + hh * 0.5, zc), "h": Vector3(T * 0.5, hh * 0.5, w * 0.5),
				"rx": 0.0, "m": 25.0 * w * hh, "k": 2, "sup": sup, "need": 1, "zc": zc})
	# Toit : deux pans inclinés, débord de 0,35 m.
	var a := atan2(HR, D * 0.5 + 0.35)
	var sl := Vector2(D * 0.5 + 0.35, HR).length()
	var lx := L + 0.8
	for wall in [0, 1]:
		var s := -1.0 if wall == 0 else 1.0
		var w := lx / ns
		for c in ns:
			var xc := -lx * 0.5 + (c + 0.5) * w
			var sup: Array = []
			for i in top[wall]:
				if absf(float(P[i]["u"]) - xc) < float(P[i]["w"]) * 0.5 + w * 0.5:
					sup.append(i)
			if c == 0 or c == ns - 1:
				for i in gab[2 if c == 0 else 3]:
					if float(P[i]["zc"]) * s > 0.0:
						sup.append(i)
			var cen := Vector3(xc, HW + HR * 0.5 + 0.07, s * (D * 0.5 + 0.35) * 0.5)
			P.append({"p": cen, "h": Vector3(w * 0.5, 0.07, sl * 0.5), "rx": s * a, "m": 30.0 * w * sl, "k": 3,
				"sup": sup, "need": maxi(1, ceili(sup.size() * 0.5))})
	return P


func _ready() -> void:
	_mats = [_plank_mat(), ArenaDecor.mat(0xb9b09c, 0.9, 0.0, false), _plank_mat(), _roof_mat()]
	position = Vector3(MaisData.BARN.x, 0.0, MaisData.BARN.y)
	var base := arena.height_at(position.x, position.z) - 0.05
	_pc = pieces(Quality.level())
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
		pm.friction = 0.9
		pm.bounce = 0.05
		b.physics_material_override = pm
		var h: Vector3 = p["h"]
		var cs := CollisionShape3D.new()
		var bx := BoxShape3D.new()
		bx.size = h * 2.0
		cs.shape = bx
		b.add_child(cs)
		var mi := MeshInstance3D.new()
		mi.mesh = _piece_mesh(p)
		mi.material_override = _mats[p["k"]]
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
	# Morceaux qui ne portent plus sur rien : ils tombent après un petit délai.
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


## Une voiture rapide qui touche la grange libère les morceaux autour du point de choc.
func _hit(c: Car) -> void:
	var p := c.global_position - position        # repère de la grange
	if absf(p.x) > L * 0.5 + 4.5 or absf(p.z) > D * 0.5 + 4.5:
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
	var base := arena.height_at(position.x, position.z)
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
		# Boîte de la voiture contre la boîte du morceau, sur les quatre axes.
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
	var r := 0.9 + sp * 0.11
	var freed := 0.0
	for q in _pc:
		if q["out"] or q["k"] == 3:
			continue
		var d: Vector3 = q["p"] - c0
		if Vector2(d.x, d.z).length() < r and float(q["p"].y) < 2.2 + sp * 0.08:
			_free(q, vh * randf_range(0.5, 0.8) + Vector3(randf_range(-1.0, 1.0), randf_range(0.8, 2.5), randf_range(-1.0, 1.0)))
			freed += float(q["m"])
	c.linear_velocity = v * (1.0 - minf(0.35, freed / c.mass * 0.8))
	Sound.crash(minf(sp, 14.0), position + c0 + Vector3(0.0, base + 1.0, 0.0), true)
	if Fx.inst:
		for k in 14:
			Fx.inst.mud.emit(position + p + fwd * hl + Vector3(0.0, 1.0, 0.0), Vector3(v.x * 0.4 + randf_range(-3.0, 3.0), randf_range(1.0, 4.0), v.z * 0.4 + randf_range(-3.0, 3.0)),
				randf_range(0.8, 1.6), randf_range(0.06, 0.14), 0.0, Color(0.55, 0.18, 0.12, 1.0), 9.0)
	arena.cheer(0.5)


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
	b.angular_velocity = Vector3(randf_range(-1.5, 1.5), randf_range(-1.0, 1.0), randf_range(-1.5, 1.5))
	b.sleeping = false


## Boîte d'un morceau, avec des coordonnées de texture prises dans la grange entière (les planches se suivent d'un
## morceau à l'autre). Le haut des pignons (k = 2) suit la pente du toit.
static func _piece_mesh(p: Dictionary) -> ArrayMesh:
	var h: Vector3 = p["h"]
	var o: Vector3 = p["p"]
	var top := func(z: float) -> float:
		if int(p["k"]) != 2:
			return h.y
		return maxf(HW + HR * (1.0 - absf(z + o.z) / (D * 0.5 + 0.35)) - o.y, 0.02 - h.y)
	var z0 := -h.z
	var z1 := h.z
	var y0: float = top.call(z0)
	var y1: float = top.call(z1)
	var c := [Vector3(-h.x, -h.y, z0), Vector3(h.x, -h.y, z0), Vector3(h.x, -h.y, z1), Vector3(-h.x, -h.y, z1),
		Vector3(-h.x, y0, z0), Vector3(h.x, y0, z0), Vector3(h.x, y1, z1), Vector3(-h.x, y1, z1)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f: Array in [[0, 1, 5, 4, 2], [2, 3, 7, 6, 2], [1, 2, 6, 5, 0], [3, 0, 4, 7, 0], [4, 5, 6, 7, 1], [3, 2, 1, 0, 1]]:
		var n: Vector3 = ((c[f[2]] - c[f[0]]) as Vector3).cross(c[f[1]] - c[f[0]]).normalized()
		for i: int in [0, 1, 2, 0, 2, 3]:
			var v: Vector3 = c[f[i]]
			var w := v + o
			st.set_normal(n)
			st.set_uv(Vector2(w.z if f[4] == 0 else w.x, -w.y if f[4] != 1 else v.z) * 0.25)
			st.add_vertex(v)
	return st.commit()


## Bruit lissé (0 à 1) qui se répète : nx par nz valeurs sur la largeur et la hauteur de l'image.
static func _noise(rng: RandomNumberGenerator, nx: int, ny: int, size: int) -> PackedFloat32Array:
	var g := PackedFloat32Array()
	for i in nx * ny:
		g.append(rng.randf())
	var out := PackedFloat32Array()
	out.resize(size * size)
	for y in size:
		var fy := float(y) * ny / size
		var y0 := floori(fy)
		var ty := smoothstep(0.0, 1.0, fy - y0)
		for x in size:
			var fx := float(x) * nx / size
			var x0 := floori(fx)
			var tx := smoothstep(0.0, 1.0, fx - x0)
			var y1 := (y0 + 1) % ny
			var x1 := (x0 + 1) % nx
			out[y * size + x] = lerpf(lerpf(g[y0 * nx + x0], g[y0 * nx + x1], tx), lerpf(g[y1 * nx + x0], g[y1 * nx + x1], tx), ty)
	return out


## Planches verticales de 25 cm : bois argenté par les saisons, vieux rouge qui s'écaille par plaques allongées,
## joints sombres (texture faite au lancement, 1 répétition pour 4 m).
static func _plank_mat() -> StandardMaterial3D:
	const S := 192
	var img := Image.create(S, S, false, Image.FORMAT_RGB8)
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var wide := _noise(rng, 5, 3, S)
	var mid := _noise(rng, 16, 7, S)
	var flake := _noise(rng, 96, 24, S)
	var grain := _noise(rng, S, 7, S)
	for x in S:
		var board := x / 12
		var bk := 0.86 + 0.24 * fposmod(sin(board * 12.99) * 437.58, 1.0)
		var bp := 0.16 * fposmod(sin(board * 78.23) * 437.58, 1.0)
		for y in S:
			var k := y * S + x
			var gr := 0.8 + 0.4 * grain[k]
			var wood := Color(0.44, 0.40, 0.345) * (bk * gr)
			var paint := Color(0.44, 0.165, 0.115) * (0.86 + 0.18 * grain[k] + 0.1 * bk)
			var c := wood.lerp(paint, smoothstep(0.5, 0.6, 0.3 * wide[k] + 0.4 * mid[k] + 0.36 * flake[k] + bp - 0.08))
			if x % 12 == 0:
				c = c.darkened(0.6)
			elif x % 12 == 11:
				c = c.darkened(0.25)
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	var m := ArenaDecor.std()
	m.albedo_texture = ImageTexture.create_from_image(img)
	m.roughness = 0.92
	return m


## Toit de tôle sombre, ondulée dans le sens de la pente, avec des plaques de rouille.
static func _roof_mat() -> StandardMaterial3D:
	const S := 128
	var img := Image.create(S, S, false, Image.FORMAT_RGB8)
	var rng := RandomNumberGenerator.new()
	rng.seed = 78
	var big := _noise(rng, 5, 4, S)
	var fine := _noise(rng, 32, 9, S)
	for y in S:
		for x in S:
			var k := y * S + x
			var c := Color(0.225, 0.22, 0.215).lerp(Color(0.33, 0.19, 0.115), smoothstep(0.55, 0.78, 0.7 * big[k] + 0.4 * fine[k]))
			c = c * (0.82 + 0.3 * (0.5 + 0.5 * sin(x * TAU / 8.0)))
			if y % 64 == 0:
				c = c.darkened(0.45)
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	var m := ArenaDecor.std()
	m.albedo_texture = ImageTexture.create_from_image(img)
	m.roughness = 0.8
	return m
