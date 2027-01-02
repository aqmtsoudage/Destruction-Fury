class_name Arena
extends Node3D
## Arène : sol (maillage + collision) construit à partir d'un terrain précalculé (ArenaData),
## mur d'enceinte, puis décor et public (ArenaDecor) et accessoires
## (bottes de paille et plots, ArenaProps).
## Les 12 arènes : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking, City, Champ de maïs, Alaska, Pacific Fury,
## Une promenade dans les bois, Le réveil du volcan
## (assets/arenas/*.tres, générés par tools/gen_arenas.py).
##
## Le jeu interroge l'arène avec : height_at(x, z), mud_at(x, z), tar_at(x, z), sdf(x, z),
## rut_at(x, z) ; scorch(pos, r) brûle le sol (explosions, moteurs en feu…).
## Sol : peinture précalculée (tools/gen_ground.py) + traces du match (GroundMarks), touffes
## d'herbe et cailloux (ArenaGrass), ombres de contact des voitures.

const WALL_H := 1.0         # hauteur du mur au-dessus du virage relevé (m)
const HULL_DROP := 0.14         # profondeur du sol des caisses (m) : l'enfoncement des roues dans le sable
const WALL_COL_H := 6.0     # hauteur du mur invisible qui retient les voitures qui sautent (m)

const FILES := ["stade", "clairiere", "skatepark", "dome", "stade_xl", "casse", "parking", "city", "mais", "alaska", "cote", "bois", "volcan"]
const TITLES := ["Stade", "Clairière", "Skatepark", "Dôme", "Stade XL", "Casse auto", "Parking", "City", "Champ de maïs", "Alaska", "Pacific Fury", "Une promenade dans les bois", "Le réveil du volcan"]
enum { STADE, CLAIRIERE, SKATEPARK, DOME, STADE_XL, CASSE, PARKING, CITY, MAIS, ALASKA, COTE, BOIS, VOLCAN }
## Arènes proposées dans les menus. Le Stade XL (4) a été supprimé : son numéro reste réservé
## pour ne pas décaler les autres (sauvegardes, multijoueur).
## Dôme : direction de la rampe de projecteurs (lumière principale, vers la source), assez basse (40°)
## pour que les ornières portent une ombre lisible. Lue par Weather et par le sol (ground_dome.gdshader).
const DOME_KEY := Vector3(-40.0, 55.0, -52.0)
## Sols en sable et en neige (inc/sable.gdshaderinc, tools/gen_sols_scans.py) : image, carreau (m), épaisseur du relief (m),
## hauteur moyenne. Mêmes valeurs que SABX dans docs/index.html.
const SABLES: Dictionary = {DOME: ["arene", 2.5, 0.0297, 0.53], COTE: ["sable", 1.9, 0.0242, 0.61], ALASKA: ["neige", 3.4, 0.031, 0.44]}
## City et Casse auto : couche d'affichage du sol. Ses lampes y sont peintes (City) ou calculées à ses sommets (Casse) :
## les lampes du décor et les phares ne l'éclairent pas une seconde fois.
const GROUND_LAYER := 1 << 10
## Casse auto : décor au bord de la piste, le seul que les phares et les lampes de l'atelier éclairent (CasseNight.LAMP_MASK).
const NEAR_LAYER := 1 << 11
const KINDS := [STADE, CLAIRIERE, SKATEPARK, DOME, CASSE, PARKING, CITY, MAIS, ALASKA, COTE, BOIS, VOLCAN]

## Dôme et Pacific Fury dès Standard (dès High sur téléphone), hors textures « Simples » : sable à mottes et à grains
## (inc/sable_grain.gdshaderinc, tools/gen_sable.py) à la place du scan de SABLES.
func sable_vif() -> bool:
	return (kind == DOME or kind == COTE) and Quality.level() > 0 and Quality.value("tx") >= 1 and (Quality.hq() or not Quality._phone())


static var _creux: Dictionary[Shader, Shader] = {}      # une seule compilation par lancement du jeu


## Variante « CREUX » d'un shader (ground_dome, ground_cote, car_blob) pour le sable à grains : le sol écrit la profondeur
## de ses ornières, les pneus y descendent, et l'ombre de contact ne se pose que sur le sol (pochoir). À part, parce qu'écrire
## la profondeur coûte le test anticipé : Low et téléphone en Standard gardent le shader d'origine.
static func creux(sh: Shader) -> Shader:
	if not _creux.has(sh):
		var v := Shader.new()
		v.code = sh.code.replace("shader_type spatial;", "shader_type spatial;\n#define CREUX")
		_creux[sh] = v
	return _creux[sh]


## Place du véhicule exposé au garage.
func show_pos() -> Vector2:
	return MaisData.SHOW if kind == MAIS else SkateData.SHOW if kind == SKATEPARK else AlaskaData.SHOW if kind == ALASKA else CoteData.SHOW if kind == COTE else BoisData.SHOW if kind == BOIS else VolcanData.SHOW if kind == VOLCAN else Vector2.ZERO


## Piles d'épaves de la Casse auto : [x, z, angle, nombre d'épaves empilées].
const STACKS := [
	[-17.0, -11.9, 0.3, 3], [17.0, 11.9, 0.3, 3], [-17.0, 13.6, -0.5, 2], [17.0, -13.6, -0.5, 2],
	[0.0, -20.4, 1.57, 3], [0.0, 20.4, 1.57, 3], [-30.6, 7.65, 1.2, 2], [30.6, -7.65, 1.2, 2],
	[-54.4, 17.0, 0.0, 3], [54.4, -17.0, 0.0, 3], [-25.5, -35.7, 0.0, 2], [25.5, 35.7, 0.0, 2],
]
const STACK_H := 0.78       # hauteur d'une épave aplatie (m)

var data: ArenaData
var kind := STADE
## Casse auto, une nuit après la pluie : sol détrempé, hangar éclairé, rempart d'épaves
## (voir CasseNight). Aspect seulement : tracé, collisions, adhérence, dégâts et sons ne changent pas.
var after_rain := false
## Obstacles fixes que l'IA contourne (Casse auto, Parking, City) : Vector3(x, z, rayon).
var obstacles: Array[Vector3] = []
## City : îlots bâtis (polygones) à l'intérieur de l'enceinte, et leurs boîtes englobantes. Réveil du volcan : le
## rocher qui sépare le tunnel de la caldeira. Pacific Fury : l'hôtel de plage et les maisons jumelles.
## Vide ailleurs : psdf() vaut alors sdf().
var blocks: Array = []
var _block_box: Array[Rect2] = []
var _nav: Array = []            # City : îlots élargis de la marge de l'IA (lignes de vue)
var _nodes := PackedVector2Array()      # City : carrefours ; volcan : repères autour de l'îlot du tunnel
var _links: Array = []          # liaisons directes entre ces points
var _nav_next: Array = []       # City : carrefour suivant sur le plus court chemin, par paire de carrefours
var _nav_len: Array = []        # City : longueur du plus court chemin entre deux carrefours
## IA : distance libre au mur, à l'îlot, au gouffre ou à l'obstacle fixe le plus proche, tous les mètres
## (clr dans docs/index.html). Calculée une fois ; lue par clearance().
var _clr := PackedFloat32Array()
var _clr_x := 0
var _clr_z := 0
## IA : circuits par l'extérieur, lignes fermées de points tous les RING_STEP mètres environ :
## Vector3(x, z, vitesse permise par la courbe). Le premier longe les murs ; au Champ de maïs, un second fait le
## tour de la cuvette. RNG dans docs/index.html.
const RING_STEP := 4.0
var rings: Array[PackedVector3Array] = []
## Maïs du Champ de maïs (null ailleurs).
var corn: ArenaCorn
var decor: ArenaDecor
var ground_mat: ShaderMaterial
var props: ArenaProps
var _beton := -1                # voir beton()
var marks: GroundMarks          # traces, ornières, brûlures et ombres de contact du match
var grass: ArenaGrass
var herbes: Herbes               # banque d'herbes semée (null dans une arène sans semis)
var pits: VolcanPits            # Réveil du volcan : effondrements du sol (null ailleurs)
var bombs: VolcanBombs          # Réveil du volcan : bombes de lave du grand spectacle (null ailleurs)
var ground_body: StaticBody3D   # collision du sol (les roues s'enfoncent dans les ornières)
var hull_body: StaticBody3D     # Pacific Fury : le même sol, plus bas, pour les caisses (nul ailleurs)


## Numéro d'arène valide : le Stade remplace un numéro inconnu ou le Stade XL supprimé.
static func valid(k: int) -> int:
	return k if KINDS.has(k) else STADE


## Choisit l'arène. À appeler avant add_child().
func setup(p_kind: int) -> void:
	kind = valid(p_kind)
	after_rain = kind == CASSE
	blocks = []
	_nav = []
	if kind == CITY:
		for p: Array in CityData.BLOCKS:
			blocks.append(CityData.pts(p))
		for p: Array in CityData.NAV:
			_nav.append(CityData.pts(p))
		_nodes = CityData.pts(CityData.NODES)
		_links = CityData.LINKS
	if kind == VOLCAN:
		blocks.append(VolcanData.pts(VolcanData.ISLE))
		_nav.append(VolcanData.pts(VolcanData.NAV))
		_nodes = VolcanData.pts(VolcanData.NODES)
		_links = VolcanData.LINKS
	if kind == COTE:        # hôtel de plage et maisons jumelles
		for p: Array in CoteData.BLOCKS:
			blocks.append(_paires(p))
		for p: Array in CoteData.NV:
			_nav.append(_paires(p))
		_nodes = _paires(CoteData.ND)
		_links = CoteData.LK
	_block_box.clear()
	for p: PackedVector2Array in blocks:
		var bb := Rect2(p[0], Vector2.ZERO)
		for q in p:
			bb = bb.expand(q)
		_block_box.append(bb)
	data = load("res://assets/arenas/%s.tres" % FILES[kind])
	if kind == VOLCAN:
		data = data.duplicate()        # son sol s'effondre pendant le match : la ressource gardée en mémoire reste entière
	name = TITLES[kind]


func _ready() -> void:
	if data == null:
		setup(kind)
	_build_ground()
	_build_wall()
	if kind == CASSE:
		_build_stacks()
	if kind == CITY:
		_build_blocks()
	if kind == SKATEPARK:
		_build_rail()
	if kind == PARKING:
		_build_islands()
	if kind == MAIS:
		corn = ArenaCorn.new(self)
		add_child(corn)
	if kind == ALASKA:
		_build_alaska()
	if kind == COTE:
		_build_rocks()
	if kind == BOIS:
		_build_bois()
	if kind == VOLCAN:
		_build_volcan()
	_build_ai_map()
	decor = ArenaDecor.new(self)
	add_child(decor)
	props = ArenaProps.new(self)
	add_child(props)
	grass = ArenaGrass.new(self)
	add_child(grass)
	if Herbes.present(kind):
		herbes = Herbes.new(self)
		add_child(herbes)
	Quality.srgb_colors(self)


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


## Boue de départ interpolée entre les centres des cases (mudBase du jeu web), pour le tapis de la pelouse dense.
func _mud_lisse(x: float, z: float) -> float:
	var fx := clampf(x + data.origin_x - 0.5, 0.0, data.cells_x - 1.001)
	var fz := clampf(z + data.origin_z - 0.5, 0.0, data.cells_z - 1.001)
	var i := int(fx)
	var j := int(fz)
	var k := j * data.cells_x + i
	var m := data.mud
	return lerpf(lerpf(m[k], m[k + 1], fx - i), lerpf(m[k + data.cells_x], m[k + data.cells_x + 1], fx - i), fz - j)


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
	if decor and decor.alaska and decor.alaska.thin:
		decor.alaska.thin.reset()


## Hauteur du sol sous un objet à l'altitude y (gAt du jeu web) : plus aucune arène n'a de tablier sous lequel passer.
func ground_y(x: float, z: float, _y: float) -> float:
	return height_at(x, z)


## Bande de goudron au pied du virage relevé, 0 à 1 (bankBand du jeu web).
func bank_band(x: float, z: float) -> float:
	if kind != STADE and kind != STADE_XL:
		return 0.0
	var R := data.corner_r
	var W := lerpf(11.0, 7.5, smoothstep(-6.0, 0.0, absf(x) - (data.half_x - R)) * smoothstep(-6.0, 0.0, absf(z) - (data.half_z - R)))
	return smoothstep(-W - 1.6, -W - 1.0, sdf(x, z))


## Matériau de l'herbe sombre autour de l'arène, avec ses taches de saleté (jeu web).
func outer_ground_material() -> Material:
	if kind == CITY:        # la ville continue : bitume sombre entre les immeubles du fond
		return ArenaDecor.grime(0x2e2e30, 0.95, 0.3, 0.3, 0.5)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/sousbois.gdshader") if kind == CLAIRIERE else preload("res://shaders/ground_outer.gdshader")
	return m


## Proportion de goudron (0 à 1).
func tar_at(x: float, z: float) -> float:
	return data.tar[_cell(x, z)]


## Proportion de glace (0 à 1). Seule l'Alaska en porte : 0 partout ailleurs (grille vide). La neige soufflée et
## les traces ne la modifient pas.
func ice_at(x: float, z: float) -> float:
	return data.ice[_cell(x, z)] if not data.ice.is_empty() else 0.0


## Règle d'accès d'une arène, la même que arOK de docs/index.html : l'Alaska n'admet que les véhicules à
## transmission intégrale, d'après leur donnée physique « drive » (jamais d'après leur catégorie).
static func allows(p_kind: int, type_id: String) -> bool:
	if p_kind != ALASKA:
		return true
	var t: Dictionary = VehicleTypes.TYPES.get(type_id, {})
	return t.get("drive", "") == "awd"


## Modèles admis dans l'arène, dans l'ordre du catalogue.
static func allowed_types(p_kind: int) -> Array:
	var out := []
	for id: String in VehicleTypes.TYPES.keys():
		if allows(p_kind, id):
			out.append(id)
	return out


## Distance signée au bord de l'arène (négative à l'intérieur). En Alaska et dans les bois, le bord est un contour irrégulier :
## interpolation de la grille data.edge (la même que AKS dans docs/index.html).
func sdf(x: float, z: float) -> float:
	if not data.edge.is_empty():
		var e := data.edge
		var w := data.cells_x + 1
		var fx := clampf(x + data.origin_x, 0.0, data.cells_x - 0.001)
		var fz := clampf(z + data.origin_z, 0.0, e.size() / w - 1.001)      # plus de lignes que de cases : le lac continue au nord
		var i := int(fx)
		var j := int(fz)
		var k := j * w + i
		return lerpf(lerpf(e[k], e[k + 1], fx - i), lerpf(e[k + w], e[k + w + 1], fx - i), fz - j)
	var r := data.corner_r
	var qx := absf(x) - (data.half_x - r)
	var qz := absf(z) - (data.half_z - r)
	return Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - r


func sdf_normal(x: float, z: float) -> Vector2:
	var e := 0.05
	var n := Vector2(sdf(x + e, z) - sdf(x - e, z), sdf(x, z + e) - sdf(x, z - e))
	return n.normalized() if n.length() > 0.0 else Vector2.ZERO


## Distance signée à la zone où l'on roule (négative dedans) : l'enceinte, et à City les îlots
## bâtis. Pour l'IA, la caméra, les accessoires et les projectiles ; sdf() reste l'enceinte seule.
func psdf(x: float, z: float) -> float:
	var s := sdf(x, z)
	if kind == SKATEPARK:
		return maxf(s, -SkateData.rail_sd(x, z))      # garde-corps de la grande rampe
	if kind == ALASKA:
		return maxf(s, -AlaskaData.gorge_d(x, z))     # le gouffre : rien n'y retient les voitures, mais on n'y roule pas
	if kind == BOIS:
		return maxf(s, -BoisData.rail_sd(x, z))      # garde-corps du pont
	for i in blocks.size():
		var bb := _block_box[i]
		# L'îlot ne compte que s'il est plus près que le bord déjà trouvé.
		var dx := maxf(maxf(bb.position.x - x, x - bb.end.x), 0.0)
		var dz := maxf(maxf(bb.position.y - z, z - bb.end.y), 0.0)
		if dx * dx + dz * dz >= s * s and s < 0.0:
			continue
		s = maxf(s, -poly_sd(blocks[i], x, z))
	return s


func psdf_normal(x: float, z: float) -> Vector2:
	if blocks.is_empty() and kind != SKATEPARK and kind != ALASKA and kind != BOIS:
		return sdf_normal(x, z)
	var e := 0.05
	var n := Vector2(psdf(x + e, z) - psdf(x - e, z), psdf(x, z + e) - psdf(x, z - e))
	return n.normalized() if n.length() > 0.0 else Vector2.ZERO


## Zone où l'IA conduit et où tombent les caisses bonus : psdf, moins la glace fragile du lac d'Alaska (derrière la
## rubalise, rien ne retient les voitures ni la caméra, mais on n'y reste pas) et moins la zone militaire de Pacific Fury.
func asdf(x: float, z: float) -> float:
	if kind == COTE:
		return maxf(psdf(x, z), x - float(CoteData.ZONE[0]))
	return maxf(psdf(x, z), AlaskaData.thin_d(x, z)) if kind == ALASKA else psdf(x, z)


func asdf_normal(x: float, z: float) -> Vector2:
	if kind != ALASKA and kind != COTE:
		return psdf_normal(x, z)
	var e := 0.05
	var n := Vector2(asdf(x + e, z) - asdf(x - e, z), asdf(x, z + e) - asdf(x, z - e))
	return n.normalized() if n.length() > 0.0 else Vector2.ZERO


## Points [[x, z], …] d'un plan, en vecteurs.
static func _paires(a: Array) -> PackedVector2Array:
	var p := PackedVector2Array()
	for q: Array in a:
		p.append(Vector2(q[0], q[1]))
	return p


## Distance signée à un polygone (négative dedans).
static func poly_sd(p: PackedVector2Array, x: float, z: float) -> float:
	var d := 1e18
	var inside := false
	var n := p.size()
	var a := p[n - 1]
	for i in n:
		var b := p[i]
		var ex := b.x - a.x
		var ez := b.y - a.y
		var wx := x - a.x
		var wz := z - a.y
		var t := clampf((wx * ex + wz * ez) / (ex * ex + ez * ez), 0.0, 1.0)
		var qx := wx - ex * t
		var qz := wz - ez * t
		d = minf(d, qx * qx + qz * qz)
		if (a.y > z) != (b.y > z) and x < a.x + (z - a.y) * ex / ez:
			inside = not inside
		a = b
	return -sqrt(d) if inside else sqrt(d)


## IA : part de l'adhérence habituelle que laisse la glace d'Alaska, en virage comme au freinage (aiG du jeu web).
func grip_at(x: float, z: float) -> float:
	return 1.0 - 0.45 * ice_at(x, z) if kind == ALASKA else 1.0


## IA : distance libre (m) autour de (x, z), murs, îlots, gouffre, glace fragile et obstacles fixes compris (négative dehors).
func clearance(x: float, z: float) -> float:
	var a := clampf(x + _clr_x, 0.0, _clr_x * 2 - 0.01)
	var b := clampf(z + _clr_z, 0.0, _clr_z * 2 - 0.01)
	var i := int(a)
	var j := int(b)
	var w := _clr_x * 2 + 1
	var k := j * w + i
	return lerpf(lerpf(_clr[k], _clr[k + 1], a - i), lerpf(_clr[k + w], _clr[k + w + 1], a - i), b - j)


## Carte des distances libres et circuits de l'IA, à partir de l'enceinte et des obstacles : une nouvelle arène
## les a sans rien ajouter. Même calcul que aiMap dans docs/index.html.
func _build_ai_map() -> void:
	_clr_x = ceili(data.half_x) + 2
	_clr_z = 120 if kind == ALASKA else ceili(data.half_z) + 2      # Alaska : jusqu'au large, derrière la glace fragile
	var w := _clr_x * 2 + 1
	var h := _clr_z * 2 + 1
	_clr.resize(w * h)
	var k := 0
	for j in h:
		for i in w:
			_clr[k] = -asdf(i - _clr_x, j - _clr_z)
			k += 1
	# Au-delà de 10 m, l'IA ne distingue plus un obstacle : inutile de remplir plus loin.
	for o in obstacles:
		var r := o.z + 10.0
		for j in range(maxi(0, floori(o.y - r) + _clr_z), mini(h, ceili(o.y + r) + _clr_z + 1)):
			for i in range(maxi(0, floori(o.x - r) + _clr_x), mini(w, ceili(o.x + r) + _clr_x + 1)):
				var q := Vector2(i - _clr_x - o.x, j - _clr_z - o.y).length() - o.z
				if q < _clr[j * w + i]:
					_clr[j * w + i] = q
	_build_rings()


## Circuit le long des murs : 72 rayons depuis le centre, 36 profondeurs par rayon, et la ligne fermée la moins
## coûteuse là où une voiture passe (3,6 m libres), à w0 mètres environ des murs et des obstacles ; puis lissage,
## points à égale distance et vitesse de chaque courbe (7 m/s² de côté).
func _build_rings() -> void:
	if kind == BOIS:      # la boucle du plan serpente entre les troncs : les rayons les traverseraient
		var loop := PackedVector2Array()
		for p: Array in BoisData.LOOP:
			loop.append(Vector2(p[0], p[1]))
		rings = [_ring(loop)]
		return
	const N := 72
	const M := 36
	var w0 := 6.5 if kind == CITY or kind == MAIS or kind == ALASKA else (12.0 if kind == SKATEPARK else 9.0)
	var at := PackedVector2Array()
	var cost := PackedFloat64Array()
	for i in N:
		var a := float(i) / N * TAU
		var u := Vector2(cos(a) * data.half_x, sin(a) * data.half_z)
		var r := u.length() * 1.5
		u = u.normalized()
		while r > 9.0 and (sdf(u.x * r, u.y * r) > -4.0 or kind == ALASKA and AlaskaData.thin_d(u.x * r, u.y * r) > -4.0
				or kind == COTE and u.x * r > float(CoteData.ZONE[0]) - 4.0):
			r -= 1.0
		for j in M:
			var p := u * (r - j)
			var c := clearance(p.x, p.y) if r - j > 8.0 else 0.0
			at.append(p)
			cost.append(1e6 if c < 3.6 else maxf(0.0, w0 - c) * 0.5 + j * 0.12)
	# Deux tours, pour que les deux bouts se rejoignent.
	var acc := cost.slice(0, M)
	var from: Array[PackedInt32Array] = []
	for i in range(1, 2 * N + 1):
		var next := PackedFloat64Array()
		var back := PackedInt32Array()
		for j in M:
			var v := 1e18
			var b := j
			for q in range(maxi(0, j - 4), mini(M - 1, j + 4) + 1):
				var e := acc[q] + (q - j) * (q - j) * 0.8
				if e < v:
					v = e
					b = q
			next.append(v + cost[i % N * M + j])
			back.append(b)
		acc = next
		from.append(back)
	var j := 0
	for q in M:
		if acc[q] < acc[j]:
			j = q
	var line := PackedVector2Array()
	line.resize(N)
	for i in range(2 * N, N, -1):
		line[i % N] = at[i % N * M + j]
		j = from[i - 1][j]
	for k in 5:
		var out := line.duplicate()
		for i in N:
			var p := line[i] * 0.5 + (line[(i + N - 1) % N] + line[(i + 1) % N]) * 0.25
			if clearance(p.x, p.y) >= 3.6:
				out[i] = p
		line = out
	rings = [_ring(line)]
	if kind == MAIS:
		for i in N:
			var a := float(i) / N * TAU
			line[i] = Vector2(cos(a) * MaisData.BOWL[0], sin(a) * MaisData.BOWL[1]) * 0.85
		rings.append(_ring(line))


func _ring(line: PackedVector2Array) -> PackedVector3Array:
	var n := line.size()
	var sum := PackedFloat64Array([0.0])
	for i in n:
		sum.append(sum[i] + line[i].distance_to(line[(i + 1) % n]))
	var m := roundi(sum[n] / RING_STEP)
	var out := PackedVector3Array()
	var k := 0
	for i in m:
		var s := i * sum[n] / m
		while sum[k + 1] < s:
			k += 1
		var p := line[k].lerp(line[(k + 1) % n], (s - sum[k]) / maxf(0.01, sum[k + 1] - sum[k]))
		out.append(Vector3(p.x, p.y, 40.0))
	for i in m:
		var a := out[(i + m - 2) % m]
		var p := out[i]
		var b := out[(i + 2) % m]
		var turn := absf(wrapf(atan2(b.x - p.x, b.y - p.y) - atan2(p.x - a.x, p.y - a.y), -PI, PI))
		out[i].z = minf(40.0, sqrt(14.0 * RING_STEP * grip_at(p.x, p.y) / maxf(turn, 0.01)))
	return out


## City : vrai si rien ne coupe la ligne droite de a à b (îlots élargis de la marge de l'IA).
func sight(a: Vector2, b: Vector2) -> bool:
	for p: PackedVector2Array in _nav:
		var n := p.size()
		var c := p[n - 1]
		for i in n:
			var d := p[i]
			if Geometry2D.segment_intersects_segment(a, b, c, d) != null:
				return false
			c = d
	return true


## City : point à viser pour aller de a à b. b lui-même s'il est en vue, sinon le premier
## carrefour du plus court chemin par les rues (CityData.NODES / LINKS).
func route(a: Vector2, b: Vector2) -> Vector2:
	if blocks.is_empty() or sight(a, b):
		return b
	if _nav_next.is_empty():
		_nav_init()
	var nodes := _nodes
	var n := nodes.size()
	var from: Array[int] = []
	var to: Array[int] = []
	for i in n:
		if sight(a, nodes[i]):
			from.append(i)
		if sight(b, nodes[i]):
			to.append(i)
	var best := -1
	var bl := 1e18
	for i in from:
		var di := a.distance_to(nodes[i])
		for j in to:
			var l: float = di + _nav_len[i][j] + b.distance_to(nodes[j])
			if l < bl:
				bl = l
				best = i if (i == j or di > 4.0) else int(_nav_next[i][j])
				# Carrefour presque atteint : viser le suivant s'il est déjà en vue.
				if best != i and not sight(a, nodes[best]):
					best = i
	return nodes[best] if best >= 0 else b


func _nav_init() -> void:
	var nodes := _nodes
	var n := nodes.size()
	for i in n:
		var row: Array[float] = []
		var nx: Array[int] = []
		row.resize(n)
		nx.resize(n)
		row.fill(1e9)
		nx.fill(-1)
		row[i] = 0.0
		nx[i] = i
		_nav_len.append(row)
		_nav_next.append(nx)
	for l: Array in _links:
		var w := nodes[l[0]].distance_to(nodes[l[1]])
		_nav_len[l[0]][l[1]] = w
		_nav_len[l[1]][l[0]] = w
		_nav_next[l[0]][l[1]] = l[1]
		_nav_next[l[1]][l[0]] = l[0]
	for k in n:
		for i in n:
			for j in n:
				var w: float = _nav_len[i][k] + _nav_len[k][j]
				if w < _nav_len[i][j]:
					_nav_len[i][j] = w
					_nav_next[i][j] = _nav_next[i][k]


## Places de départ de n véhicules, tirées au hasard dans toute l'arène : Vector3(x, z, cap), la première pour le joueur
## (starts dans docs/index.html). Loin des murs, des obstacles, des objets et des caisses bonus ; ni tremplin, ni crête, ni
## maïs, ni grange, ni eau ; à 22 m les unes des autres, moins si l'arène est pleine. En ligne, sd est la graine commune à tous.
func starts(n: int, nawak: bool, sd := randi()) -> Array[Vector3]:
	var rng := RandomNumberGenerator.new()
	rng.seed = sd
	# Tous les objets, quel que soit le réglage « Décors » : en ligne, chacun a le sien.
	var things: Array[Vector3] = []             # x, z, écart à garder
	for e: Array in ArenaProps.placements(kind, true):
		things.append(Vector3(e[1], e[2], 5.5))
	if nawak:
		for q in Nawak.box_places(self):
			things.append(Vector3(q.x, q.y, 7.0))
	var out: Array[Vector3] = []
	var gap := 22.0
	for t in 6000:
		if out.size() >= n:
			return out
		if t % 150 == 149:
			gap = maxf(9.0, gap * 0.93)
		var x := rng.randf_range(-data.half_x, data.half_x)
		var z := rng.randf_range(-data.half_z, data.half_z)
		var ok := _start_ok(x, z)
		for p in out:
			ok = ok and Vector2(p.x - x, p.y - z).length() >= gap
		for p in things:
			ok = ok and Vector2(p.x - x, p.y - z).length() > p.z
		if ok:
			var h := _start_dir(x, z, rng.randf_range(-0.5, 0.5))
			if h != INF:
				out.append(Vector3(x, z, h))
	if out.size() < n:
		out.clear()
		for i in n:
			out.append(_grid_at(i, n))
	return out


func _start_ok(x: float, z: float) -> bool:
	if clearance(x, z) < 4.5:
		return false
	if kind == MAIS and (MaisData.corn_d(x, z, sdf(x, z)) < 2.5 or MaisData.pond_edge(x, z) < 3.0
			or Vector2(x, z).distance_to(MaisData.BARN) < 10.0):
		return false
	if kind == COTE and z - CoteData.shore_z(x) < 3.0:
		return false
	if kind == BOIS and BoisData.no_start(x, z, height_at(x, z)):
		return false
	var h := height_at(x, z)
	if kind == SKATEPARK and h > 0.3:
		return false
	# Pente de 15 % au plus, ni bosse ni creux de plus de 15 cm.
	for k in 4:
		for r: float in [2.0, 4.0]:
			var u := sin(k * PI / 4.0) * r
			var v := cos(k * PI / 4.0) * r
			var a := height_at(x + u, z + v)
			var b := height_at(x - u, z - v)
			if absf(a - b) > r * 0.3 or absf((a + b) * 0.5 - h) > 0.15:
				return false
	return true


## Cap de départ : vers le centre à off près, sinon le plus proche avec 16 m libres devant et 8 derrière ; INF si aucun.
func _start_dir(x: float, z: float, off: float) -> float:
	for k in 16:
		var h := atan2(-x, -z) + off + (1.0 if k % 2 else -1.0) * ceilf(k / 2.0) * PI / 8.0
		var ok := true
		for i in range(-4, 9):
			var px := x + sin(h) * i * 2.0
			var pz := z + cos(h) * i * 2.0
			if clearance(px, pz) <= 1.8 or (kind == MAIS and i < 5 and MaisData.corn_d(px, pz, sdf(px, pz)) < 0.5):
				ok = false
				break
		if ok:
			return wrapf(h, -PI, PI)
	return INF


## Grille prévue à la construction de l'arène, si le tirage ne trouve pas assez de places : cercle tourné vers le
## centre ; à City, des places dans les rues ; au Skatepark, une ellipse sur l'esplanade ; en Alaska, sur la plaine.
func _grid_at(i: int, n: int) -> Vector3:
	if kind == CITY:
		return CityData.SPAWNS[i % CityData.SPAWNS.size()]
	if kind == MAIS:
		return MaisData.SPAWNS[i % MaisData.SPAWNS.size()]
	if kind == SKATEPARK:
		return SkateData.spawn(i, n)
	if kind == ALASKA:
		return AlaskaData.SPAWNS[i % AlaskaData.SPAWNS.size()]
	if kind == COTE:
		return CoteData.spawn(i, n)
	if kind == BOIS:
		return BoisData.spawn(i, n)
	if kind == VOLCAN:
		return VolcanData.spawn(i, n)
	var ang := -PI * 0.5 + float(i) / n * TAU
	var x := cos(ang) * data.half_x * 0.7
	var z := sin(ang) * data.half_z * 0.64
	return Vector3(x, z, atan2(-x, -z))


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
	var off := PackedFloat32Array()      # volcan : distance au bord de chaque sommet
	if kind == VOLCAN:
		off.resize(n)
	var margin := PackedVector2Array()
	if kind == ALASKA:
		margin.resize(n)
	var step := 1.0 / data.height_res
	for j in hh:
		var z := j * step - data.origin_z
		for i in hw:
			var k := j * hw + i
			var x := i * step - data.origin_x
			verts[k] = Vector3(x, hgt[k], z)
			if kind == BOIS:        # sous le tablier du pont, on voit la rivière et ses berges
				verts[k].y = BoisData.seen_y(x, z, hgt[k])
			if kind == ALASKA:      # hors du contour, le sol passe sous les talus et la paroi du décor (AlaskaDecor)
				var so := sdf(x, z)
				# Même masque que bank_margin de gen_alaska.py, limité au bord sec.
				if so > -2.6 and so < 2.0:
					var sector := smoothstep(5.5, 8.0, absf(z - AlaskaData.ARCH.y)) * smoothstep(-54.0, -42.0, z) if x < 0.0 else smoothstep(7.0, 16.0, absf(z - AlaskaData.BRIDGE[1])) * smoothstep(-14.0, -4.0, z)
					margin[k].x = sector * smoothstep(1.0, 5.0, AlaskaData.lake_d(x, z)) * smoothstep(-2.6, -0.55, so)
				if so > 1.0:
					verts[k].y -= minf((so - 1.0) * 1.5, 8.0)
				verts[k].y -= 0.5 * smoothstep(0.4, 1.6, AlaskaData.thin_d(x, z))      # glace fragile : dessinée par le décor
			if kind == COTE:        # sable sous le dallage des terrasses
				verts[k].y -= 0.09 * tar_at(x, z)
			if kind == VOLCAN:      # hors du contour, le relief du décor prend le relais (VolcanDecor), jusqu'au fond de la gorge
				off[k] = sdf(x, z)
				verts[k].y -= clampf((off[k] - 1.0) * 2.0, 0.0, 20.0)
			var hl := hgt[k - 1] if i > 0 else hgt[k]
			var hr := hgt[k + 1] if i < hw - 1 else hgt[k]
			var hd := hgt[k - hw] if j > 0 else hgt[k]
			var hu := hgt[k + hw] if j < hh - 1 else hgt[k]
			norms[k] = Vector3(hl - hr, 2.0 * step, hd - hu).normalized()
	var idx := PackedInt32Array()
	# Pacific Fury : 400 m de dunes douces, une maille par mètre suffit (la physique garde son pas de 50 cm) ; les sommets sautés
	# ne sont pas dessinés.
	var pas := 2 if kind == COTE else 1
	idx.resize((hw - 1) * (hh - 1) * 6)
	var t := 0
	for j in range(0, hh - 1, pas):
		for i in range(0, hw - 1, pas):
			var a := j * hw + i
			if pas == 2:
				var b := a + hw * 2
				idx[t] = a
				idx[t + 1] = a + 2
				idx[t + 2] = b
				idx[t + 3] = a + 2
				idx[t + 4] = b + 2
				idx[t + 5] = b
				t += 6
				continue
			if kind == VOLCAN and minf(minf(off[a], off[a + 1]), minf(off[a + hw], off[a + hw + 1])) > 2.5:
				continue
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			idx[t] = a
			idx[t + 1] = a + 1
			idx[t + 2] = a + hw
			idx[t + 3] = a + 1
			idx[t + 4] = a + hw + 1
			idx[t + 5] = a + hw
			t += 6
	idx.resize(t)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_INDEX] = idx
	if kind == ALASKA:
		arrays[Mesh.ARRAY_TEX_UV2] = margin
	var pel := ArenaGrass.pelouse(kind)
	if pel:                  # pelouse dense : part hors boue et herbe sèche à chaque sommet (aPel du jeu web)
		var uv2 := PackedVector2Array()
		uv2.resize(n)
		for k in n:
			var v := verts[k]
			uv2[k] = Vector2(1.0 - smoothstep(0.26, 0.38, _mud_lisse(v.x, v.z)), 0.0 if kind == BOIS else ArenaGrass.seche(v.x, v.z, hgt[k]))
		arrays[Mesh.ARRAY_TEX_UV2] = uv2
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	# Peinture du sol (couleur, relief) que les traces du match viennent modifier.
	marks = GroundMarks.new()
	marks.setup(self)
	add_child(marks)
	var mat := ShaderMaterial.new()
	var dome := kind == DOME
	var cote := kind == COTE
	mat.shader = preload("res://shaders/ground_dome.gdshader") if dome else preload("res://shaders/ground_snow.gdshader") if kind == ALASKA else preload("res://shaders/ground_cote.gdshader") if cote else preload("res://shaders/ground_volcan.gdshader") if kind == VOLCAN else preload("res://shaders/ground_beton.gdshader") if beton() else preload("res://shaders/ground.gdshader")
	# En dernier : le sol caché par les voitures, les murs et le décor échoue au test de profondeur. Pacific Fury garde l'ordre
	# du moteur : sur sa plage ouverte presque rien ne cache le sol, et le dessiner en dernier coûtait 5 à 26 % d'image en Low
	# (trois paires alternées, vues « rivage » et « crête », rendu logiciel) ; en xHigh l'écart reste dans le bruit.
	# Réveil du volcan : même choix, 5 % de moins au milieu de la caldeira en Low (13 paires sur 14), 8 % de plus sur la corniche,
	# dont l'image coûte moitié moins.
	# Sable à grains : toujours en dernier, le pochoir de l'ombre de contact l'exige (creux).
	mat.render_priority = 0 if kind == COTE and not sable_vif() or kind == VOLCAN else 2
	if sable_vif():
		mat.shader = creux(mat.shader)
	if kind == ALASKA:
		# Neige et glace : niveau graphique, Lune, nappes des projecteurs quand les vraies lampes n'existent pas.
		var pl: Array[Vector4] = []
		for q: Array in AlaskaData.POOLS:
			pl.append(Vector4(q[0], q[1], q[2], q[3]))
		mat.set_shader_parameter("q_lv", Quality.level())
		mat.set_shader_parameter("moon_dir", AlaskaData.MOON)
		mat.set_shader_parameter("pools", pl)
		mat.set_shader_parameter("pool_k", 0.0 if Quality.hq() else 1.0)
		# Traces creusées dans la neige : la carte de profondeur que lit la physique (GroundMarks), parallaxe dès Standard.
		mat.set_shader_parameter("rut_tex", marks.dep_tex)
		mat.set_shader_parameter("rut_lo", marks.dlo_tex)
		mat.set_shader_parameter("rut_steps", [0, 6, 10, 16][Quality.level()])
	if kind == VOLCAN:
		var pv: Array[Vector4] = []
		for q: Array in VolcanData.POOLS:
			pv.append(Vector4(q[0], q[1], q[2], q[3]))
		mat.set_shader_parameter("pools", pv)
		mat.set_shader_parameter("pool_k", 0.0 if Quality.hq() else 0.5)      # au-delà, le sol blanchit et s'éloigne de xHigh
		mat.set_shader_parameter("mat_tex", VolcanDecor.tex("mat"))
	if dome or cote:
		# Dôme et Pacific Fury : carte de profondeur des ornières (la même que la physique), parallaxe et ombre
		# propre selon le niveau des matériaux (Low : normales renforcées et couleur seulement). L'ombre du creux
		# va vers les projecteurs du Dôme, vers le soleil bas de la côte.
		var lv := Quality.level()
		mat.set_shader_parameter("rut_tex", marks.dep_tex)
		mat.set_shader_parameter("rut_lo", marks.dlo_tex)
		mat.set_shader_parameter("rut_steps", [0, 8, 12, 20][lv])
		mat.set_shader_parameter("sh_steps", [0, 4, 6, 8][lv])
		mat.set_shader_parameter("rut_gain", 1.8 if lv == 0 else 1.4)
		mat.set_shader_parameter("key_dir", (DOME_KEY if dome else CoteData.SUN).normalized())
		if cote and lv > 0:      # dune verte : le tapis d'herbe du Stade et de la Clairière
			mat.set_shader_parameter("pel_on", true)
			mat.set_shader_parameter("pel_tex", load("res://assets/arenas/ground/pelouse.webp"))
	if marks.mire:
		# Boue : mêmes ornières que Pacific Fury (carte, parallaxe, ombre propre), dans le sol commun. L'ombre du creux suit
		# le soleil (Weather, key_dir) ; la Casse auto n'a que des lampes : pentes et fond sombre seulement.
		var lr := Quality.level()
		mat.set_shader_parameter("ruts", true)
		mat.set_shader_parameter("rut_tex", marks.dep_tex)
		mat.set_shader_parameter("rut_lo", marks.dlo_tex)
		mat.set_shader_parameter("rut_steps", [0, 8, 12, 20][lr])
		mat.set_shader_parameter("sh_steps", 0 if kind == CASSE else [0, 4, 6, 8][lr])
		mat.set_shader_parameter("rut_gain", 1.8 if lr == 0 else 1.4)
	if pel:
		mat.set_shader_parameter("pel_on", true)
		if kind == BOIS:
			mat.set_shader_parameter("pel_vert", Vector4(0.8, 0.95, 0.8, 0.95))
		mat.set_shader_parameter("pel_tex", load("res://assets/arenas/ground/pelouse.webp"))
	mat.set_shader_parameter("ground_col", marks.col_tex)
	mat.set_shader_parameter("ground_bump", marks.bump_tex)
	mat.set_shader_parameter("ground_rt", load("res://assets/arenas/ground/%s_rt.webp" % FILES[kind]))
	mat.set_shader_parameter("g_origin", Vector2(data.origin_x, data.origin_z))
	mat.set_shader_parameter("g_size", Vector2(data.cells_x, data.cells_z))
	mat.set_shader_parameter("hq", Quality.hq())
	mat.set_shader_parameter("xq", Quality.xq())     # xHigh : détail du sol en pavage hexagonal
	mat.set_shader_parameter("sand", 1.0 if kind in Tribune.KINDS else 0.0)     # terre claire de la peinture : case « sable »
	if after_rain:
		mat.set_shader_parameter("after_rain", 1.0)
		mat.set_shader_parameter("oil_film", 1.0 if Quality.level() > 0 else 0.0)
		mat.set_shader_parameter("spill", Vector4(data.half_x - 3.0, 0.0, 22.0, 1.0))   # reflet chaud devant le hangar
	# Réglage Textures : détail de l'atlas 1K, 2K ou 4K, ou détail procédural (« Simples »).
	var tx := clampi(Quality.value("tx"), 0, 3)
	mat.set_shader_parameter("pbr", tx >= 1)
	if Quality.level() > 0 and kind != VOLCAN:
		# Variation large du ton (le grain seul se répète à l'oeil) ; Low garde son sol.
		mat.set_shader_parameter("macro_on", 1.0)
		mat.set_shader_parameter("macro_tex", load("res://assets/textures/macro.webp"))
		if SABLES.has(kind):
			mat.set_shader_parameter("macro_2", Quality.hq() and not Quality._phone())      # seconde lecture, plus fine
			mat.set_shader_parameter("sab_leger", kind == ALASKA and Quality._phone())      # neige sur téléphone : lectures réduites
	if Quality.level() > 0 and not (dome or cote or kind == VOLCAN or kind == ALASKA):
		if kind == SKATEPARK:
			mat.set_shader_parameter("macro_k", Vector2(0.45, 0.0))      # béton taloché : à peine nuageux
		mat.set_shader_parameter("gris", 0.75 if kind == PARKING else 0.0)
		mat.set_shader_parameter("brune", kind == MAIS)
		mat.set_shader_parameter("traits", Quality.hq() and kind != MAIS and not Quality._phone())
		mat.set_shader_parameter("bord_tar", Quality.hq() and (kind in Tribune.KINDS or kind == BOIS))
	if kind == ALASKA:
		mat.set_shader_parameter("pbr", tx >= 1 and Quality.level() > 0)      # neige en relief dès Standard ; Low garde son grain calculé
	if (kind == VOLCAN or kind == ALASKA) and Quality.level() == 0:
		pass                                   # matière propre au volcan, neige calculée : ni atlas ni relief
	elif beton():
		# Béton lissé : ses deux images de détail à la place de l'atlas, pas de relief par couches.
		mat.set_shader_parameter("mat_tex", Tribune.tex("skatepark_beton_r"))
		if tx >= 1:
			for k: String in ["grain", "usure"]:
				mat.set_shader_parameter(k + "_tex", Tribune.tex("beton_%s%s.jpg" % [k, "1k" if tx == 1 else "2k"]))
		else:
			mat.set_shader_parameter("grain_tex", load("res://assets/arenas/ground/detail_a.webp"))
	elif kind == VOLCAN:
		# La hauteur est dans volcan_mat, quel que soit le réglage Textures ; téléphones : sans relief ajouté.
		var rv := Vector3(0.0, 0.0, 20.0) if Quality._phone() else Quality.relief()
		mat.set_shader_parameter("rl_steps", int(rv.x))
		mat.set_shader_parameter("rl_sh", int(rv.y))
		mat.set_shader_parameter("rl_dist", rv.z)
	elif tx >= 1:
		# Hauteur dans l'image du sol : relief (parallaxe et ombre propre) selon le niveau des matériaux.
		var rl := Vector3(0.0, 0.0, 20.0) if kind == ALASKA and Quality._phone() else Quality.relief()      # neige sur téléphone : ses pentes seules
		mat.set_shader_parameter("rl_steps", int(rl.x))
		mat.set_shader_parameter("rl_sh", 0 if kind == CASSE else int(rl.y))      # Casse auto : des lampes, pas de soleil
		mat.set_shader_parameter("rl_dist", rl.z)
		if sable_vif():
			var ts := "512" if tx == 1 else "1k"
			mat.set_shader_parameter("grains", true)
			mat.set_shader_parameter("leger", Quality._phone())
			mat.set_shader_parameter("mottes_tex", Tribune.tex("sable_mottes%s.jpg" % ts))
			mat.set_shader_parameter("grains_tex", Tribune.tex("sable_grains%s.jpg" % ts))
		elif SABLES.has(kind):
			var sb: Array = SABLES[kind]
			mat.set_shader_parameter("sable_tex", Tribune.tex("%s%s.jpg" % [sb[0], ["", "512", "1k", "2k"][tx]]))
			mat.set_shader_parameter("sab", Vector3(sb[1], sb[2], sb[3]))
		else:
			var tz: String = ["", "1k", "2k", "4k"][tx]
			mat.set_shader_parameter("atlas_albedo", Tribune.tex("ground_a%s.webp" % tz))
			mat.set_shader_parameter("atlas_normal", load("res://assets/textures/ground_n%s.jpg" % tz))
	elif not SABLES.has(kind):
		mat.set_shader_parameter("det_tex", load("res://assets/arenas/ground/detail_g.webp"))
		mat.set_shader_parameter("asp_tex", load("res://assets/arenas/ground/detail_a.webp"))
	mat.set_shader_parameter("ripples", load("res://assets/textures/ripples.png"))
	if kind == MAIS:
		mat.set_shader_parameter("relief", 0.5)
	if kind == BOIS:
		# Ombre des séquoias : la peinture prend le relais des vraies ombres là où elles s'arrêtent (partout sans ombres).
		mat.set_shader_parameter("shade_tint", Vector3(0.30, 0.38, 0.52))
		mat.set_shader_parameter("couvert", 0.88)
		mat.set_shader_parameter("relief", 0.55)     # sous les arbres, la terre humide renvoie moins le ciel
		if not Quality.hq():                         # Standard : le grain s'arrête plus près, ses deux épaisseurs ne se mêlent que sur une couture étroite
			mat.set_shader_parameter("grain_r", Vector4(16.0, 44.0, 0.4665, 0.5335))
	if kind == SKATEPARK:
		mat.set_shader_parameter("grain", 0.65 if tx >= 1 else 0.35)      # béton coulé et lissé, pas un enrobé
		mat.set_shader_parameter("fissures", false)  # ni faïençage : les dalles ont leurs joints sciés
	if kind in Tribune.KINDS:
		# Usure du circuit (tools/gen_usure.py), par-dessus le grain et le relief de l'atlas.
		mat.set_shader_parameter("usure", true)
		mat.set_shader_parameter("asp_tex", Tribune.tex("usure" + ("4k" if Quality.pc() else "2k" if tx >= 2 else "1k")))
		mat.set_shader_parameter("usure_c", Vector3(1.52, 1.58, 1.68) if kind == CLAIRIERE else Vector3(1.9, 1.9, 1.9))
		if not Quality.hq():      # Standard : grain arrêté plus près, une seule lecture de l'atlas presque partout
			mat.set_shader_parameter("grain_r", Vector4(22.0, 60.0, 0.41, 0.59))
	if kind == PARKING and Quality.level() > 0 and not Quality._phone():
		# La même usure sur l'enrobé du parking, sans resserrer la peinture ; Low et téléphones : inchangés (aucune image de plus).
		mat.set_shader_parameter("usure", true)
		mat.set_shader_parameter("usure_plat", 0.0)
		if not Quality.hq():      # Standard : grain arrêté plus près, comme au Stade et comme dans le jeu web
			mat.set_shader_parameter("grain_r", Vector4(22.0, 60.0, 0.41, 0.59))
		mat.set_shader_parameter("asp_tex", Tribune.tex("usure" + ("4k" if Quality.pc() else "2k" if tx >= 2 else "1k")))
	ground_mat = mat
	mesh.surface_set_material(0, mat)

	var mi := MeshInstance3D.new()
	mi.name = "Sol"
	mi.mesh = mesh
	if kind == CITY or kind == CASSE:
		mi.layers = GROUND_LAYER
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
	if kind == VOLCAN:
		pits = VolcanPits.new(self)
		add_child(pits)
		bombs = VolcanBombs.new(self)
		add_child(bombs)
		pits.pierce(h2)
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
	if kind == COTE:
		# Les roues descendent de 14 cm dans le sable, pas la caisse : là où la pente commence, au pied de la dune, elle se posait
		# dessus et la voiture restait plantée. Les caisses ont donc leur propre sol, plus bas d'autant (Car.setup).
		hull_body = StaticBody3D.new()
		hull_body.name = "SolCaisses"
		hull_body.collision_layer = Car.LAYER_CAISSE
		hull_body.collision_mask = 0
		hull_body.position.y = -HULL_DROP
		if kind == COTE:
			# La caisse glisse sur le sable : à 0,55, un véhicule bas restait posé sur le ventre au pied du bord ou du ravin.
			var pm := PhysicsMaterial.new()
			pm.friction = 0.25
			hull_body.physics_material_override = pm
		var s2 := CollisionShape3D.new()
		s2.shape = hm
		s2.scale = shape.scale
		hull_body.add_child(s2)
		add_child(hull_body)
		# Lots de pierres de CoteData.BOSSES : des bosses sous les roues, hors du relief (ctBos du jeu web).
		var bo := ConcavePolygonShape3D.new()
		bo.set_faces(_bosses())
		var s3 := CollisionShape3D.new()      # sous les roues seulement : la caisse y restait posée sur le ventre (le jeu web n'a pas ce contact)
		s3.shape = bo
		body.add_child(s3)
	if pits:
		pits.build(body)


## Surface des bosses de Pacific Fury : relief + CoteData.bosse, tous les 20 cm, là où une pierre dépasse.
func _bosses() -> PackedVector3Array:
	const PAS := 0.2
	var vu := {}
	var out := PackedVector3Array()
	for b: Array in CoteData.BOSSES:
		var r := float(b[3]) + PAS
		for i in range(floori((float(b[0]) - r) / PAS), ceili((float(b[0]) + r) / PAS)):
			for j in range(floori((float(b[1]) - r) / PAS), ceili((float(b[1]) + r) / PAS)):
				if vu.has(Vector2i(i, j)):
					continue
				vu[Vector2i(i, j)] = true
				var q: Array[Vector3] = []
				var h := 0.0
				for d: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1)]:
					var x := (i + d.x) * PAS
					var z := (j + d.y) * PAS
					var e := CoteData.bosse(x, z)
					h = maxf(h, e)
					q.append(Vector3(x, height_at(x, z) + e, z))
				if h > 0.002:
					out.append_array([q[0], q[1], q[2], q[0], q[2], q[3]])
	return out


## Skatepark à partir de Standard : béton coulé lissé (ground_beton.gdshader, images skatepark_beton_*) ; le Low garde son sol.
## Fixé au premier appel : la peinture remise entre deux matchs reste celle du shader si le réglage a changé sans rechargement.
func beton() -> bool:
	if _beton < 0:
		_beton = int(kind == SKATEPARK and Quality.level() > 0)
	return _beton == 1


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
	if kind == ALASKA or kind == BOIS:      # bord irrégulier : les sommets du contour (tools/alaska_plan.py, bois_plan.py), un tous les 2 m
		corners = []
		var out: Array = AlaskaData.OUT if kind == ALASKA else BoisData.OUT
		for i in range(0, out.size(), 2):
			pts.append(Vector2(out[i], out[i + 1]))
	if kind == VOLCAN:      # idem (tools/volcan_plan.py)
		corners = []
		pts = VolcanData.pts(VolcanData.OUT)
	for q in corners.size():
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
	if kind == MAIS:        # clôture basse en planches grises, lisse blanchie à la chaux (_fence)
		red = Color.hex(0x8f7f68ff).srgb_to_linear()
		white = Color.hex(0xa39378ff).srgb_to_linear()
	var tb := kind in Tribune.KINDS      # blocs de béton peints ou madriers (shaders/muret.gdshader)
	# Dès Standard : images usées à deux rangées (tools/gen_barriere.py), aussi au Dôme, à la Casse auto et au Parking.
	var usure := Quality.level() > 0 and (tb or kind == DOME or kind == CASSE or kind == PARKING)
	var mur := tb or usure
	var teintes: Array[Vector3] = [Vector3.ONE, Vector3.ONE]     # blocs rouges, puis clairs : ces trois arènes reprennent le béton du Stade, teinté à leurs couleurs
	if not tb and after_rain:
		teintes = [Vector3(0.64, 0.62, 0.62), Vector3(0.64, 0.62, 0.62)]
	elif not tb:
		teintes = [Vector3(1.22, 0.86, 0.8), Vector3(1.18, 1.18, 1.18)]
	var vus := {}                             # variante déjà posée à chaque tronçon
	var wr := RandomNumberGenerator.new()
	wr.seed = 77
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
		if kind == MAIS:
			_fence(st, p0, p1, height_at(p0.x, p0.y), i, red if i % 3 == 0 else white)
			_quad(cst, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, ctop, p1.y), Vector3(p0.x, ctop, p0.y), u, seg)
			u += seg
			continue
		if mur:
			var c := wr.randf_range(0.44, 0.54)
			var neuf := kind == CLAIRIERE and _repaired((p0 + p1) * 0.5)     # planches neuves d'une réparation
			var case_k := i % 4
			var miroir := false
			var rangee := -1
			if not usure:
				st.set_color(Color(c * 1.8, c * 1.65, c * 1.35) if neuf else Color(c, c, c))
			else:
				var u_ := _usure_bloc(pts, i, neuf, vus)
				case_k = u_[0]
				miroir = u_[1]
				rangee = u_[2]
				var w: float = u_[3]
				var teinte := teintes[i % 2]
				st.set_color(Color(c * 1.8, c * 1.65, c * 1.35) if neuf else Color(c * teinte.x * (1.04 - 0.2 * w), c * teinte.y * (1.04 - 0.23 * w), c * teinte.z * (1.04 - 0.28 * w)))
			_block(st, [Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, top, p1.y), Vector3(p0.x, top, p0.y)], case_k, [1.0 + (top - WALL_H - y0) / WALL_H, 1.0 + (top - WALL_H - y1) / WALL_H, 0.0, 0.0], miroir, rangee)
			_block(st, [Vector3(p0.x, top, p0.y), Vector3(p1.x, top, p1.y), Vector3(o1.x, top, o1.y), Vector3(o0.x, top, o0.y)], case_k, [0.02, 0.02, 0.1, 0.1], miroir, rangee)
			_block(st, [Vector3(o0.x, top, o0.y), Vector3(o1.x, top, o1.y), Vector3(o1.x, 0.0, o1.y), Vector3(o0.x, 0.0, o0.y)], case_k, [0.0, 0.0, top / WALL_H, top / WALL_H], miroir, rangee)
			_quad(cst, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, ctop, p1.y), Vector3(p0.x, ctop, p0.y), u, seg)
			u += seg
			continue
		# face intérieure, dessus, face extérieure
		_quad(st, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, top, p1.y), Vector3(p0.x, top, p0.y), u, seg)
		_quad(st, Vector3(p0.x, top, p0.y), Vector3(p1.x, top, p1.y), Vector3(o1.x, top, o1.y), Vector3(o0.x, top, o0.y), u, seg)
		_quad(st, Vector3(o0.x, top, o0.y), Vector3(o1.x, top, o1.y), Vector3(o1.x, 0.0, o1.y), Vector3(o0.x, 0.0, o0.y), u, seg)
		if kind == ALASKA or kind == BOIS or kind == VOLCAN or kind == COTE:      # relief : le mur invisible suit le sol (Alaska : plateau à 6 m, gouffre à -18 m ; côte : de la mer à la dune verte, 22 m)
			var hm := 14.0 if kind == COTE else WALL_COL_H      # Pacific Fury : un souffle sur une crête envoie un véhicule plus haut que 6 m
			_quad(cst, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, y1 + 0.3 + hm, p1.y), Vector3(p0.x, y0 + 0.3 + hm, p0.y), u, seg)
		else:
			_quad(cst, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, ctop, p1.y), Vector3(p0.x, ctop, p0.y), u, seg)
		u += seg
	st.generate_normals()
	if mur:
		st.generate_tangents()
	var mesh := st.commit()
	mesh.surface_set_material(0, _wall_material(usure) if mur else ArenaDecor.grime(0xffffff, 0.85, 1.1, 0.22, 0.85, false, true))
	var mi := MeshInstance3D.new()
	mi.name = "Mur"
	mi.mesh = mesh
	# City : les façades bordent la chaussée (CityDecor), le mur n'est qu'une collision ; Skatepark : la barrière
	# bâchée qui suit le sol est dans SkateDecor ; Alaska : les talus de neige et la paroi sont dans AlaskaDecor.
	# Pacific Fury : ganivelles, maisons, clôture militaire et ligne de bouées (CoteDecor).
	# Une promenade dans les bois : troncs couchés, rochers et clôture de rondins (BoisDecor) ; volcan : glissières
	# ajourées et parois de roche (VolcanDecor).
	mi.visible = kind != CITY and kind != SKATEPARK and kind != ALASKA and kind != COTE and kind != BOIS and kind != VOLCAN
	mi.set_meta("pres", kind == CASSE)
	add_child(mi)
	var body := StaticBody3D.new()
	body.name = "MurCollision"
	var shape := CollisionShape3D.new()
	var cshape := cst.commit().create_trimesh_shape()
	cshape.backface_collision = kind != COTE
	shape.shape = cshape
	body.add_child(shape)
	if kind == COTE:
		# Quatre murs pleins derrière la feuille : sous un gros choc, un véhicule la traversait à moitié et y restait pris.
		for q: Array in [[data.half_x + 4.0, 0.0, 8.0, data.half_z * 2.0], [-data.half_x - 4.0, 0.0, 8.0, data.half_z * 2.0],
				[0.0, data.half_z + 4.0, data.half_x * 2.0, 8.0], [0.0, -data.half_z - 4.0, data.half_x * 2.0, 8.0]]:
			var plein := BoxShape3D.new()
			plein.size = Vector3(q[2], 60.0, q[3])
			var cs := CollisionShape3D.new()
			cs.shape = plein
			cs.position = Vector3(q[0], 10.0, q[1])
			body.add_child(cs)
	add_child(body)


## Champ de maïs : un tronçon de clôture, deux planches et une lisse claire sur un poteau. On voit les champs au
## travers, et la lisse (1 m) dit où s'arrête l'aire. Même découpage que FENCE dans docs/index.html.
func _fence(st: SurfaceTool, p0: Vector2, p1: Vector2, y: float, i: int, wood: Color) -> void:
	var n := sdf_normal((p0.x + p1.x) * 0.5, (p0.y + p1.y) * 0.5)
	var t := (p1 - p0).normalized()
	var l := p0.distance_to(p1) + 0.02
	var h := fposmod(sin(i * 12.9898) * 43758.5453, 1.0)
	var chaux := Color.hex(0xc4bba4ff).srgb_to_linear()
	# [début le long du tronçon, longueur, profondeur, épaisseur, bas, haut, couleur]
	for b: Array in [[0.0, l, 0.02, 0.07, 0.2 + 0.03 * h, 0.44, wood], [0.0, l, 0.02, 0.07, 0.52, 0.75 - 0.03 * h, wood * (0.86 + 0.2 * h)],
			[0.0, l, 0.0, 0.2, 0.86, 1.0, chaux], [-0.09, 0.18, 0.09, 0.18, -0.3, 0.95 + 0.12 * h, wood * 0.8]]:
		var a := p0 + t * float(b[0]) + n * float(b[2])
		var c := a + t * float(b[1])
		var e := n * float(b[3])
		var y0: float = y + float(b[4])
		var y1: float = y + float(b[5])
		var col: Color = b[6]
		st.set_color(Color(col.r, col.g, col.b))
		var q := [Vector3(a.x, y0, a.y), Vector3(c.x, y0, c.y), Vector3(c.x + e.x, y0, c.y + e.y), Vector3(a.x + e.x, y0, a.y + e.y)]
		var up := Vector3(0.0, y1 - y0, 0.0)
		_quad(st, q[0], q[1], q[1] + up, q[0] + up, 0.0, 1.0)
		_quad(st, q[0] + up, q[1] + up, q[2] + up, q[3] + up, 0.0, 1.0)
		_quad(st, q[3] + up, q[2] + up, q[2], q[3], 0.0, 1.0)
		_quad(st, q[3], q[2], q[1], q[0], 0.0, 1.0)
		if float(b[1]) < 1.0:
			_quad(st, q[3], q[0], q[0] + up, q[3] + up, 0.0, 1.0)
			_quad(st, q[1], q[2], q[2] + up, q[1] + up, 0.0, 1.0)


## Usure d'un tronçon (même règle que le jeu web) : [case de l'image, miroir, rangée (0 : bloc courant, 1 : virage ou choc),
## salissure large 0 à 1]. Forte dans les virages et çà et là en ligne droite ; béton : même couleur une fois sur deux, jamais
## le même bloc que les trois voisins de sa couleur ; bois : jamais le même que les trois voisins.
func _usure_bloc(pts: PackedVector2Array, i: int, neuf: bool, vus: Dictionary) -> Array:
	var n := pts.size()
	var cap := func(j: int) -> float:
		var d: Vector2 = pts[posmod(j + 1, n)] - pts[posmod(j, n)]
		return atan2(d.x, d.y)
	var virage := absf(wrapf(float(cap.call(i + 1)) - float(cap.call(i - 1)), -PI, PI)) * 0.5 > 0.04
	var dur := not neuf and _tirage(i, 1) < (0.85 if virage else 0.16)
	var bois := kind == CLAIRIERE
	var c := 0
	for essai in 9:
		c = int(_tirage(i, 2 + essai) * (8 if bois else 4))
		var cle := c + (8 if dur else 0)
		if (([1, 2, 3] if bois else [2, 4, 6]) as Array).all(func(o: int) -> bool: return vus.get(i - o, -1) != cle):
			break
	vus[i] = c + (8 if dur else 0)
	var s := i * 2.0
	var w := clampf(0.5 + 0.34 * sin(s * 0.273 + 1.3) + 0.22 * sin(s * 0.648 + 4.2) + (0.2 if virage else 0.0), 0.0, 1.0)
	return [(c & 3) if bois else i % 2 + 2 * (c & 1), (c & (4 if bois else 2)) != 0, 1 if dur else 0, w]


## Tirage fixe de 0 à 1 (h1 du jeu web).
static func _tirage(i: int, j: int) -> float:
	var v := sin(i * 12.9898 + j * 78.233) * 43758.5453
	return v - floorf(v)


## Un bloc du muret texturé : case k (0 à 3) de l'image en largeur, v (0 en haut, 1 au pied du bloc) à chaque sommet.
## rangee : -1 pour les images à une rangée ; 0 ou 1 pour les images usées (rangée du bas rangée la tête en bas).
func _block(st: SurfaceTool, q: Array, k: int, v: Array, miroir := false, rangee := -1) -> void:
	var u0 := (k + (1 if miroir else 0)) * 0.25
	var u1 := (k + (0 if miroir else 1)) * 0.25
	var t: Array = v
	if rangee == 0:
		t = v.map(func(x: float) -> float: return x * 0.5)
	elif rangee == 1:
		t = v.map(func(x: float) -> float: return 1.0 - x * 0.5)
	var uv := [Vector2(u0, t[0]), Vector2(u1, t[1]), Vector2(u1, t[2]), Vector2(u0, t[3])]
	for i in [0, 2, 1, 0, 3, 2]:
		st.set_uv(uv[i])
		st.add_vertex(q[i])


func _wall_material(usure := false) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var n := "barriere_" + ("bois" if kind == CLAIRIERE else "beton") + ("_u" if usure else "")
	m.shader = preload("res://shaders/muret.gdshader")
	m.set_shader_parameter("image", Tribune.tex(n + "_a"))
	m.set_shader_parameter("relief", Quality.hq())
	if Quality.hq():
		m.set_shader_parameter("bosses", Tribune.tex(n + "_n"))
	m.set_shader_parameter("roughness", 0.9 if kind == CLAIRIERE else 0.82)
	return m


## Clairière : trois endroits de la barrière réparés avec du bois neuf (même règle que le jeu web).
static func _repaired(p: Vector2) -> bool:
	var a := atan2(p.y, p.x)
	for r in [0.38, 2.31, -1.12]:
		if absf(wrapf(a - r, -PI, PI)) < 0.022:
			return true
	return false


## Parking : obstacles solides de l'enceinte. Les îlots plantés (ParkingZone.ISL) se franchissent : ils ne sont
## qu'un relief de 0,18 m dans le terrain (tools/gen_arenas.py), la haie s'écrase et l'arbre plie (ParkingZone) ;
## seuls les poteaux des quatre lampadaires d'îlot restent solides. Les carcasses brûlées (WRECKS) aussi.
func _build_islands() -> void:
	var body := StaticBody3D.new()
	body.name = "Ilots"
	add_child(body)
	for p in ParkingZone.island_lamps():
		var cs := CollisionShape3D.new()
		var shp := CylinderShape3D.new()
		shp.radius = 0.16
		shp.height = 7.6
		cs.shape = shp
		cs.position = Vector3(p.x, 3.8, p.y)
		body.add_child(cs)
		obstacles.append(Vector3(p.x, p.y, 0.6))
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


## City : collision des îlots bâtis (un prisme convexe par morceau d'îlot, 14 m de haut) et des
## obstacles fixes (arbres, voitures garées). Les façades sont posées par CityDecor.
func _build_blocks() -> void:
	var body := StaticBody3D.new()
	body.name = "Ilots"
	add_child(body)
	for p: PackedVector2Array in blocks:
		for part: PackedVector2Array in Geometry2D.decompose_polygon_in_convex(p):
			var pts := PackedVector3Array()
			for q in part:
				pts.append(Vector3(q.x, -1.0, q.y))
				pts.append(Vector3(q.x, 14.0, q.y))
			var shp := ConvexPolygonShape3D.new()
			shp.points = pts
			var cs := CollisionShape3D.new()
			cs.shape = shp
			body.add_child(cs)
	for o: Array in CityData.FIXED:
		var shp := CylinderShape3D.new()
		shp.radius = o[2]
		shp.height = o[3]
		var cs := CollisionShape3D.new()
		cs.shape = shp
		cs.position = Vector3(o[0], height_at(o[0], o[1]) + o[3] * 0.5, o[1])
		body.add_child(cs)
		obstacles.append(Vector3(o[0], o[1], o[2]))


## Pacific Fury : piles de l'arche (CoteData.PIERS), roches et troncs (CoteData.SOLIDES, tools/poses/cote.json), un cylindre chacun, que
## l'IA contourne ; hôtel de plage et maisons jumelles
## (CoteData.BLOCKS, prismes convexes plus hauts que tout saut). L'habillage est posé par CoteDecor.
func _build_rocks() -> void:
	var body := StaticBody3D.new()
	body.name = "Constructions"
	add_child(body)
	for p: PackedVector2Array in blocks:
		for part: PackedVector2Array in Geometry2D.decompose_polygon_in_convex(p):
			var pts := PackedVector3Array()
			for q in part:
				pts.append(Vector3(q.x, 8.0, q.y))
				pts.append(Vector3(q.x, 34.0, q.y))
			var prism := ConvexPolygonShape3D.new()
			prism.points = pts
			var ps := CollisionShape3D.new()
			ps.shape = prism
			body.add_child(ps)
	for p: Array in CoteData.PIERS:
		var shp := CylinderShape3D.new()
		shp.radius = CoteData.ARCH[4]
		shp.height = float(CoteData.ARCH[3]) + 1.0
		var cs := CollisionShape3D.new()
		cs.shape = shp
		cs.position = Vector3(p[0], height_at(p[0], p[1]) + shp.height * 0.5 - 1.0, p[1])
		body.add_child(cs)
	for s: Array in CoteData.SOLIDES:
		var bas := height_at(s[0], s[1]) - 1.5
		var shp := CylinderShape3D.new()
		shp.radius = s[3]
		shp.height = float(s[2]) - bas
		var cs := CollisionShape3D.new()
		cs.shape = shp
		cs.position = Vector3(s[0], bas + shp.height * 0.5, s[1])
		body.add_child(cs)
	for o: Array in CoteData.OBST:
		obstacles.append(Vector3(o[0], o[1], o[2]))


## Une promenade dans les bois : troncs des séquoias, rochers, appuis du tronc couché et piliers du portique (BoisData.SOLIDS, un
## cylindre chacun, que l'IA contourne) ; garde-corps du pont, une boîte par tronçon de 4 m qui suit la cambrure du tablier et monte
## à 3 m au-dessus (un camion lancé passerait par-dessus un vrai garde-corps). L'habillage est posé par BoisDecor.
func _build_bois() -> void:
	var body := StaticBody3D.new()
	body.name = "BoisFixes"
	add_child(body)
	for o: Array in BoisData.SOLIDS:
		var cyl := CylinderShape3D.new()
		cyl.radius = o[2]
		cyl.height = float(o[3]) + 2.0
		var cs := CollisionShape3D.new()
		cs.shape = cyl
		cs.position = Vector3(o[0], height_at(o[0], o[1]) + cyl.height * 0.5 - 2.0, o[1])
		body.add_child(cs)
	for o: Array in BoisData.OBST:
		obstacles.append(Vector3(o[0], o[1], o[2]))
	var b: Array = BoisData.BRIDGE
	var ax := Vector2(b[2], b[3])
	var n := 10
	var l := float(b[4]) * 2.0 / n
	for sd: float in [-1.0, 1.0]:
		for i in n:
			var u := -float(b[4]) + l * (i + 0.5)
			var c := Vector2(b[0], b[1]) + ax * u + Vector2(-ax.y, ax.x) * sd * float(BoisData.RAIL[0])
			var shp := BoxShape3D.new()
			shp.size = Vector3(l + 0.05, 5.0, float(BoisData.RAIL[1]) * 2.0)
			var cs := CollisionShape3D.new()
			cs.shape = shp
			cs.position = Vector3(c.x, height_at(c.x, c.y) + 0.5, c.y)
			cs.rotation.y = -ax.angle()
			body.add_child(cs)
		for e: float in [-1.0, 1.0]:                  # ailes évasées aux deux bouts
			var pv := Vector2(-ax.y, ax.x)
			var o := Vector2(b[0], b[1]) + ax * e * float(b[4]) + pv * sd * float(BoisData.RAIL[0])
			var d := ax * e * float(BoisData.WING[0]) + pv * sd * float(BoisData.WING[1])
			var shp := BoxShape3D.new()
			shp.size = Vector3(d.length() + 0.2, 5.0, float(BoisData.RAIL[1]) * 2.0)
			var cs := CollisionShape3D.new()
			cs.shape = shp
			var m := o + d * 0.5
			cs.position = Vector3(m.x, height_at(m.x, m.y) + 0.5, m.y)
			cs.rotation.y = -d.angle()
			body.add_child(cs)


## Réveil du volcan : l'îlot de basalte entre le tunnel et la caldeira (prismes convexes, plus hauts que tout saut), la
## voûte du tunnel (une boîte tous les 5 m le long de l'axe) et les trois orgues pleines de l'aire, que l'IA contourne.
func _build_volcan() -> void:
	var body := StaticBody3D.new()
	body.name = "Basalte"
	add_child(body)
	for part: PackedVector2Array in Geometry2D.decompose_polygon_in_convex(blocks[0]):
		var pts := PackedVector3Array()
		for q in part:
			pts.append(Vector3(q.x, -2.0, q.y))
			pts.append(Vector3(q.x, 26.0, q.y))
		var prism := ConvexPolygonShape3D.new()
		prism.points = pts
		var ps := CollisionShape3D.new()
		ps.shape = prism
		body.add_child(ps)
	var tu: Array = VolcanData.TUN
	var z := float(tu[4]) + 2.5
	while z < float(tu[5]):
		var x := VolcanData.tun_x(z)
		var slab := BoxShape3D.new()
		slab.size = Vector3(float(tu[6]) * 2.0 + 3.0, 3.0, 5.4)
		var ss := CollisionShape3D.new()
		ss.shape = slab
		ss.transform = Transform3D(Basis(Vector3.UP, atan2(VolcanData.tun_x(z + 1.0) - x, 1.0)), Vector3(x, height_at(x, z) + float(tu[7]) + 1.7, z))
		body.add_child(ss)
		z += 5.0
	for r: Array in VolcanData.ROCKS:
		var cyl := CylinderShape3D.new()
		cyl.radius = r[2]
		cyl.height = float(r[3]) + 1.0
		var cs := CollisionShape3D.new()
		cs.shape = cyl
		cs.position = Vector3(r[0], height_at(r[0], r[1]) + cyl.height * 0.5 - 1.0, r[1])
		body.add_child(cs)
		obstacles.append(Vector3(r[0], r[1], r[2]))


## Skatepark : mur plein et garde-corps de la grande rampe, côté piste (SkateData.RAIL). Une boîte tous les 3 m,
## du sol à 4 m au-dessus du dessus de la rampe (un camion lancé franchissait une collision de 1,1 m) ; l'habillage,
## plus bas, est posé par SkateDecor.
func _build_rail() -> void:
	var body := StaticBody3D.new()
	body.name = "GardeCorps"
	add_child(body)
	var r: Array = SkateData.RAIL
	var n := int(ceil((float(r[1]) - float(r[0])) / 3.0))
	var dx := (float(r[1]) - float(r[0])) / n
	for i in n:
		var x0 := float(r[0]) + dx * i
		var zi := float(r[2]) - float(r[3]) - 0.6          # juste derrière le garde-corps, sur le dessus
		var top := maxf(height_at(x0, zi), height_at(x0 + dx, zi)) + 4.0
		var shp := BoxShape3D.new()
		shp.size = Vector3(dx, top + 1.0, float(r[3]) * 2.0)
		var cs := CollisionShape3D.new()
		cs.shape = shp
		cs.position = Vector3(x0 + dx * 0.5, (top - 1.0) * 0.5, float(r[2]))
		body.add_child(cs)


## Alaska : obstacles fixes de l'aire (AlaskaData.obstacles : rochers et troncs de sapins, un cylindre chacun, que
## l'IA contourne) et garde-corps du pont de rondins (une boîte par garde-corps, montée de 3 m au-dessus du tablier
## pour qu'un camion lancé ne passe pas par-dessus). L'habillage est posé par AlaskaDecor.
func _build_alaska() -> void:
	var body := StaticBody3D.new()
	body.name = "AlaskaFixes"
	add_child(body)
	for o: Vector4 in AlaskaData.obstacles():
		var cyl := CylinderShape3D.new()
		cyl.radius = o.z
		cyl.height = o.w + 2.0
		var cs := CollisionShape3D.new()
		cs.shape = cyl
		cs.position = Vector3(o.x, height_at(o.x, o.y) + o.w * 0.5 - 1.0, o.y)
		body.add_child(cs)
		obstacles.append(Vector3(o.x, o.y, o.z))
	# Glace fragile : le terrain s'arrête à z = 80, la glace continue jusqu'au bord physique.
	var ice_box := BoxShape3D.new()
	ice_box.size = Vector3(data.cells_x + 20.0, 2.0, 60.0)
	var ics := CollisionShape3D.new()
	ics.shape = ice_box
	ics.position = Vector3(0.0, height_at(0.0, 200.0) - 1.0, data.origin_z + 30.0)
	body.add_child(ics)
	var top: float = height_at(AlaskaData.BRIDGE[0], AlaskaData.BRIDGE[1]) + 3.0
	for r: Array in AlaskaData.RAILS:
		var shp := BoxShape3D.new()
		shp.size = Vector3(AlaskaData.RAIL_T * 2.0, top + 3.0, float(r[2]) - float(r[1]))
		var cs := CollisionShape3D.new()
		cs.shape = shp
		cs.position = Vector3(r[0], (top - 3.0) * 0.5, (float(r[1]) + float(r[2])) * 0.5)
		body.add_child(cs)
		# l'IA évite les deux bouts et le milieu de chaque garde-corps
		for k in 5:
			obstacles.append(Vector3(r[0], lerpf(r[1], r[2], k / 4.0), 0.4))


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
	var neuf := Quality.level() > 0      # tôle écaillée (CasseNight.tole_mat) ; Low inchangé
	var xr := RandomNumberGenerator.new()      # graine et usure de chaque épave : la suite de rng reste la même
	xr.seed = 4243
	var per: Array = []     # par modèle : [transformation, couleur, données] de chaque épave
	for _m in shapes.size():
		per.append([])
	for s in STACKS:
		var x: float = s[0]
		var z: float = s[1]
		var a: float = s[2]
		var lv: int = s[3]
		var y0 := height_at(x, z) - 0.12
		var rot := Basis(Vector3.UP, a)
		var av := -1
		for l in lv:
			# La caisse est modélisée avant vers +Z : on la couche le long de la pile, tête-bêche au hasard.
			var yaw := a + PI * 0.5 + (PI if rng.randf() < 0.5 else 0.0) + rng.randf_range(-0.07, 0.07)
			var b := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, rng.randf_range(-0.025, 0.025)) * Basis(Vector3.FORWARD, rng.randf_range(-0.025, 0.025))
			var o := Vector3(x + rng.randf_range(-0.15, 0.15), y0 + l * STACK_H - 0.02, z + rng.randf_range(-0.15, 0.15))
			var ci := rng.randi() % cols.size()
			var c := Color.hex((int(cols[ci]) << 8) | 0xff).srgb_to_linear()
			c = c.lerp(Color(0.2, 0.18, 0.16), 0.55) * 0.8      # peintures passées : sombres et ternes, la rouille fait le reste (CasseNight.stack_mat)
			var d := Color(0, 0, 0, 0)
			if neuf:      # teintes d'origine plus franches, jamais deux fois de suite la même dans une pile
				if ci == av:
					ci = (ci + 3) % cols.size()
				av = ci
				c = CasseNight.srgb_vive(ci).lerp(Color(0.2, 0.18, 0.16), 0.08)
				d = Color(1.0 if l < lv - 1 else 0.0, xr.randf(), 0.04 + 0.16 * xr.randf(), 1.0)
			per[rng.randi() % shapes.size()].append([Transform3D(b, o), c, d])
		var cs := CollisionShape3D.new()
		var shp := BoxShape3D.new()
		shp.size = Vector3(4.5, lv * STACK_H + 0.12, 1.95)
		cs.shape = shp
		cs.transform = Transform3D(rot, Vector3(x, y0 + shp.size.y * 0.5, z))
		body.add_child(cs)
		for k in [-1.35, 0.0, 1.35]:
			obstacles.append(Vector3(x + cos(a) * k, z - sin(a) * k, 1.05))
	var mat := CasseNight.tole_mat() if neuf else CasseNight.stack_mat()
	for t in shapes.size():
		var list: Array = per[t]
		if list.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = neuf
		mm.mesh = shapes[t]
		mm.instance_count = list.size()
		for i in list.size():
			mm.set_instance_transform(i, list[i][0])
			mm.set_instance_color(i, list[i][1])
			if neuf:
				mm.set_instance_custom_data(i, list[i][2])
		var mi := MultiMeshInstance3D.new()
		mi.name = "EpavesMaillage%d" % t
		mi.multimesh = mm
		mi.material_override = mat
		mi.set_meta("pres", true)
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
	mi.set_meta("pres", true)
	add_child(mi)


## Sol dur partout (Skatepark, Parking, City) : ni herbe, ni boue, ni cailloux.
func is_concrete() -> bool:
	return kind == SKATEPARK or kind == PARKING or kind == CITY


## Terre battue (Dôme, Casse auto).
func is_dirt() -> bool:
	return kind == DOME or kind == CASSE


func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, u: float, seg: float) -> void:
	var ua := Vector2(u, a.y)
	var ub := Vector2(u + seg, b.y)
	var uc := Vector2(u + seg, c.y)
	var ud := Vector2(u, d.y)
	# Godot affiche les faces dont les sommets tournent dans le sens horaire.
	for pair in [[a, ua], [c, uc], [b, ub], [a, ua], [d, ud], [c, uc]]:
		st.set_uv(pair[1])
		st.add_vertex(pair[0])
