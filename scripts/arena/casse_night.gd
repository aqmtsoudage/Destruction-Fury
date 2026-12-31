class_name CasseNight
extends Node3D
## Casse auto, une nuit au crépuscule après la pluie (Arena.after_rain) : un atelier est resté éclairé.
## - Hangar ouvert sur la piste, côté est, dans une ouverture de 26 m du rempart d'épaves (CasseRempart) : dalle de
##   béton taché, murs de tôle mouillée, auvent qui goutte, tubes, baladeuse, bureau avec une lampe allumée
##   derrière sa vitre, servante à outils laissée ouverte, carrosserie à moitié démontée, fûts, établi.
## - Trois dessins pour l'atelier, quel que soit le réglage : l'atelier (un maillage, lampes fixes calculées une fois ici,
##   shaders/casse_atelier.gdshader), ce qui brille (casse_lampe.gdshader) et la baladeuse.
## - Lumières : projecteur ambré (découpe la zone du hangar sur la piste) et lampe d'atelier. Le sol les calcule à ses
##   sommets avec les phares (ground.gdshader) ; les vraies lampes n'éclairent que les voitures, les épaves et la
##   barrière (LAMP_MASK), sans ombre. Pas de halo sur toute la carte.
## - Au loin, à partir de High, les cheminées, silos, tours et pylônes de la zone industrielle (ZoneIndus, deux dessins).
## - Mouvements discrets et désynchronisés : gouttes de l'auvent, baladeuse qui se balance, un tube qui hoquette.
## - Matières : shaders/inc/casse_wet.gdshaderinc (tôle mouillée, rouille mate, béton taché) et tôle de toit du jeu.
## Tout est visuel : aucune collision, aucun changement de tracé, d'adhérence, de dégâts ni de son.

## Demi-largeur de la baie (m) : le hangar occupe 2 × HZ le long de la ligne droite est.
const HZ := 13.0
const WET := preload("res://shaders/casse_wet.gdshader")
const SHEET := preload("res://shaders/casse_tole.gdshader")
## Teintes d'origine des épaves à partir de Standard (TVIVES du jeu web).
const VIVES := [0xa4362c, 0x2f639e, 0xaeb2ae, 0x42784a, 0xc9a632, 0xdcd6c4, 0x2c7a80, 0xb9622a]
## Ce que les lampes de l'atelier et les phares éclairent vraiment : voitures, débris, épaves et barrière.
const LAMP_MASK := 1 | Reflections.L_CARS | Arena.NEAR_LAYER | CarMirrors.L_CKPIT
## Matières de l'atelier (casse_atelier.gdshader).
enum { TOLE, ROUILLE, BETON, ONDULEE }
## Côté des carreaux (m) des grandes faces éclairées par les lampes fixes, calculées aux sommets.
const CELL := 1.6

var decor: ArenaDecor
var fx := 0.0                   # plan de la façade
var bx := 0.0                   # fond du hangar
var gy := 1.43                  # dessus de la dalle
var _glow: ShaderMaterial
var _tube_t := 4.0
var _swing: Node3D
## Brasero sous l'auvent et arc de soudure près de la carrosserie (Standard et plus) : plans tournés vers la caméra.
var _fire: MeshInstance3D
var _arc: MeshInstance3D
var _arc_t := 3.0               # attente avant la prochaine salve de soudure
var _arc_on := 0.0              # durée restante de la salve
var _drips: Array = []
var _t := 0.0
## Lampes fixes de l'atelier : [place, énergie, portée, décroissance], comme des OmniLight3D.
var _lamps: Array = []
var _solid := Bati.new()
var _shine := Bati.new()
## Hasard propre à l'atelier : ne consomme pas celui du jeu (les voitures restent les mêmes avec ou sans lui).
var _rng := RandomNumberGenerator.new()


## Un maillage fait de boîtes et de pièces tournées, en coordonnées du monde.
class Bati:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()

	func add(p: Vector3, nn: Vector3, col: Color, a: Vector2, b: Vector2) -> void:
		v.append(p)
		n.append(nn)
		c.append(col)
		uv.append(a)
		uv2.append(b)

	func mesh() -> ArrayMesh:
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = v
		arr[Mesh.ARRAY_NORMAL] = n
		arr[Mesh.ARRAY_COLOR] = c
		arr[Mesh.ARRAY_TEX_UV] = uv
		arr[Mesh.ARRAY_TEX_UV2] = uv2
		arr[Mesh.ARRAY_INDEX] = idx
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		return m


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	name = "CasseNuit"
	_rng.seed = 20261221
	fx = decor.AX + decor.D0
	bx = decor.AX + decor.DB + 0.5
	_lamps = [
		[Vector3(fx + 6.0, gy + 6.0, -3.0), 11.0, 26.0, 1.3],        # tubes, côté servante
		[Vector3(fx + 13.5, gy + 5.8, 6.0), 8.0, 22.0, 1.3],         # tubes, côté bureau
		[Vector3(fx + 8.0, gy + 6.9, -4.5), 1.1, 9.0, 1.2],          # baladeuse
		[Vector3(decor.AX - 3.5, 1.1, 0.0), 1.4, 15.0, 1.6],         # le sol mouillé devant la baie renvoie un peu de chaud
	]
	if Quality.level() > 0:
		_lamps.append([Vector3(fx - 1.7, gy + 1.25, -10.4), 1.1, 7.0, 1.3])      # lueur du brasero, cuite avec les autres


## Épaves empilées : couleur de chaque instance (peinture passée), rouille mate par-dessus. À partir de Standard, tôle
## écaillée (tole_mat) ; Low garde cette matière.
static func stack_mat() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = WET
	m.set_shader_parameter("nz_tex", ArenaDecor.concrete_tex())
	return m


## Teinte d'origine n° i, en linéaire.
static func srgb_vive(i: int) -> Color:
	return ArenaDecor.srgb(VIVES[i % VIVES.size()])


## Tôle des épaves à partir de Standard ; rempart : la même, avec sa lumière sans lampes. L'instance donne sa couleur et,
## en données propres, (sous une autre épave, graine, usure, assombrissement).
static func tole_mat(rempart := false) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHEET
	m.set_shader_parameter("tole_tex", Tribune.tex("casse_tole%s.jpg" % ("1k" if Quality.value("tx") > 0 else "512")))
	m.set_shader_parameter("rempart", rempart)
	return m


func _ready() -> void:
	if decor.hq:
		# La zone industrielle au loin : seules les pièces plus hautes que les terrasses (mêmes données que le web).
		for mat in ZoneIndus.build(self, "res://assets/arenas/zone_indus_loin_data.gd", decor.OY, true):
			mat.set_shader_parameter("nuit", 1.0)
	_build_shell()
	_build_interior()
	_build_exterior()
	_commit()
	_build_lights()
	_build_fx()
	set_process(true)


# ---------------------------------------------------------------- construction

## Matière : [couleur, famille, rugosité, métal, variation de teinte].
static func _m(hex: int, fam: int, rough: float, metal := 0.0, va := 0.35) -> Array:
	return [Color.hex((hex << 8) | 0xff).srgb_to_linear(), fam, rough, metal, va]


## Tôle ondulée du toit du jeu, mouillée : lisse par endroits, jamais un miroir.
static func _clad(hex := 0x3e3b37) -> Array:
	return _m(hex, ONDULEE, 0.42, 0.32)


## Lumière des lampes fixes au point p d'une face de normale n (même décroissance que les OmniLight3D de Godot).
func _lum(p: Vector3, n: Vector3) -> float:
	var e := 0.0
	for l: Array in _lamps:
		var d: Vector3 = l[0] - p
		var r := maxf(d.length(), 0.1)
		var q := r / float(l[2])
		q *= q
		q = maxf(1.0 - q * q, 0.0)
		e += float(l[1]) * q * q * pow(r, -float(l[3])) * maxf(n.dot(d / r), 0.0)
	return e


func _vtx(p: Vector3, n: Vector3, m: Array) -> void:
	var c: Color = m[0]
	_solid.add(p, n, Color(sqrt(c.r), sqrt(c.g), sqrt(c.b), sqrt(clampf(_lum(p, n) / 8.0, 0.0, 1.0))), Vector2(m[1], m[2]), Vector2(m[3], m[4]))


## Boîte de l'atelier. Une face éclairée par les lampes est découpée en carreaux de CELL mètres au plus.
func _bx(pos: Vector3, size: Vector3, m: Array, rot := Basis()) -> void:
	for a in 3:
		for s: float in [-1.0, 1.0]:
			var nl := Vector3.ZERO
			nl[a] = s
			var u := Vector3.ZERO
			var w := Vector3.ZERO
			u[(a + 1) % 3] = size[(a + 1) % 3]
			w[(a + 2) % 3] = size[(a + 2) % 3]
			var o := nl * size[a] * 0.5 - (u + w) * 0.5
			var nw := (rot * nl).normalized()
			var lit := 0.0
			for q: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1), Vector2(0.5, 0.5)]:
				lit = maxf(lit, _lum(pos + rot * (o + u * q.x + w * q.y), nw))
			var nu := maxi(1, ceili(u.length() / CELL)) if lit > 0.02 else 1
			var nv := maxi(1, ceili(w.length() / CELL)) if lit > 0.02 else 1
			var k0 := _solid.v.size()
			for j in nv + 1:
				for i in nu + 1:
					_vtx(pos + rot * (o + u * (float(i) / nu) + w * (float(j) / nv)), nw, m)
			for j in nv:
				for i in nu:
					var k := k0 + j * (nu + 1) + i
					# Godot affiche les faces dont les sommets tournent dans le sens horaire.
					_solid.idx.append_array([k, k + nu + 1, k + 1, k + 1, k + nu + 1, k + nu + 2] if s > 0.0 else [k, k + 1, k + nu + 1, k + 1, k + nu + 2, k + nu + 1])


## Pièce tournée (cylindre ou pneu) de l'atelier.
func _prim(mesh: PrimitiveMesh, xf: Transform3D, m: Array) -> void:
	var arr := mesh.get_mesh_arrays()
	var k0 := _solid.v.size()
	var pv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var pn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	for i in pv.size():
		_vtx(xf * pv[i], (xf.basis * pn[i]).normalized(), m)
	for i: int in arr[Mesh.ARRAY_INDEX]:
		_solid.idx.append(k0 + i)


func _cy(pos: Vector3, r: float, h: float, m: Array, rot := Basis(), seg := 10) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = r
	mesh.bottom_radius = r
	mesh.height = h
	mesh.radial_segments = seg
	mesh.rings = 0
	_prim(mesh, Transform3D(rot, pos), m)


## Boîte qui brille (tube, vitre, lampe) : couleur, force ; flick = 1 pour le tube qui hoquette.
func _lit(b: Bati, pos: Vector3, size: Vector3, hex: int, force: float, rot := Basis(), flick := 0.0) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	_lit_mesh(b, mesh, Transform3D(rot, pos), hex, force, flick)


func _lit_mesh(b: Bati, mesh: PrimitiveMesh, xf: Transform3D, hex: int, force: float, flick := 0.0) -> void:
	var arr := mesh.get_mesh_arrays()
	var c := Color.hex((hex << 8) | 0xff).srgb_to_linear()
	var k0 := b.v.size()
	var pv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var pn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	for i in pv.size():
		b.add(xf * pv[i], xf.basis * pn[i], Color(sqrt(c.r), sqrt(c.g), sqrt(c.b)), Vector2(force, flick), Vector2.ZERO)
	for i: int in arr[Mesh.ARRAY_INDEX]:
		b.idx.append(k0 + i)


## Dalle, murs, toit, façade et auvent.
func _build_shell() -> void:
	var h := 9.0                                     # hauteur sous le toit côté façade
	var depth := bx - fx
	var concrete := _m(0x6c6a66, BETON, 0.8)
	var dark := _m(0x7a756e, BETON, 0.85)
	var tole := _clad()
	# Dalle de béton taché, de la barrière au fond.
	_bx(Vector3((decor.AX + 0.72 + bx) * 0.5, gy - 0.4, 0.0), Vector3(bx - decor.AX - 0.72, 0.8, HZ * 2.0), concrete)
	# Murs latéraux (tôle) et fond (béton).
	for s in [-1.0, 1.0]:
		_bx(Vector3(fx + depth * 0.5, gy + h * 0.5, s * (HZ + 0.2)), Vector3(depth, h, 0.4), tole)
	_bx(Vector3(bx - 0.2, gy + h * 0.5 + 0.6, 0.0), Vector3(0.4, h + 1.2, HZ * 2.0 + 0.8), dark)
	# Toit en pente douce vers le fond (tôle), avec une rive.
	var slope := atan2(1.4, depth)
	_bx(Vector3(fx + depth * 0.5, gy + h + 0.7, 0.0), Vector3(depth / cos(slope) + 0.6, 0.22, HZ * 2.0 + 1.0), tole, Basis(Vector3.BACK, -slope))
	# Façade : linteau plein au-dessus de la baie, deux piliers de béton.
	_bx(Vector3(fx + 0.2, gy + 6.9, 0.0), Vector3(0.5, 4.2, HZ * 2.0 + 0.8), tole)
	for s in [-1.0, 1.0]:
		_bx(Vector3(fx + 0.2, gy + 2.5, s * (HZ - 0.9)), Vector3(0.7, 5.0, 1.8), concrete)
	# Poutre de rive et tambour du rideau métallique remonté.
	_bx(Vector3(fx - 0.15, gy + 4.85, 0.0), Vector3(0.35, 0.3, HZ * 2.0 - 3.0), _m(0x3a3836, TOLE, 0.5, 0.6))
	_cy(Vector3(fx - 0.45, gy + 4.55, 0.0), 0.28, HZ * 2.0 - 3.4, _m(0x55504b, ROUILLE, 0.8), Basis(Vector3.RIGHT, PI * 0.5), 12)
	# Auvent incliné au-dessus de la bande de béton : l'eau y goutte encore.
	var aw := _clad(0x4a4640)
	_bx(Vector3(fx - 1.4, gy + 4.05, 0.0), Vector3(2.9, 0.1, HZ * 2.0 - 2.0), aw, Basis(Vector3.BACK, 0.13))
	_bx(Vector3(fx - 2.8, gy + 3.78, 0.0), Vector3(0.1, 0.22, HZ * 2.0 - 2.0), _m(0x4a4540, ROUILLE, 0.85))   # gouttière


func _build_interior() -> void:
	var paint_teal := _m(0x2e5a60, TOLE, 0.42, 0.35)
	var primer := _m(0x8d8f86, TOLE, 0.5, 0.3, 0.45)
	var oxide := _m(0x7c3a22, ROUILLE, 0.9)
	var steel := _m(0x30343a, TOLE, 0.4, 0.6)
	var wood := _m(0x5a4630, ROUILLE, 0.8, 0.0, 0.5)
	var black := _m(0x121314, TOLE, 0.6, 0.0)
	# --- Servante à outils laissée ouverte (tiroir sorti, couvercle relevé), près de la baie, à gauche.
	var sx := fx + 4.6
	var sz := -8.6
	var yaw := Basis(Vector3.UP, 0.32)
	_bx(Vector3(sx, gy + 0.55, sz), Vector3(1.0, 1.1, 0.62), paint_teal, yaw)
	for k in 4:      # joints de tiroirs
		_bx(Vector3(sx, gy + 0.2 + k * 0.24, sz) + yaw * Vector3(-0.5, 0.0, 0.0), Vector3(0.02, 0.03, 0.56), black, yaw)
	_bx(Vector3(sx, gy + 0.62, sz) + yaw * Vector3(-0.78, 0.0, 0.0), Vector3(0.62, 0.16, 0.54), steel, yaw)    # tiroir sorti
	_bx(Vector3(sx, gy + 0.72, sz) + yaw * Vector3(-0.78, 0.0, 0.1), Vector3(0.4, 0.04, 0.05), _m(0xb0b3b6, TOLE, 0.3, 0.9), yaw)   # clé plate
	_bx(Vector3(sx, gy + 0.73, sz) + yaw * Vector3(-0.84, 0.0, -0.12), Vector3(0.18, 0.06, 0.14), black, yaw)   # boîte de douilles
	_bx(Vector3(sx, gy + 1.5, sz) + yaw * Vector3(0.28, 0.0, 0.0), Vector3(0.05, 0.86, 0.6), paint_teal, yaw * Basis(Vector3.BACK, -0.55))    # couvercle relevé
	_cy(Vector3(sx + 0.1, gy + 1.22, sz + 0.1), 0.07, 0.2, _m(0xa03a24, TOLE, 0.45, 0.4), Basis(), 8)      # burette d'huile
	# --- Carrosserie à moitié démontée sur chandelles : sans capot, sans portes, sans roues.
	var cx := fx + 9.8
	var cz := 3.2
	var cr := Basis(Vector3.UP, 0.5)
	_bx(Vector3(cx, gy + 0.78, cz), Vector3(1.8, 0.5, 4.3), primer, cr)                             # caisse
	_bx(Vector3(cx, gy + 1.28, cz) + cr * Vector3(0.0, 0.0, -0.45), Vector3(1.56, 0.5, 2.1), primer, cr)   # habitacle
	_bx(Vector3(cx, gy + 1.55, cz) + cr * Vector3(0.0, 0.0, -0.45), Vector3(1.4, 0.06, 1.9), oxide, cr)   # pavillon décapé
	_bx(Vector3(cx, gy + 1.08, cz) + cr * Vector3(0.0, 0.0, 1.55), Vector3(1.5, 0.24, 1.1), black, cr)   # compartiment moteur vide
	for ax in [-0.7, 0.7]:
		for az in [-1.4, 1.4]:
			var o := cr * Vector3(ax, 0.0, az)
			_bx(Vector3(cx, gy + 0.25, cz) + o, Vector3(0.3, 0.5, 0.3), steel, cr)                   # chandelle
	# capot et portes appuyés au mur latéral, culasse sur une palette
	_bx(Vector3(fx + 11.0, gy + 0.95, 12.35), Vector3(1.5, 0.06, 1.7), _m(0x8d8f86, TOLE, 0.45, 0.3, 0.5), Basis(Vector3.RIGHT, -0.32))
	_bx(Vector3(fx + 8.6, gy + 0.75, 12.4), Vector3(1.15, 0.06, 1.3), primer, Basis(Vector3.RIGHT, -0.28))
	_bx(Vector3(fx + 14.0, gy + 0.12, 7.4), Vector3(1.2, 0.14, 1.2), wood)                           # palette
	_bx(Vector3(fx + 14.0, gy + 0.55, 7.4), Vector3(0.75, 0.7, 0.85), steel)                         # bloc moteur
	# --- Rayonnages du fond : trois lisses, bidons et pièces posées, gaines au plafond.
	for k in 3:
		_bx(Vector3(bx - 0.6, gy + 2.2 + k * 1.9, 0.0), Vector3(0.4, 0.12, HZ * 2.0 - 3.0), steel)
		for q in 7:
			var qz := -10.5 + q * 3.4 + sin(q * 2.3 + k) * 0.5
			_bx(Vector3(bx - 0.65, gy + 2.45 + k * 1.9, qz), Vector3(0.45, 0.4 + 0.25 * fposmod(sin(q * 5.1 + k), 1.0), 0.7), [oxide, primer, paint_teal, black][(q + k) % 4])
	_bx(Vector3(bx - 0.5, gy + 7.4, 0.0), Vector3(0.3, 0.3, HZ * 2.0 - 1.0), steel)
	# --- Établi, fûts, pneus (fond du hangar).
	_bx(Vector3(bx - 1.1, gy + 0.46, -6.4), Vector3(0.9, 0.08, 3.6), wood)
	for k in 3:
		_bx(Vector3(bx - 1.1, gy + 0.2, -7.9 + k * 1.5), Vector3(0.8, 0.4, 0.12), steel)
	for k in 3:
		_cy(Vector3(bx - 1.2, gy + 0.46, -11.0 + k * 0.78), 0.3, 0.92, _m([0x6a3a24, 0x2f4a5a, 0x55503a][k], ROUILLE, 0.85), Basis(), 12)
	for k in 3:      # pile de pneus
		var tm := TorusMesh.new()
		tm.inner_radius = 0.2
		tm.outer_radius = 0.55
		tm.rings = 14
		tm.ring_segments = 8
		_prim(tm, Transform3D(Basis(), Vector3(fx + 15.0, gy + 0.2 + k * 0.34, -5.0)), _m(0x181716, TOLE, 0.7))
	# --- Bureau du fond, côté droit : une lampe est restée allumée derrière la vitre.
	var ox := bx - 4.4
	var office := _m(0x5b5e5c, BETON, 0.8)
	_bx(Vector3(ox + 2.0, gy + 1.5, 8.6), Vector3(4.0, 3.0, 6.0), office)
	var wz := 8.4
	var wy := gy + 1.75
	_lit(_shine, Vector3(ox - 0.015, wy, wz), Vector3(0.04, 1.2, 2.2), 0xffb85a, 3.3)      # vitre allumée
	_bx(Vector3(ox - 0.06, wy, wz), Vector3(0.1, 0.07, 2.4), black)                       # montants
	_bx(Vector3(ox - 0.06, wy + 0.64, wz), Vector3(0.1, 0.07, 2.4), black)
	_bx(Vector3(ox - 0.06, wy - 0.64, wz), Vector3(0.1, 0.07, 2.4), black)
	for k in [-1.15, 0.0, 1.15]:
		_bx(Vector3(ox - 0.06, wy, wz + k), Vector3(0.1, 1.3, 0.07), black)
	_bx(Vector3(ox - 0.2, wy - 0.42, wz - 0.35), Vector3(0.34, 0.05, 0.34), black)        # pied de lampe
	_bx(Vector3(ox - 0.2, wy - 0.12, wz - 0.35), Vector3(0.05, 0.6, 0.05), black)   # bras
	_bx(Vector3(ox - 0.26, wy + 0.2, wz - 0.18), Vector3(0.3, 0.14, 0.3), black, Basis(Vector3.UP, 0.5))      # abat-jour
	_bx(Vector3(ox - 0.03, gy + 0.9, 5.2), Vector3(0.06, 1.8, 0.95), black)                              # porte du bureau
	# --- Baladeuse suspendue au toit : se balance très légèrement.
	var bl := Bati.new()
	_lit(bl, Vector3(0.0, -1.2, 0.0), Vector3(0.024, 2.4, 0.024), 0x121314, 1.0)
	_lit(bl, Vector3(0.0, -2.38, 0.0), Vector3(0.09, 0.1, 0.09), 0x121314, 1.0)       # douille
	var sm := SphereMesh.new()
	sm.radius = 0.1
	sm.height = 0.2
	sm.radial_segments = 10
	sm.rings = 5
	_lit_mesh(bl, sm, Transform3D(Basis(), Vector3(0.0, -2.5, 0.0)), 0xffcf8a, 5.2)
	_swing = _draw("Baladeuse", bl.mesh(), _lamp_mat(), false)
	_swing.position = Vector3(fx + 8.0, gy + 9.4, -4.5)
	# --- Tubes du plafond (un seul hoquette de temps en temps).
	for ux: float in [4.5, 9.5, 14.5]:
		for tz: float in [-7.0, 7.0]:
			_lit(_shine, Vector3(fx + ux, gy + 8.35, tz), Vector3(0.1, 0.07, 2.4), 0xffd9a0, 3.2, Basis(), 1.0 if ux == 9.5 and tz > 0.0 else 0.0)


## Projecteur sur potence, éclairage de la dalle devant la baie.
func _build_exterior() -> void:
	var steel := _m(0x2a2c30, TOLE, 0.45, 0.6)
	# Potence au linteau, tête orientée vers la piste.
	var head := Vector3(fx - 0.9, gy + 8.3, 8.5)
	_bx(Vector3(fx + 0.1, gy + 8.0, 8.5), Vector3(0.8, 0.12, 0.12), steel)
	_bx(Vector3(fx - 0.5, gy + 8.15, 8.5), Vector3(0.1, 0.7, 0.1), steel, Basis(Vector3.BACK, -0.6))
	var tilt := Basis(Vector3.BACK, 0.35)
	_bx(head, Vector3(0.7, 0.5, 0.7), steel, tilt)
	_lit(_shine, head + tilt * Vector3(-0.36, 0.0, 0.0), Vector3(0.04, 0.42, 0.62), 0xffb460, 9.0, tilt)
	# Brasero sous l'auvent (Standard et plus) : fût percé de trois fentes, braises à la gueule.
	if Quality.level() > 0:
		var b := Vector3(fx - 1.7, gy, -10.4)
		_cy(b + Vector3(0.0, 0.44, 0.0), 0.29, 0.88, _m(0x3a2a22, ROUILLE, 0.9), Basis(), 12)
		var top := CylinderMesh.new()
		top.top_radius = 0.25
		top.bottom_radius = 0.25
		top.height = 0.02
		top.radial_segments = 10
		top.rings = 0
		_lit_mesh(_shine, top, Transform3D(Basis(), b + Vector3(0.0, 0.885, 0.0)), 0xff6a1a, 2.6)
		for a: float in [0.4, 2.5, 4.6]:
			_lit(_shine, b + Vector3(cos(a) * 0.292, 0.42, -sin(a) * 0.292), Vector3(0.012, 0.26, 0.09), 0xff5a10, 1.5, Basis(Vector3.UP, a))


func _lamp_mat() -> ShaderMaterial:
	if _glow == null:
		_glow = ShaderMaterial.new()
		_glow.shader = preload("res://shaders/casse_lampe.gdshader")
	return _glow


func _draw(n: String, mesh: Mesh, m: Material, shadow: bool) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = n
	mi.mesh = mesh
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


## L'atelier en un dessin, ce qui brille en un autre.
func _commit() -> void:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/casse_atelier.gdshader")
	m.set_shader_parameter("nz_tex", ArenaDecor.concrete_tex())
	m.set_shader_parameter("roof_a", preload("res://assets/textures/roof_a.jpg"))
	m.set_shader_parameter("roof_n", preload("res://assets/textures/roof_n.jpg"))
	m.set_shader_parameter("lamp_pos", Vector3(fx + 9.0, gy + 6.0, 0.5))
	_draw("Atelier", _solid.mesh(), m, true)
	_draw("Lampes", _shine.mesh(), _lamp_mat(), false)
	_solid = null
	_shine = null


func _build_lights() -> void:
	# Projecteur ambré : cône net qui découpe la zone du hangar sur la piste.
	var sp := SpotLight3D.new()
	sp.name = "ProjecteurAmbre"
	sp.light_color = Color.hex(0xffa648ff)
	sp.light_energy = 24.0
	sp.spot_range = 70.0
	sp.spot_attenuation = 0.8
	sp.spot_angle = 27.0
	sp.spot_angle_attenuation = 2.2
	sp.shadow_enabled = false
	sp.light_cull_mask = LAMP_MASK
	add_child(sp)
	sp.look_at_from_position(Vector3(fx - 1.2, gy + 8.4, 8.5), Vector3(decor.AX - 17.0, 0.0, 3.0), Vector3.UP)
	# Lampe d'atelier : ce qui passe devant la baie, d'un ton chaud.
	var o := OmniLight3D.new()
	o.name = "LampeAtelier"
	o.light_color = Color.hex(0xffc47aff)
	o.light_energy = 17.0
	o.omni_range = 28.0
	o.omni_attenuation = 1.3
	o.shadow_enabled = false
	o.light_cull_mask = LAMP_MASK
	o.position = Vector3(fx + 9.0, gy + 6.0, 0.5)
	add_child(o)
	# Les deux mêmes pour le sol, calculées à ses sommets (ground.gdshader).
	var gm := decor.arena.ground_mat
	if gm:
		gm.set_shader_parameter("pj_pos", sp.position)
		gm.set_shader_parameter("pj_dir", -sp.basis.z)
		gm.set_shader_parameter("at_pos", o.position)
	# Gouttes de l'auvent : un point toutes les quelques secondes, jamais en phase.
	var n_drips := 4 if Quality.xq() else 2
	var dm := ArenaDecor.std()
	dm.albedo_color = Color(0.85, 0.92, 1.0, 0.7)
	dm.cull_mode = BaseMaterial3D.CULL_DISABLED
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for i in n_drips:
		var q := QuadMesh.new()
		q.size = Vector2(0.025, 0.2)
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.material_override = dm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
		var z := -9.0 + i * (18.0 / maxi(1, n_drips - 1)) + sin(i * 2.7) * 1.3
		_drips.append({"mi": mi, "x": fx - 2.8, "z": z, "t": _rng.randf() * 3.0, "period": 1.9 + 0.8 * i + 0.37 * sin(i * 4.1)})


## Flammes du brasero et arc de soudure (Standard et plus) : deux plans additifs, tout se joue dans shaders/casse_feu.gdshader.
func _build_fx() -> void:
	if Quality.level() == 0:
		return
	_fire = _fx_quad("Brasero", Vector2(1.8, 2.4), 0, Vector3(fx - 1.7, gy + 0.885 + 0.96, -10.4))
	_arc = _fx_quad("Soudure", Vector2(3.0, 3.0), 1, Vector3(fx + 9.24, gy + 1.3, 4.19))      # montant avant de la carrosserie, côté piste
	_arc.visible = false


func _fx_quad(n: String, size: Vector2, mode: int, pos: Vector3) -> MeshInstance3D:
	var q := QuadMesh.new()
	q.size = size
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/casse_feu.gdshader")
	m.set_shader_parameter("mode", mode)
	var mi := _draw(n, q, m, false)
	mi.position = pos
	return mi


func _process(dt: float) -> void:
	_t += dt
	if _fire:
		# L'arc part par salves de 1 à 2,6 s toutes les 7 à 16 s et vacille à chaque image.
		var kk := 0.0
		if _arc_on > 0.0:
			_arc_on -= dt
			if _arc_on > 0.0:
				kk = 0.45 + 0.55 * _rng.randf()
			else:
				_arc_t = _rng.randf_range(7.0, 16.0)
		else:
			_arc_t -= dt
			if _arc_t < 0.0:
				_arc_on = _rng.randf_range(1.0, 2.6)
		_arc.visible = kk > 0.0
		var cam := get_viewport().get_camera_3d()
		for q: MeshInstance3D in [_fire, _arc]:
			var fm := q.material_override as ShaderMaterial
			fm.set_shader_parameter("t", _t)
			fm.set_shader_parameter("k", kk)
			if cam:
				q.rotation.y = atan2(cam.global_position.x - q.position.x, cam.global_position.z - q.position.z)
	if _swing:
		_swing.rotation.z = sin(_t * 0.85) * 0.055
		_swing.rotation.x = sin(_t * 0.61 + 1.3) * 0.035
	# Un tube du plafond hoquette : coupé 0,12 s toutes les 6 à 14 s.
	_tube_t -= dt
	if _tube_t < 0.0:
		_glow.set_shader_parameter("flick", 0.13)
		if _tube_t < -0.12:
			_glow.set_shader_parameter("flick", 1.0)
			_tube_t = _rng.randf_range(6.0, 14.0)
	var y0 := gy + 3.7
	for d: Dictionary in _drips:
		d["t"] = float(d["t"]) + dt
		var t: float = d["t"]
		var mi: MeshInstance3D = d["mi"]
		var fall := 0.42
		if t < fall:
			mi.visible = true
			var yy := lerpf(y0, gy + 0.05, (t / fall) * (t / fall))
			mi.global_position = Vector3(d["x"], yy, d["z"])
			var cam := get_viewport().get_camera_3d()
			if cam:
				mi.look_at(Vector3(cam.global_position.x, yy, cam.global_position.z), Vector3.UP)
		else:
			mi.visible = false
		if t > float(d["period"]):
			d["t"] = 0.0
