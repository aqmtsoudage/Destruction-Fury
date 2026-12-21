class_name Arena
extends Node3D
## Arène : sol (maillage + collision) construit à partir d'un terrain précalculé (ArenaData),
## mur d'enceinte, structures du Skatepark, puis décor et public (ArenaDecor) et accessoires
## (bottes de paille et plots, ArenaProps).
## Les 8 arènes : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking, City, Champ de maïs
## (assets/arenas/*.tres, générés par tools/gen_arenas.py).
##
## Le jeu interroge l'arène avec : height_at(x, z), mud_at(x, z), tar_at(x, z), sdf(x, z),
## rut_at(x, z) ; scorch(pos, r) brûle le sol (explosions, moteurs en feu…).
## Sol : peinture précalculée (tools/gen_ground.py) + traces du match (GroundMarks), touffes
## d'herbe et cailloux (ArenaGrass), ombres de contact des voitures.

const WALL_H := 1.0         # hauteur du mur au-dessus du virage relevé (m)
const WALL_COL_H := 6.0     # hauteur du mur invisible qui retient les voitures qui sautent (m)

const FILES := ["stade", "clairiere", "skatepark", "dome", "stade_xl", "casse", "parking", "city", "mais"]
const TITLES := ["Stade", "Clairière", "Skatepark", "Dôme", "Stade XL", "Casse auto", "Parking", "City", "Champ de maïs"]
enum { STADE, CLAIRIERE, SKATEPARK, DOME, STADE_XL, CASSE, PARKING, CITY, MAIS }
## Arènes proposées dans les menus. Le Stade XL (4) a été supprimé : son numéro reste réservé
## pour ne pas décaler les autres (sauvegardes, multijoueur).
const KINDS := [STADE, CLAIRIERE, SKATEPARK, DOME, CASSE, PARKING, CITY, MAIS]

## Zones de maïs du Champ de maïs (mêmes valeurs que tools/gen_arenas.py) :
## [centre x, centre z, demi-largeur x, demi-largeur z].
const CORN := [[-30.0, 0.0, 9.0, 14.0], [30.0, 0.0, 9.0, 14.0], [0.0, 20.0, 12.0, 6.0], [0.0, -20.0, 12.0, 6.0],
	[-72.0, 42.0, 12.0, 9.0], [72.0, 42.0, 12.0, 9.0], [-72.0, -42.0, 12.0, 9.0], [72.0, -42.0, 12.0, 9.0]]


## Mare du Champ de maïs (même valeur que POND de tools/gen_arenas.py) : centre x, z et rayon moyen.
const POND := [48.0, -16.0, 2.0]
## Garage : place du véhicule exposé (au centre, sauf dans le Champ de maïs où se dresse la grange).
const SHOW_MAIS := Vector2(0.0, -44.0)


## Distance (m, négative dedans) au bord de la mare : environ 4 m de large, bord irrégulier.
static func pond_edge(x: float, z: float) -> float:
	var dx: float = x - POND[0]
	var dz: float = z - POND[1]
	var th := atan2(dz, dx)
	var R: float = POND[2] * (1.0 + 0.16 * sin(3.0 * th + 0.8) + 0.09 * sin(5.0 * th + 2.1) + 0.05 * sin(7.0 * th + 0.3))
	return sqrt(dx * dx + dz * dz) - R


## Place du véhicule exposé au garage.
func show_pos() -> Vector2:
	return SHOW_MAIS if kind == MAIS else Vector2.ZERO


## Distance (m, négative dedans) au bord de la zone de maïs i : un carré arrondi dont le bord ondule
## (somme de sinus). Même formule que corn_edge de tools/gen_arenas.py.
static func corn_edge(i: int, x: float, z: float) -> float:
	var c: Array = CORN[i]
	var u: float = (x - c[0]) / c[2]
	var v: float = (z - c[1]) / c[3]
	var th := atan2(v, u)
	var r := pow(u * u * u * u + v * v * v * v, 0.25)
	var ph := i * 2.39 + 0.7
	var R := 0.95 + 0.11 * sin(3.0 * th + ph) + 0.06 * sin(5.0 * th + 2.0 * ph) + 0.03 * sin(8.0 * th + 3.0 * ph)
	return (r / R - 1.0) * minf(c[2], c[3])


## Décalage en z (m) des rangs de la zone i à l'abscisse x : les rangs serpentent.
static func corn_row(i: int, x: float) -> float:
	var ph := i * 2.39 + 0.7
	return 0.9 * sin(x * 0.11 + ph) + 0.4 * sin(x * 0.27 + 2.0 * ph)

## Ponts du Skatepark (mêmes valeurs que tools/gen_arenas.py) : axe, décalage, centre, hauteur du
## tablier H, demi-largeur w2, talus sw, demi-longueur du tablier dl, piles.
const BRIDGES := [
	{"ax": "x", "o": 0.0, "c": 0.0, "H": 5.0, "w2": 4.5, "dl": 26.0, "pil": [-13.0, 0.0, 13.0]},
	{"ax": "z", "o": 0.0, "c": 76.0, "H": 4.2, "w2": 4.0, "dl": 18.0, "pil": [-9.0, 0.0, 9.0]},
	{"ax": "z", "o": 0.0, "c": -76.0, "H": 4.2, "w2": 4.0, "dl": 18.0, "pil": [-9.0, 0.0, 9.0]},
]

## Piles d'épaves de la Casse auto : [x, z, angle, nombre d'épaves empilées].
const STACKS := [
	[-17.0, -11.9, 0.3, 3], [17.0, 11.9, 0.3, 3], [-17.0, 13.6, -0.5, 2], [17.0, -13.6, -0.5, 2],
	[0.0, -20.4, 1.57, 3], [0.0, 20.4, 1.57, 3], [-30.6, 7.65, 1.2, 2], [30.6, -7.65, 1.2, 2],
	[-54.4, 17.0, 0.0, 3], [54.4, -17.0, 0.0, 3], [-25.5, -35.7, 0.0, 2], [25.5, 35.7, 0.0, 2],
]
const STACK_H := 0.78       # hauteur d'une épave aplatie (m)

var data: ArenaData
var kind := STADE
## Casse auto de nuit, variante « après la pluie » : sol détrempé, hangar éclairé, terrasses de carcasses
## (voir CasseNight). Aspect seulement : tracé, collisions, adhérence, dégâts et sons ne changent pas.
var after_rain := false
## Ponts de l'arène (Skatepark), vide ailleurs.
var bridges: Array = []
## Obstacles fixes que l'IA contourne (Casse auto, Parking) : Vector3(x, z, rayon).
var obstacles: Array[Vector3] = []
## Maïs du Champ de maïs (null ailleurs).
var corn: ArenaCorn
var decor: ArenaDecor
var ground_mat: ShaderMaterial
var props: ArenaProps
var marks: GroundMarks          # traces, ornières, brûlures et ombres de contact du match
var grass: ArenaGrass
var ground_body: StaticBody3D   # collision du sol (les roues s'enfoncent dans les ornières)


## Numéro d'arène valide : le Stade remplace un numéro inconnu ou le Stade XL supprimé.
static func valid(k: int) -> int:
	return k if KINDS.has(k) else STADE


## Choisit l'arène. À appeler avant add_child().
func setup(p_kind: int) -> void:
	kind = valid(p_kind)
	after_rain = kind == CASSE and Weather.wants_night()
	bridges = BRIDGES if kind == SKATEPARK else []
	data = load("res://assets/arenas/%s.tres" % FILES[kind])
	name = TITLES[kind]


func _ready() -> void:
	if data == null:
		setup(kind)
	_build_ground()
	_build_wall()
	if not bridges.is_empty():
		_build_bridges()
	if kind == CASSE:
		_build_stacks()
	if kind == PARKING:
		_build_islands()
	if kind == MAIS:
		corn = ArenaCorn.new(self)
		add_child(corn)
		_build_pond()
	decor = ArenaDecor.new(self)
	add_child(decor)
	props = ArenaProps.new(self)
	add_child(props)
	grass = ArenaGrass.new(self)
	add_child(grass)


## Eau de la mare : un plan au bord irrégulier (bord de pond_edge, 15 cm plus large), posé 8 cm
## sous le point le plus bas du bord. Eau trouble, brun-vert, qui reflète un peu le ciel.
func _build_pond() -> void:
	var lvl := 1e9
	var n := 40
	for i in n:
		var a := TAU * i / n
		var x: float = POND[0] + cos(a) * 3.0
		var z: float = POND[1] + sin(a) * 3.0
		# Point du bord sur ce rayon (la mare est étoilée autour de son centre).
		var r := 0.5
		while r < 4.0 and pond_edge(POND[0] + cos(a) * r, POND[1] + sin(a) * r) < 0.0:
			r += 0.05
		lvl = minf(lvl, height_at(POND[0] + cos(a) * r, POND[1] + sin(a) * r))
	lvl -= 0.08
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring: Array = []
	for i in n:
		var a := TAU * i / n
		var r := 0.5
		while r < 4.0 and pond_edge(POND[0] + cos(a) * r, POND[1] + sin(a) * r) < 0.0:
			r += 0.05
		ring.append(Vector3(cos(a) * (r + 0.15), 0.0, sin(a) * (r + 0.15)))
	for i in n:
		for v in [Vector3.ZERO, ring[(i + 1) % n], ring[i]]:
			st.set_normal(Vector3.UP)
			st.add_vertex(v)
	var mi := MeshInstance3D.new()
	mi.name = "Mare"
	mi.mesh = st.commit()
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.11, 0.14, 0.1, 0.82)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.roughness = 0.06
	m.metallic = 0.35
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = Vector3(POND[0], lvl, POND[1])
	add_child(mi)


## Le public s'agite : à appeler à chaque gros choc (0 à 1).
func cheer(amount: float) -> void:
	if amount >= 0.8:
		Sound.cheer(amount)        # élimination, victoire (le bruit des chocs vient de Sound.crash)
	if decor:
		decor.cheer(amount)


# ---------------------------------------------------------------- requêtes

func height_at(x: float, z: float) -> float:
	var hw := data.height_x
	var fx := clampf((x + data.origin_x) * data.height_res, 0.0, hw - 1.001)
	var fz := clampf((z + data.origin_z) * data.height_res, 0.0, data.height_z - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var k := j * hw + i
	var h := data.height
	return lerpf(lerpf(h[k], h[k + 1], u), lerpf(h[k + hw], h[k + hw + 1], u), v)


func _cell(x: float, z: float) -> int:
	return clampi(floori(z + data.origin_z), 0, data.cells_z - 1) * data.cells_x \
		+ clampi(floori(x + data.origin_x), 0, data.cells_x - 1)


## Proportion de boue (0 = herbe ou goudron, 1 = boue profonde), terre retournée comprise.
func mud_at(x: float, z: float) -> float:
	var c := _cell(x, z)
	return minf(1.0, data.mud[c] + marks.churn[c]) if marks else data.mud[c]


## Profondeur des ornières creusées pendant le match (m).
func rut_at(x: float, z: float) -> float:
	return marks.rut_at(x, z) if marks else 0.0


## Brûle le sol autour de pos sur un rayon r (m) : explosions, moteurs en feu, huile en feu…
func scorch(pos: Vector3, r: float) -> void:
	if marks:
		marks.scorch(pos.x, pos.z, r)


## Efface les traces, ornières, brûlures et la terre retournée (nouveau match d'IA des menus).
func clear_marks() -> void:
	if marks:
		marks.clear()
	if corn:
		corn.reset()


## Hauteur du sol sous un objet à l'altitude y : au Skatepark, le tablier d'un pont compte si
## l'objet est au-dessus (gAt du jeu web).
func ground_y(x: float, z: float, y: float) -> float:
	var h := height_at(x, z)
	for B in bridges:
		var bx: bool = B["ax"] == "x"
		var a: float = (x if bx else z) - B["o"]
		var b: float = (z if bx else x) - B["c"]
		if absf(a) < B["dl"] + 0.05 and absf(b) < B["w2"]:
			return maxf(h, B["H"]) if y > B["H"] - 0.8 else h
	return h


## Bande de goudron au pied du virage relevé, 0 à 1 (bankBand du jeu web).
func bank_band(x: float, z: float) -> float:
	if kind != STADE and kind != STADE_XL:
		return 0.0
	var R := data.corner_r
	var W := lerpf(11.0, 7.5, smoothstep(-6.0, 0.0, absf(x) - (data.half_x - R)) * smoothstep(-6.0, 0.0, absf(z) - (data.half_z - R)))
	return smoothstep(-W - 1.6, -W - 1.0, sdf(x, z))


## Matériau de l'herbe sombre autour de l'arène, avec ses taches de saleté (jeu web).
func outer_ground_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/ground_outer.gdshader")
	return m


## Proportion de goudron (0 à 1).
func tar_at(x: float, z: float) -> float:
	return data.tar[_cell(x, z)]


## Distance signée au bord de l'arène (négative à l'intérieur).
func sdf(x: float, z: float) -> float:
	var r := data.corner_r
	var qx := absf(x) - (data.half_x - r)
	var qz := absf(z) - (data.half_z - r)
	return Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - r


func sdf_normal(x: float, z: float) -> Vector2:
	var e := 0.05
	var n := Vector2(sdf(x + e, z) - sdf(x - e, z), sdf(x, z + e) - sdf(x, z - e))
	return n.normalized() if n.length() > 0.0 else Vector2.ZERO


# ---------------------------------------------------------------- construction

func _build_ground() -> void:
	var hw := data.height_x
	var hh := data.height_z
	var hgt := data.height
	var n := hw * hh
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	verts.resize(n)
	norms.resize(n)
	var step := 1.0 / data.height_res
	for j in hh:
		var z := j * step - data.origin_z
		for i in hw:
			var k := j * hw + i
			var x := i * step - data.origin_x
			verts[k] = Vector3(x, hgt[k], z)
			var hl := hgt[k - 1] if i > 0 else hgt[k]
			var hr := hgt[k + 1] if i < hw - 1 else hgt[k]
			var hd := hgt[k - hw] if j > 0 else hgt[k]
			var hu := hgt[k + hw] if j < hh - 1 else hgt[k]
			norms[k] = Vector3(hl - hr, 2.0 * step, hd - hu).normalized()
	var idx := PackedInt32Array()
	idx.resize((hw - 1) * (hh - 1) * 6)
	var t := 0
	for j in hh - 1:
		for i in hw - 1:
			var a := j * hw + i
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			idx[t] = a
			idx[t + 1] = a + 1
			idx[t + 2] = a + hw
			idx[t + 3] = a + 1
			idx[t + 4] = a + hw + 1
			idx[t + 5] = a + hw
			t += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	# Peinture du sol (couleur, relief) que les traces du match viennent modifier.
	marks = GroundMarks.new()
	marks.setup(self)
	add_child(marks)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/ground.gdshader")
	mat.set_shader_parameter("ground_col", marks.col_tex)
	mat.set_shader_parameter("ground_bump", marks.bump_tex)
	mat.set_shader_parameter("ground_rt", load("res://assets/arenas/ground/%s_rt.webp" % FILES[kind]))
	mat.set_shader_parameter("g_origin", Vector2(data.origin_x, data.origin_z))
	mat.set_shader_parameter("g_size", Vector2(data.cells_x, data.cells_z))
	mat.set_shader_parameter("hq", Quality.hq())
	mat.set_shader_parameter("xq", Quality.xq())     # xHigh : détail du sol en pavage hexagonal
	mat.set_shader_parameter("sand", 1.0 if is_dirt() else 0.0)     # Dôme et Casse auto : terre battue
	if after_rain:
		mat.set_shader_parameter("after_rain", 1.0)
		mat.set_shader_parameter("spill", Vector4(data.half_x - 3.0, 0.0, 22.0, 1.0))   # reflet chaud devant le hangar
	# Réglage Textures : détail de l'atlas 1K, 2K ou 4K, ou détail procédural (« Simples »).
	var tx := clampi(Quality.value("tx"), 0, 3)
	mat.set_shader_parameter("pbr", tx >= 1)
	if tx >= 1:
		var tz: String = ["", "1k", "2k", "4k"][tx]
		mat.set_shader_parameter("atlas_albedo", load("res://assets/textures/ground_a%s.jpg" % tz))
		mat.set_shader_parameter("atlas_normal", load("res://assets/textures/ground_n%s.jpg" % tz))
	else:
		mat.set_shader_parameter("det_tex", load("res://assets/arenas/ground/detail_g.webp"))
		mat.set_shader_parameter("asp_tex", load("res://assets/arenas/ground/detail_a.webp"))
	mat.set_shader_parameter("ripples", load("res://assets/textures/ripples.png"))
	ground_mat = mat
	mesh.surface_set_material(0, mat)

	var mi := MeshInstance3D.new()
	mi.name = "Sol"
	mi.mesh = mesh
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF   # le sol ne projette pas d'ombre
	add_child(mi)

	# Collision : HeightMapShape3D (bien plus léger qu'un maillage de triangles). Ses points
	# sont espacés de 1 m : on double les hauteurs et on réduit le tout de moitié.
	var hm := HeightMapShape3D.new()
	hm.map_width = hw
	hm.map_depth = hh
	var h2 := PackedFloat32Array()
	h2.resize(n)
	for k in n:
		h2[k] = hgt[k] * data.height_res
	hm.map_data = h2
	var body := StaticBody3D.new()
	body.name = "SolCollision"
	var shape := CollisionShape3D.new()
	shape.shape = hm
	var sc := 1.0 / data.height_res
	shape.scale = Vector3(sc, sc, sc)
	body.add_child(shape)
	add_child(body)
	ground_body = body


## Barrière de béton tout autour, posée sur le bord (sdf = 0), peinte en rouge et blanc
## par tronçons de 2 m comme dans le jeu web : 0,7 m d'épaisseur, 1 m au-dessus du virage relevé,
## béton « grime » (ArenaDecor.grime). La collision monte plus haut (mur invisible)
## pour que les voitures qui sautent ne passent pas par-dessus.
func _build_wall() -> void:
	var r := data.corner_r
	var cx := data.half_x - r
	var cz := data.half_z - r
	var pts := PackedVector2Array()
	var corners := [Vector2(cx, cz), Vector2(-cx, cz), Vector2(-cx, -cz), Vector2(cx, -cz)]
	var ns := maxi(12, ceili(r * PI * 0.5 / 2.0))   # environ 2 m par tronçon dans les virages
	for q in 4:
		var c: Vector2 = corners[q]
		for s in ns:
			var ang := (q + float(s) / ns) * PI * 0.5
			pts.append(c + Vector2(cos(ang), sin(ang)) * r)
		# ligne droite jusqu'au virage suivant, découpée en tronçons de 2 m
		var a1 := (q + 1) * PI * 0.5
		var p0: Vector2 = c + Vector2(cos(a1), sin(a1)) * r
		var c1: Vector2 = corners[(q + 1) % 4]
		var p1: Vector2 = c1 + Vector2(cos(a1), sin(a1)) * r
		var k := int(p0.distance_to(p1) / 2.0)
		for i in k:
			pts.append(p0.lerp(p1, float(i) / k))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cst := SurfaceTool.new()
	cst.begin(Mesh.PRIMITIVE_TRIANGLES)
	var th := 0.7
	var top := data.bank + WALL_H
	var ctop := data.bank + WALL_COL_H
	var u := 0.0
	# Couleurs linéaires du jeu web (C3(0xb12a1d) et C3(0xd9d4c8)).
	var red := Color.hex(0xb12a1dff).srgb_to_linear()
	var white := Color.hex(0xd9d4c8ff).srgb_to_linear()
	if after_rain:          # barrière délavée, mais encore lisible : le rouge s'assombrit, le blanc devient gris pierre
		red = Color.hex(0x7a2a20ff).srgb_to_linear()
		white = Color.hex(0xa09c92ff).srgb_to_linear()
	if kind == MAIS:        # barrières vert foncé et beige mat (charte : le blanc vif est réservé à ce qui casse)
		red = Color.hex(0x2f5a2aff).srgb_to_linear()
		white = Color.hex(0xb8b09aff).srgb_to_linear()
	if kind == STADE:       # charte : rouge brique sourd et gris clair (les couleurs vives vont à ce qui casse)
		red = Color.hex(0x7a2e26ff).srgb_to_linear()
		white = Color.hex(0xa9a49aff).srgb_to_linear()
	if kind == CLAIRIERE:   # charte : barrière en bois, brun et bois clair
		red = Color.hex(0x6b4a2eff).srgb_to_linear()
		white = Color.hex(0x8a6a48ff).srgb_to_linear()
	if kind == CITY:        # barrières de ville grises et blanches
		red = Color.hex(0x7f8488ff).srgb_to_linear()
		white = Color.hex(0xe8e6e0ff).srgb_to_linear()
	for i in pts.size():
		var p0 := pts[i]
		var p1 := pts[(i + 1) % pts.size()]
		var seg := p0.distance_to(p1)
		if seg < 0.01:
			continue
		var o0 := p0 + sdf_normal(p0.x, p0.y) * th
		var o1 := p1 + sdf_normal(p1.x, p1.y) * th
		var y0 := height_at(p0.x, p0.y) - 0.3
		var y1 := height_at(p1.x, p1.y) - 0.3
		st.set_color(red if i % 2 == 0 else white)
		if kind == CLAIRIERE and _repaired((p0 + p1) * 0.5):
			st.set_color(Color.hex(0xb08a5eff).srgb_to_linear())     # planches neuves d'une réparation
		# face intérieure, dessus, face extérieure
		_quad(st, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, top, p1.y), Vector3(p0.x, top, p0.y), u, seg)
		_quad(st, Vector3(p0.x, top, p0.y), Vector3(p1.x, top, p1.y), Vector3(o1.x, top, o1.y), Vector3(o0.x, top, o0.y), u, seg)
		_quad(st, Vector3(o0.x, top, o0.y), Vector3(o1.x, top, o1.y), Vector3(o1.x, 0.0, o1.y), Vector3(o0.x, 0.0, o0.y), u, seg)
		_quad(cst, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, ctop, p1.y), Vector3(p0.x, ctop, p0.y), u, seg)
		u += seg
	st.generate_normals()
	var mesh := st.commit()
	mesh.surface_set_material(0, ArenaDecor.grime(0xffffff, 0.85, 1.1, 0.22, 0.85, false, true))
	var mi := MeshInstance3D.new()
	mi.name = "Mur"
	mi.mesh = mesh
	add_child(mi)
	var body := StaticBody3D.new()
	body.name = "MurCollision"
	var shape := CollisionShape3D.new()
	var cshape := cst.commit().create_trimesh_shape()
	cshape.backface_collision = true
	shape.shape = cshape
	body.add_child(shape)
	add_child(body)


## Clairière : trois endroits de la barrière réparés avec du bois neuf (même règle que le jeu web).
static func _repaired(p: Vector2) -> bool:
	var a := atan2(p.y, p.x)
	for r in [0.38, 2.31, -1.12]:
		if absf(wrapf(a - r, -PI, PI)) < 0.022:
			return true
	return false


## Skatepark : tablier des ponts (on passe dessous), garde-corps, culées et piles.
## Les remblais et les rampes d'accès sont dans le terrain précalculé.
func _build_bridges() -> void:
	var concrete := ArenaDecor.sm(0x8e8c86, 0.85, 0.5)
	var rail := ArenaDecor.std()
	rail.albedo_color = Color.hex(0xff6a13ff)
	rail.roughness = 0.55
	var body := StaticBody3D.new()
	body.name = "Ponts"
	add_child(body)
	for B in bridges:
		var bx: bool = B["ax"] == "x"
		var h: float = B["H"]
		var w2: float = B["w2"]
		var dl: float = B["dl"]
		var len := 2.0 * dl + 0.6
		var at := func(a: float, b: float, y: float) -> Vector3:
			return Vector3(B["o"] + a, y, B["c"] + b) if bx else Vector3(B["c"] + b, y, B["o"] + a)
		var sz := func(w: float, hh: float, l: float) -> Vector3:
			return Vector3(l, hh, w) if bx else Vector3(w, hh, l)
		_box(body, sz.call(2.0 * w2, 0.7, len), at.call(0.0, 0.0, h - 0.35), concrete)
		for sd in [-1.0, 1.0]:
			_box(body, sz.call(0.25, 0.85, len), at.call(0.0, sd * (w2 - 0.12), h + 0.42), rail)
			_box(body, sz.call(2.0 * w2 + 1.0, h, 0.6), at.call(sd * (dl + 0.3), 0.0, h * 0.5), concrete)
		for p in B["pil"]:
			for sd in [-1.0, 1.0]:
				var cyl := CylinderMesh.new()
				cyl.top_radius = 0.7
				cyl.bottom_radius = 0.8
				cyl.height = h - 0.7
				cyl.radial_segments = 14
				var mi := MeshInstance3D.new()
				mi.mesh = cyl
				mi.material_override = concrete
				mi.position = at.call(p, sd * (w2 - 0.7), (h - 0.7) * 0.5)
				body.add_child(mi)
				var cs := CollisionShape3D.new()
				var shp := CylinderShape3D.new()
				shp.radius = 0.8
				shp.height = h - 0.7
				cs.shape = shp
				cs.position = mi.position
				body.add_child(cs)


## Parking : îlots plantés de l'enceinte (ParkingZone.ISL) et carcasses brûlées (WRECKS), une boîte de collision chacun ; îlot haut comme la
## haie (le dessin, bordure, haie et arbre, est dans ParkingZone) ; quatre obstacles de l'IA le long de chacun.
func _build_islands() -> void:
	var body := StaticBody3D.new()
	body.name = "Ilots"
	add_child(body)
	for c in ParkingZone.ISL:
		var cs := CollisionShape3D.new()
		var shp := BoxShape3D.new()
		shp.size = Vector3(2.0 * ParkingZone.IHX, ParkingZone.IH, 2.0 * ParkingZone.IHZ)
		cs.shape = shp
		cs.position = Vector3(c[0], ParkingZone.IH * 0.5, c[1])
		body.add_child(cs)
		for k in [-4.2, -1.4, 1.4, 4.2]:
			obstacles.append(Vector3(c[0], c[1] + k, 1.6))
	# Carcasses brûlées (ParkingZone.WRECKS) : une boîte de 1,4 m de haut chacune, trois obstacles de l'IA.
	for w in ParkingZone.WRECKS:
		var cs := CollisionShape3D.new()
		var shp := BoxShape3D.new()
		shp.size = Vector3(2.0 * float(w[4]), 1.4, 2.0 * float(w[5]))
		cs.shape = shp
		cs.transform = Transform3D(Basis(Vector3.UP, w[3]), Vector3(w[1], 0.7, w[2]))
		body.add_child(cs)
		for k in [-0.6, 0.0, 0.6]:
			obstacles.append(Vector3(w[1], w[2] + k * float(w[5]), 1.5))


## Casse auto : piles de vraies carrosseries du jeu écrasées (CasseEpaves), une seule collision
## en boîte par pile.
func _build_stacks() -> void:
	var cols := [0xa03a2a, 0x3a6490, 0xa8a8a0, 0x4f7a4a, 0xd0b840, 0xe4decf, 0x8a5230, 0x3a3d44]
	var rng := RandomNumberGenerator.new()
	rng.seed = 4242
	var body := StaticBody3D.new()
	body.name = "Epaves"
	add_child(body)
	var shapes := CasseEpaves.meshes()
	var per: Array = []     # par modèle : [transformation, couleur] de chaque épave
	for _m in shapes.size():
		per.append([])
	for s in STACKS:
		var x: float = s[0]
		var z: float = s[1]
		var a: float = s[2]
		var lv: int = s[3]
		var y0 := height_at(x, z) - 0.12
		var rot := Basis(Vector3.UP, a)
		for l in lv:
			# La caisse est modélisée avant vers +Z : on la couche le long de la pile, tête-bêche au hasard.
			var yaw := a + PI * 0.5 + (PI if rng.randf() < 0.5 else 0.0) + rng.randf_range(-0.07, 0.07)
			var b := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, rng.randf_range(-0.025, 0.025)) * Basis(Vector3.FORWARD, rng.randf_range(-0.025, 0.025))
			var o := Vector3(x + rng.randf_range(-0.15, 0.15), y0 + l * STACK_H - 0.02, z + rng.randf_range(-0.15, 0.15))
			var c := Color.hex((int(cols[rng.randi() % cols.size()]) << 8) | 0xff).srgb_to_linear()
			if after_rain:      # peintures passées : sombres et ternes, la rouille fait le reste (CasseNight.stack_mat)
				c = c.lerp(Color(0.2, 0.18, 0.16), 0.55) * 0.8
			per[rng.randi() % shapes.size()].append([Transform3D(b, o), c])
		var cs := CollisionShape3D.new()
		var shp := BoxShape3D.new()
		shp.size = Vector3(4.5, lv * STACK_H + 0.12, 1.95)
		cs.shape = shp
		cs.transform = Transform3D(rot, Vector3(x, y0 + shp.size.y * 0.5, z))
		body.add_child(cs)
		for k in [-1.35, 0.0, 1.35]:
			obstacles.append(Vector3(x + cos(a) * k, z - sin(a) * k, 1.05))
	var mat := CasseNight.stack_mat() if after_rain else ArenaDecor.grime(0xffffff, 0.7, 1.6, 0.4, 0.0, false, true)
	for t in shapes.size():
		var list: Array = per[t]
		if list.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = shapes[t]
		mm.instance_count = list.size()
		for i in list.size():
			mm.set_instance_transform(i, list[i][0])
			mm.set_instance_color(i, list[i][1])
		var mi := MultiMeshInstance3D.new()
		mi.name = "EpavesMaillage%d" % t
		mi.multimesh = mm
		mi.material_override = mat
		add_child(mi)
	_build_heaps(body)


## Tas de pneus au bout de chaque pile d'épaves (sauf une sur trois) : trois colonnes serrées, une seule
## collision cylindrique par tas, et le tas compte comme obstacle pour l'IA comme les piles.
func _build_heaps(body: StaticBody3D) -> void:
	var hr := RandomNumberGenerator.new()
	hr.seed = 20261222
	var tm := TorusMesh.new()
	tm.inner_radius = 0.24
	tm.outer_radius = 0.6
	tm.rings = 14
	tm.ring_segments = 8
	var xf: Array[Transform3D] = []
	var n := 0
	for s in STACKS:
		n += 1
		if n % 3 == 0:
			continue
		var a: float = s[2]
		var side := 1.0 if n % 2 == 0 else -1.0
		var c := Vector3(float(s[0]) + cos(a) * side * 3.7, 0.0, float(s[1]) - sin(a) * side * 3.7)
		var y0 := height_at(c.x, c.z)
		var a0 := hr.randf() * TAU
		for k in 3:
			var ang := a0 + k * TAU / 3.0
			var o := c + Vector3(cos(ang), 0.0, sin(ang)) * 0.7
			for h in (3 if k == 0 else 2):
				var b := Basis(Vector3.UP, hr.randf() * TAU) * Basis(Vector3.RIGHT, hr.randf_range(-0.05, 0.05))
				xf.append(Transform3D(b, Vector3(o.x + hr.randf_range(-0.06, 0.06), y0 + 0.18 + h * 0.36, o.z + hr.randf_range(-0.06, 0.06))))
		var cs := CollisionShape3D.new()
		var shp := CylinderShape3D.new()
		shp.radius = 1.35
		shp.height = 1.15
		cs.shape = shp
		cs.position = Vector3(c.x, y0 + shp.height * 0.5, c.z)
		body.add_child(cs)
		obstacles.append(Vector3(c.x, c.z, 1.45))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = tm
	mm.instance_count = xf.size()
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
	var mi := MultiMeshInstance3D.new()
	mi.name = "TasPneus"
	mi.multimesh = mm
	mi.material_override = ArenaDecor.sm(0x18171a, 0.92, 0.7, false)
	add_child(mi)


## Sol dur partout (Skatepark, Parking, City) : ni herbe, ni boue, ni cailloux.
func is_concrete() -> bool:
	return kind == SKATEPARK or kind == PARKING or kind == CITY


## Terre battue (Dôme, Casse auto).
func is_dirt() -> bool:
	return kind == DOME or kind == CASSE


func _box(body: StaticBody3D, size: Vector3, pos: Vector3, mat: Material) -> void:
	var bm := BoxMesh.new()
	bm.size = size
	var mi := MeshInstance3D.new()
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	body.add_child(mi)
	var cs := CollisionShape3D.new()
	var shp := BoxShape3D.new()
	shp.size = size
	cs.shape = shp
	cs.position = pos
	body.add_child(cs)


func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, u: float, seg: float) -> void:
	var ua := Vector2(u, a.y)
	var ub := Vector2(u + seg, b.y)
	var uc := Vector2(u + seg, c.y)
	var ud := Vector2(u, d.y)
	# Godot affiche les faces dont les sommets tournent dans le sens horaire.
	for pair in [[a, ua], [c, uc], [b, ub], [a, ua], [d, ud], [c, uc]]:
		st.set_uv(pair[1])
		st.add_vertex(pair[0])
