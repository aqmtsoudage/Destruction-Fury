class_name StadeDecor
extends Node3D
## Stade « Sous les projecteurs » : une soirée de derby, juste avant le départ. Construit par ArenaDecor au Stade
## seulement (aucune autre arène ne l'utilise ; le Stade XL supprimé n'y passe pas).
## - périmètre : muret en béton repeint et caoutchouc dans les virages (Arena._build_wall), grillage rigide sur le
##   muret, portail fermé du tunnel des stands (la collision du mur reste continue : rien ne ressemble à une sortie) ;
## - repère : tunnel des stands au milieu de la tribune principale (+z, face à la grille de départ), éclairé en
##   ambre, avec une ambulance garée derrière le portail et deux mécaniciens ; bâche du club sur le linteau ; vieux
##   tableau de score à plaques au bord du deuxième étage ;
## - deuxième étage raide (UN rangs), public du haut en bandes texturées ; sponsors inventés sur le muret et l'étage ;
## - fanions qui battent à des rythmes différents sur les rambardes ;
## - lumière : flaque ambrée du tunnel sur le virage (vraie lumière en High et xHigh), voile de poussière très léger
##   au-dessus de la terre, que les projecteurs révèlent (rien à moins de 8 m de la caméra : un adversaire reste net).
## Même construction que le bloc « stade » de docs/index.html (STD). Aspect seulement : tracé, adhérence et dégâts
## ne changent pas.

const TW := 4.6             # demi-largeur du tunnel des stands (m)
const TH := 3.3             # hauteur libre du tunnel au-dessus de la coursive (BANK)
const CUT := 3.35           # gradins ouverts au-dessus du tunnel jusqu'à BANK + CUT (trois premiers rangs)
const NL := 7              # rangs du bas détaillés ; les suivants et tout l'étage sont des bandes de public
const UN := 14             # deuxième étage : rangs, profondeur et hauteur d'un rang (m)
const UD := 1.1
const UR := 0.9
const LAND := 4.2           # profondeur du linteau : le 4e rang reprend derrière lui
const PENNANT := preload("res://shaders/stade_pennant.gdshader")
const HAZE := preload("res://shaders/stade_haze.gdshader")
const POOL := preload("res://shaders/light_pool.gdshader")
const TUNNEL := preload("res://shaders/stade_tunnel.gdshader")

var decor: ArenaDecor
var arena: Arena
var _ut := 0.0
var _time_mats: Array[ShaderMaterial] = []
var _beacons: Array[StandardMaterial3D] = []
var _amber: Array[StandardMaterial3D] = []
var _pool_mat: ShaderMaterial
var _lamp: OmniLight3D
var _haze: Array[MeshInstance3D] = []
var _tun_mat: ShaderMaterial


## Vrai dans l'ouverture du portail des stands (muret remplacé par le portail ; la collision reste).
static func in_gate(x: float, z: float) -> bool:
	return z > 40.0 and absf(x) < TW


## Vrai au-dessus du tunnel, dans la tribune principale (gradins ouverts, pas de siège ni de spectateur).
static func in_tunnel(x: float, z: float) -> bool:
	return z > 40.0 and absf(x) < TW + 0.35


## Hasard fixe (même formule que h1 du bloc « stade » de docs/index.html) : 0 à 1.
static func h1(i: float, k: float) -> float:
	return fposmod(sin(i * 12.9898 + k * 78.233) * 43758.5453, 1.0)


## Couleur (linéaire) du tronçon i du muret : béton, panneaux repeints de teintes voisines, vieux rouge brique,
## traces sombres de pare-chocs ; caoutchouc noir dans les virages (corner).
static func wall_color(_x: float, _z: float, i: int, corner: bool) -> Color:
	if corner:
		return ArenaDecor.srgb(0x232120 if i % 2 == 0 else 0x2e2b28)
	var h := h1(i, 3.0)
	var c := ArenaDecor.srgb(0x8b877e)
	if h < 0.16:
		c = ArenaDecor.srgb(0x6e3a30)          # vieille peinture rouge brique
	elif h < 0.34:
		c = ArenaDecor.srgb(0xa29d92)          # pan repeint plus clair
	elif h < 0.42:
		c = ArenaDecor.srgb(0x5d6a5f)          # vert de la buvette, passé
	c *= 0.9 + 0.16 * h1(i, 7.0)
	if h1(i, 11.0) < 0.22:
		c *= 0.7                               # frottements de pare-chocs
	return c


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	arena = p_decor.arena
	name = "StadeProjecteurs"


func _ready() -> void:
	_build_fence()
	_build_tunnel()
	_build_gate()
	_build_crew()
	_build_tarp()
	_build_tiers()
	_build_sponsors()
	_build_scoreboard()
	_build_pennants()
	_build_glow()
	_build_haze()


func _process(dt: float) -> void:
	_ut += dt
	for m in _time_mats:
		m.set_shader_parameter("t", _ut)
	# Gyrophares de l'ambulance au repos : une respiration lente, pas de stroboscope.
	var b := 0.25 + 0.75 * pow(0.5 + 0.5 * sin(_ut * 2.6), 3.0)
	for m in _beacons:
		m.emission_energy_multiplier = 0.4 + 1.8 * b


## Nuit : tunnel et flaque ambrée un peu plus forts (le reste est réglé par ArenaDecor et Weather).
func set_night(on: bool) -> void:
	for m in _amber:
		m.emission_energy_multiplier = 1.7 if on else 1.3
	if _pool_mat:
		_pool_mat.set_shader_parameter("strength", 0.85 if on else 0.7)
	if _tun_mat:
		_tun_mat.set_shader_parameter("k", 2.4 if on else 2.0)
	if _lamp:
		_lamp.light_energy = 3.2 if on else 2.4


# ---------------------------------------------------------------- outils

func _node(mesh: Mesh, m: Material, shadows := false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


## Boîte [x0, x1] × [y0, y1] × [z0, z1] ajoutée à la liste de triangles colorés out.
static func _bx(out: Array, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, hex: int, a := 0.0) -> void:
	ParkingZone._box_tris(Vector3((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), Vector3(x1 - x0, y1 - y0, z1 - z0), a, ArenaDecor.srgb(hex), out)


func _vcol(rough: float) -> ShaderMaterial:
	return ArenaDecor.grime(0xffffff, rough, 0.9, 0.24, 0.7, true, true)


## Matériau du tunnel et de ses occupants (stade_tunnel.gdshader) : éclairés par les réglettes ambrées.
func _tunnel_mat() -> ShaderMaterial:
	if _tun_mat == null:
		_tun_mat = ShaderMaterial.new()
		_tun_mat.shader = TUNNEL
		_tun_mat.set_shader_parameter("z0", arena.data.half_z + decor.D0)
		_tun_mat.set_shader_parameter("z1", arena.data.half_z + decor.D1)
	return _tun_mat


func _tex_mat(path: String, rough := 0.85, alpha := false) -> StandardMaterial3D:
	var m := ArenaDecor.std()
	m.albedo_texture = load(path) as Texture2D
	m.roughness = rough
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if alpha:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## Quad vertical de largeur w, de y0 à y1, centré en (x, z), tourné vers l'arène (normale −n).
func _quad(m: Material, x: float, z: float, w: float, y0: float, y1: float, yaw: float) -> MeshInstance3D:
	var q := QuadMesh.new()
	q.size = Vector2(w, y1 - y0)
	var mi := _node(q, m)
	mi.position = Vector3(x, (y0 + y1) * 0.5, z)
	mi.rotation.y = yaw
	return mi


# ---------------------------------------------------------------- grillage et portail

## Grillage rigide sur le muret (texture du Parking, partagée sans modification), poteaux tous les 3 m, lisse haute.
func _build_fence() -> void:
	var pts := arena.wall_points()
	var top := arena.data.bank + Arena.WALL_H
	var m := _tex_mat("res://assets/textures/zone_fence.png", 0.6)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.5
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.metallic = 0.3
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var posts: Array = []
	var rail: Array = []
	var u := 0.0
	var acc := 0.0
	for i in pts.size():
		var p0 := pts[i]
		var p1 := pts[(i + 1) % pts.size()]
		var seg := p0.distance_to(p1)
		var mid := (p0 + p1) * 0.5
		if seg < 0.01 or in_gate(mid.x, mid.y):
			u += seg
			continue
		var a := p0 + arena.sdf_normal(p0.x, p0.y) * 0.55
		var b := p1 + arena.sdf_normal(p1.x, p1.y) * 0.55
		var v := [Vector3(a.x, top, a.y), Vector3(b.x, top, b.y), Vector3(b.x, top + 2.2, b.y), Vector3(a.x, top + 2.2, a.y)]
		var t := [Vector2(u / 2.5, 1.0), Vector2((u + seg) / 2.5, 1.0), Vector2((u + seg) / 2.5, 0.0), Vector2(u / 2.5, 0.0)]
		for k in [0, 2, 1, 0, 3, 2]:
			st.set_uv(t[k])
			st.add_vertex(v[k])
		acc += seg
		if acc >= 3.0:
			acc = 0.0
			posts.append(Vector3(a.x, top + 1.15, a.y))
		ParkingZone._box_tris(Vector3((a.x + b.x) * 0.5, top + 2.22, (a.y + b.y) * 0.5), Vector3(seg + 0.04, 0.08, 0.06),
			atan2(-(b.y - a.y), b.x - a.x), ArenaDecor.srgb(0x46524a), rail)
		u += seg
	_node(st.commit(), m)
	var pb := BoxMesh.new()
	pb.size = Vector3(0.08, 2.3, 0.08)
	var mm := decor._multimesh(pb, ArenaDecor.mat(0x46524a, 0.55, 0.4, false), posts.size())
	for i in posts.size():
		mm.set_instance_transform(i, Transform3D(Basis(), posts[i]))
	_node(ArenaDecor._flat_mesh(rail), _vcol(0.6))


## Portail du tunnel : deux vantaux d'acier gris-vert pleins de grillage, fermés par une chaîne, entre deux piliers
## de béton dans l'alignement du muret (rien ne dépasse côté piste).
func _build_gate() -> void:
	var AZ := arena.data.half_z
	var B := arena.data.bank
	var y0 := B - 0.3
	var y1 := B + Arena.WALL_H + 2.2
	var z := AZ + 0.32
	var tris: Array = []
	for s in [-1.0, 1.0]:
		var lo0: float = minf(s * (TW - 0.3), s * (TW + 1.1))
		_bx(tris, lo0, lo0 + 1.4, y0, y1 + 0.15, AZ, AZ + 0.7, 0x77736b)   # piliers (ils couvrent la fin du muret)
		var xa: float = s * 0.04
		var xb: float = s * (TW - 0.3)
		var lo := minf(xa, xb)
		var hi := maxf(xa, xb)
		for yy in [y0 + 0.15, y0 + 1.6, y1 - 0.06]:
			_bx(tris, lo, hi, yy - 0.06, yy + 0.06, z - 0.05, z + 0.05, 0x3c4a42)          # traverses
		for xx in [lo, hi]:
			_bx(tris, xx - 0.06, xx + 0.06, y0 + 0.1, y1, z - 0.05, z + 0.05, 0x3c4a42)     # montants
	# Chaîne et cadenas au milieu, plaque « accès stands ».
	_bx(tris, -0.12, 0.12, y0 + 1.45, y0 + 1.75, z - 0.12, z - 0.05, 0x1a1a18)
	_bx(tris, -0.55, 0.55, y0 + 2.0, y0 + 2.45, z - 0.1, z - 0.06, 0xb9b09a)
	_node(ArenaDecor._flat_mesh(tris), _vcol(0.55), true)
	var m := _tex_mat("res://assets/textures/zone_fence.png", 0.6)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.5
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.uv1_scale = Vector3(2.0 * (TW - 0.3) / 2.5, (y1 - y0) / 2.0, 1.0)
	_quad(m, 0.0, z, 2.0 * (TW - 0.3), y0 + 0.1, y1, PI)


# ---------------------------------------------------------------- tunnel des stands

## Tunnel sous la tribune principale : sol, murs peints en deux tons, plafond, linteau et piliers ; fond ambré (les
## stands éclairés au bout), réglettes au plafond. ArenaDecor ouvre les trois premiers rangs au-dessus de lui.
func _build_tunnel() -> void:
	var AZ := arena.data.half_z
	var B := arena.data.bank
	var D0 := decor.D0
	var DB := decor.D1
	var z0 := AZ + D0 - 0.35
	var z1 := AZ + DB - 0.2
	var top := B + TH
	var tris: Array = []
	_bx(tris, -TW, TW, B - 0.12, B + 0.02, AZ + 0.7, z1, 0x7d776c)                              # sol
	_bx(tris, -TW - 0.4, TW + 0.4, top, decor.H0 + 3.0 * decor.TR, z0, AZ + D0 + LAND, 0x7a766e)   # linteau et palier
	_bx(tris, -TW - 0.4, TW + 0.4, top, top + 0.25, AZ + D0 + LAND, z1, 0x8a8478)            # plafond
	for s in [-1.0, 1.0]:
		var xp: float = s * (TW + 0.2)
		_bx(tris, xp - 0.2, xp + 0.2, B, top, z0, z0 + 0.7, 0x77736b)   # piliers du portique
		var xi: float = s * (TW + 0.2)
		_bx(tris, xi - 0.2, xi + 0.2, B, B + 1.3, z0 + 0.7, z1, 0x567a62)                   # soubassement vert
		_bx(tris, xi - 0.2, xi + 0.2, B + 1.3, top, z0 + 0.7, z1, 0xa39c8e)                 # mur
	# Caisse à outils, bidons, roues de rechange contre le mur ouest du tunnel.
	_bx(tris, -TW + 0.1, -TW + 1.1, B, B + 0.95, AZ + D0 + 2.2, AZ + D0 + 2.8, 0x6a2a22)
	for k in 3:
		_bx(tris, -TW + 0.15 + k * 0.32, -TW + 0.42 + k * 0.32, B, B + 0.45, AZ + D0 + 3.3, AZ + D0 + 3.5, 0x3d4a2e)
	_node(ArenaDecor._flat_mesh(tris), _tunnel_mat(), true)
	# Fond ambré : la lumière des stands au bout du tunnel.
	var back := ArenaDecor.emissive_mat(0xd4772a, 1.0)
	back.albedo_color = ArenaDecor.srgb(0x8a5a2a)
	_amber.append(back)
	_quad(back, 0.0, z1 - 0.05, 2.0 * TW, B, top, PI)
	# Réglettes au plafond.
	var lm := ArenaDecor.emissive_mat(0xffc27a, 2.0)
	_amber.append(lm)
	var lb := BoxMesh.new()
	lb.size = Vector3(1.4, 0.08, 0.22)
	for k in 4:
		var mi := _node(lb, lm)
		mi.position = Vector3(0.0, top - 0.06, AZ + D0 + 1.0 + k * 4.2)


## Ambulance garée dans le tunnel, nez vers le portail, et deux mécaniciens en bleu de travail près du portail.
func _build_crew() -> void:
	var AZ := arena.data.half_z
	var B := arena.data.bank
	var D0 := decor.D0
	var cx := 1.7
	var zc := AZ + D0 + 6.4
	var tris: Array = []
	# Fourgon : cellule (3,6 m) et cabine (2 m), caisse crème, bande verte, vitres sombres, roues.
	_bx(tris, cx - 1.02, cx + 1.02, B + 0.45, B + 2.6, zc - 0.6, zc + 3.0, 0xd9d6cc)
	_bx(tris, cx - 1.0, cx + 1.0, B + 0.45, B + 2.0, zc - 2.6, zc - 0.6, 0xd9d6cc)
	_bx(tris, cx - 1.03, cx + 1.03, B + 1.05, B + 1.35, zc - 2.6, zc + 3.0, 0x3d6b4a)
	_bx(tris, cx - 0.92, cx + 0.92, B + 1.42, B + 1.95, zc - 2.62, zc - 2.5, 0x141a1e)   # pare-brise
	for s in [-1.0, 1.0]:
		_bx(tris, cx + s * 1.03 - 0.02, cx + s * 1.03 + 0.02, B + 1.45, B + 1.9, zc - 2.2, zc - 1.1, 0x141a1e)
		for zz in [zc - 1.9, zc + 2.1]:
			_bx(tris, cx + s * 0.92 - 0.14, cx + s * 0.92 + 0.14, B, B + 0.72, zz - 0.36, zz + 0.36, 0x161514)
	# Mécaniciens : bleu de travail, bandes claires, têtes ; une caisse à outils roulante entre eux.
	for k in 2:
		var x := -1.6 + k * 1.3
		var z := AZ + D0 + 1.1 + k * 0.5
		_bx(tris, x - 0.22, x + 0.22, B, B + 1.45, z - 0.15, z + 0.15, 0x22304a)
		_bx(tris, x - 0.23, x + 0.23, B + 0.9, B + 0.98, z - 0.16, z + 0.16, 0xa8aca4)
		_bx(tris, x - 0.12, x + 0.12, B + 1.47, B + 1.75, z - 0.11, z + 0.11, 0xb88a66)
	_bx(tris, -1.1, -0.5, B, B + 0.8, AZ + D0 + 1.5, AZ + D0 + 1.9, 0x5a2a24)
	_node(ArenaDecor._flat_mesh(tris), _tunnel_mat(), true)
	var bm := ArenaDecor.emissive_mat(0x3a6cff, 1.0)
	_beacons.append(bm)
	var bb := BoxMesh.new()
	bb.size = Vector3(1.2, 0.14, 0.26)
	var mi := _node(bb, bm)
	mi.position = Vector3(cx, B + 2.67, zc - 0.4)


## Bâche du club tendue sur le linteau du tunnel.
func _build_tarp() -> void:
	var AZ := arena.data.half_z
	var B := arena.data.bank
	var m := _tex_mat("res://assets/textures/stade_bache.png", 0.9)
	_quad(m, 0.0, AZ + decor.D0 - 0.4, 8.6, B + TH + 0.4, B + TH + 2.55, PI)


## Haut des tribunes : une bande de public opaque par rang (texture stade_foule.png, 4 rangs différents, escaliers
## alignés d'un rang à l'autre), à la place de milliers de sièges et de spectateurs : un maillage, un appel de dessin.
## Rangs du bas à partir de NL, puis le deuxième étage ; de plus en plus sombres en montant (hors des projecteurs).
func _build_tiers() -> void:
	var ref := decor.ring(decor.DB + 0.25)
	var tot: float = ref[ref.size() - 1][4]
	var nb := int(tot / 14.0)                       # une bande de 14 m par escalier (même pas qu'ArenaDecor._aisle_init)
	var rows: Array = []
	for t in range(NL, decor.NT):
		rows.append([decor.D0 + (t + 1) * decor.TD - 0.05, decor.H0 + t * decor.TR, decor.TR, lerpf(0.62, 0.42, float(t - NL) / (decor.NT - NL))])
	for t in UN:
		rows.append([decor.U0 + (t + 1) * UD - 0.05, decor.HU + t * UR, UR, lerpf(0.6, 0.16, float(t) / (UN - 1))])
	var v := PackedVector3Array()
	var nn := PackedVector3Array()
	var uv := PackedVector2Array()
	var col := PackedColorArray()
	var idx := PackedInt32Array()
	for q in rows.size():
		var r := decor.ring(rows[q][0])
		var h: float = rows[q][1]
		var c := Color(rows[q][3], rows[q][3], rows[q][3])
		var v0 := float((q * 3) % 4) * 0.25
		var b := v.size()
		for i in r.size():
			var n := Vector3(-float(r[i][2]), 0.6, -float(r[i][3])).normalized()
			var u := float(ref[i][4]) / tot * nb
			for e in 2:
				v.append(Vector3(r[i][0], h + e * float(rows[q][2]), r[i][1]))
				nn.append(n)
				uv.append(Vector2(u, v0 + (0.245 if e == 0 else 0.005)))
				col.append(c)
			if i > 0:
				var p := b + (i - 1) * 2
				idx.append_array([p, p + 1, p + 2, p + 2, p + 1, p + 3])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nn
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var m := _tex_mat("res://assets/textures/stade_foule.png", 1.0)
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_node(mesh, m)
	# Giron des rangs de l'étage (vu d'en haut), dessous, mur de la coursive et son filet de lumière.
	var tr: Array = []
	for t in UN:
		tr.append([[decor.U0 + t * UD, decor.HU + t * UR], [decor.U0 + (t + 1) * UD, decor.HU + t * UR]])
	decor.sweep(tr, ArenaDecor.sm(0x1a1c22, 0.95), 4.0)
	var y := decor.HU - 1.5
	decor.sweep([[[decor.U0, y], [decor.DB, y]], [[decor.D1, decor.H1], [decor.D1, y]]], ArenaDecor.sm(0x262320, 0.95), 4.0)
	var lm := ArenaDecor.emissive_mat(0xffb060, 1.2)
	_amber.append(lm)
	decor.sweep([[[decor.D1 - 0.06, y - 0.3], [decor.D1 - 0.06, y - 0.12]]], lm, 4.0)


## Sponsors inventés sur les bords de la piste : panneaux de 4 m peints sur le muret (un sur six manque, béton nu) et
## bandeau continu sur le bord du deuxième étage. Visuel seulement, à 6 cm du mur : rien n'accroche les roues.
func _build_sponsors() -> void:
	var m := _tex_mat("res://assets/textures/stade_spon.png", 0.75)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	var pts := arena.wall_points()
	pts.append(pts[0])
	var acc := PackedFloat32Array([0.0])
	for i in range(1, pts.size()):
		acc.append(acc[i - 1] + pts[i].distance_to(pts[i - 1]))
	var tot := acc[acc.size() - 1]
	var n := int(tot / 4.0)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var j := 0
	var y0 := arena.data.bank + 0.1
	for k in n:
		var q := PackedVector2Array()
		var ok := h1(k, 5.0) > 0.16
		for e in 5:
			var s := minf((k + 0.02 + e * 0.24) * tot / n, tot - 0.001)
			while j < acc.size() - 2 and acc[j + 1] < s:
				j += 1
			var p := pts[j].lerp(pts[j + 1], (s - acc[j]) / maxf(acc[j + 1] - acc[j], 0.001))
			if p.y > 40.0 and absf(p.x) < TW + 1.3:
				ok = false
			q.append(p - arena.sdf_normal(p.x, p.y) * 0.06)
		if not ok:
			continue
		var u0 := float((k * 3) % 4) * 0.25
		for e in 4:
			var a := q[e]
			var b := q[e + 1]
			var ua := u0 + 0.0625 * e
			var ub := ua + 0.0625
			var V := [Vector3(a.x, y0, a.y), Vector3(b.x, y0, b.y), Vector3(b.x, y0 + 0.86, b.y), Vector3(a.x, y0 + 0.86, a.y)]
			var U := [Vector2(ua, 1.0), Vector2(ub, 1.0), Vector2(ub, 0.0), Vector2(ua, 0.0)]
			st.set_normal(Vector3(-arena.sdf_normal(a.x, a.y).x, 0.0, -arena.sdf_normal(a.x, a.y).y))
			for i in [0, 1, 2, 0, 2, 3]:
				st.set_uv(U[i])
				st.add_vertex(V[i])
	_node(st.commit(), m)
	var r := _tex_mat("res://assets/textures/stade_spon.png", 0.75)
	r.cull_mode = BaseMaterial3D.CULL_DISABLED
	r.uv1_scale = Vector3(1.0, -1.0, 1.0)
	r.emission_enabled = true
	r.emission_texture = r.albedo_texture
	r.emission_energy_multiplier = 0.12
	decor.sweep([[[decor.U0 - 0.02, decor.HU - 1.5], [decor.U0 - 0.02, decor.HU + 0.2]]], r, 27.2)


## Vieux tableau de score à plaques accroché au bord du deuxième étage, au-dessus du tunnel : vu de toute l'arène et de
## la grille de départ. Trois lampes à abat-jour l'éclairent ; il ne projette pas d'ombre sur la piste.
func _build_scoreboard() -> void:
	var z := arena.data.half_z + decor.U0 - 0.9
	var yb := decor.HU - 1.9
	var W := 8.6
	var H := 8.6
	var tris: Array = []
	_bx(tris, -W - 0.2, W + 0.2, yb - 0.2, yb + H + 0.2, z + 0.02, z + 0.75, 0x18261f)      # caisson
	for k in 3:
		var x := (k - 1) * 5.6
		_bx(tris, x - 0.5, x + 0.5, yb + H + 0.45, yb + H + 0.68, z - 0.9, z - 0.2, 0x2a2b2c)  # abat-jour
		_bx(tris, x - 0.05, x + 0.05, yb + H + 0.1, yb + H + 0.5, z - 0.3, z + 0.1, 0x2a2b2c)
	_node(ArenaDecor._flat_mesh(tris), _vcol(0.6))
	var m := _tex_mat("res://assets/textures/stade_score.png", 0.7)
	m.emission_enabled = true
	m.emission_texture = m.albedo_texture
	m.emission_energy_multiplier = 0.45
	m.disable_receive_shadows = true
	_quad(m, 0.0, z - 0.01, 2.0 * W, yb, yb + H, PI)
	var lm := ArenaDecor.emissive_mat(0xffe2b0, 2.4)
	_amber.append(lm)
	var lb := BoxMesh.new()
	lb.size = Vector3(0.8, 0.05, 0.5)
	for k in 3:
		_node(lb, lm).position = Vector3((k - 1) * 5.6, yb + H + 0.43, z - 0.55)


## Fanions : guirlandes sur les rambardes des deux grandes tribunes (±z), triangles de toile aux couleurs du club,
## chacun à son rythme (stade_pennant.gdshader).
func _build_pennants() -> void:
	var AZ := arena.data.half_z
	var y := decor.H0 + 1.04
	var tri := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.17, 0.0, 0.0), Vector3(0.17, 0.0, 0.0), Vector3(0.0, -0.46, 0.0)])
	arr[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK])
	tri.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var COL := [0x7a2e26, 0xd6cbb0, 0x2f4a3a, 0x3d5672, 0x9a7a2e]
	var xf: Array[Transform3D] = []
	var cols: Array[Color] = []
	for sz in [-1.0, 1.0]:
		var z: float = sz * (AZ + decor.D0 + 0.02)
		var x := -56.0
		var k := 0
		while x < 56.0:
			if not (sz > 0.0 and absf(x) < TW + 1.0):
				var sag := 0.25 * (1.0 - pow(fposmod(x + 56.0, 8.0) / 4.0 - 1.0, 2.0))
				xf.append(Transform3D(Basis(Vector3.UP, 0.0 if sz < 0.0 else PI), Vector3(x, y - sag, z)))
				cols.append(ArenaDecor.srgb(COL[k % COL.size()]))
			x += 0.62
			k += 1
	var m := ShaderMaterial.new()
	m.shader = PENNANT
	_time_mats.append(m)
	var mm := decor._multimesh(tri, m, xf.size(), true)
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
		mm.set_instance_color(i, cols[i])


## Lumière ambrée du tunnel sur le virage, devant le portail : une flaque peinte qui épouse le relief (toutes
## qualités) ; en High et xHigh, une vraie lumière sans ombre à la bouche du tunnel.
func _build_glow() -> void:
	var AZ := arena.data.half_z
	var B := arena.data.bank
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var R := 10.0
	var n := 14
	for j in n:
		for i in n:
			var q := []
			for c in [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]]:
				var u := float(c[0]) / n
				var v := float(c[1]) / n
				var x := (u - 0.5) * 2.0 * R
				var z := AZ + 0.2 - v * R
				q.append([Vector3(x, arena.height_at(x, z) + 0.04, z), Vector2(u, 0.5 + v * 0.5)])
			for k in [0, 2, 1, 0, 3, 2]:
				st.set_uv(q[k][1])
				st.add_vertex(q[k][0])
	_pool_mat = ShaderMaterial.new()
	_pool_mat.shader = POOL
	_pool_mat.set_shader_parameter("col", Color(1.0, 0.62, 0.28))
	_pool_mat.set_shader_parameter("strength", 0.7)
	_node(st.commit(), _pool_mat)
	if decor.hq:
		_lamp = OmniLight3D.new()
		_lamp.light_color = Weather.lin(0xffa456)
		_lamp.light_energy = 2.4
		_lamp.omni_range = 16.0
		_lamp.omni_attenuation = 1.2
		_lamp.shadow_enabled = false
		_lamp.position = Vector3(0.0, B + 2.4, AZ + decor.D0 + 1.0)
		add_child(_lamp)


## Voile de poussière au-dessus de la terre, que les projecteurs révèlent : deux nappes (une en Low et Standard)
## additives, très légères, qui dérivent ; effacées près de la caméra et au pied des murs.
func _build_haze() -> void:
	var AX := arena.data.half_x - 7.0
	var AZ := arena.data.half_z - 7.0
	var ys := [1.1, 2.9] if decor.hq else [1.6]
	for k in ys.size():
		var pm := PlaneMesh.new()
		pm.size = Vector2(2.0 * AX, 2.0 * AZ)
		var m := ShaderMaterial.new()
		m.shader = HAZE
		m.set_shader_parameter("k", 0.75 if decor.hq else 1.0)
		m.set_shader_parameter("seed", float(k) * 7.3)
		_time_mats.append(m)
		var mi := _node(pm, m)
		mi.position = Vector3(0.0, ys[k], 0.0)
		_haze.append(mi)
