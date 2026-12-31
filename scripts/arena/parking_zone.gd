class_name ParkingZone
extends Node3D
## Parking « Fermeture de zone » : le parking d'une zone d'activités à la fin du service, où un derby s'est
## installé derrière ses barrières. Construit par ArenaDecor pour l'arène Parking (jour et nuit).
## - Dans l'enceinte : enrobé plat (tools/gen_arenas.py), allées et places peintes (tools/gen_ground.py),
##   huit îlots plantés en bout de rangée, franchissables : relief de 0,18 m dans le terrain, bordure, pelouse
##   aux touffes d'herbe et deux blocs de haie qu'on écrase, un arbre qui plie quand on fonce dessus
##   (_island_hit) ; seuls les poteaux des quatre lampadaires d'îlot sont solides (Arena._build_islands).
## - Derrière la barrière, hors d'atteinte : trottoir du public (ArenaDecor), rangées du personnel avec leurs
##   voitures garées (carrosseries du jeu simplifiées par tools/gen_parking_cars.py, sans physique),
##   allée de service, bandes plantées avec arbres et lampadaires, clôture rigide de la zone.
## - Repère : l'entrée de la zone à l'est, portail coulissant fermé sous un portique à enseigne, poste de
##   garde allumé, lampe au-dessus du portail ; voiture de police devant le poste. À l'ouest, une ambulance
##   attend devant un accès dégagé. Derrière la clôture : en High et xHigh, la zone industrielle des quatre
##   côtés (_build_zone, tools/gen_zone_indus.py, mêmes données que le jeu web) ; en Low et Standard,
##   silhouettes de hangars et une cheminée.
## - Nuit (« heure bleue ») : lampadaires ambrés de teintes un peu différentes, flaques de lumière au sol
##   (quads additifs, dès Low), lumières réelles sur six d'entre eux à partir de High, une lampe d'îlot qui
##   grésille, ciel bleu profond à l'horizon derrière les hangars (bande dégradée), gyrophares lents.
## Rien ne bouge en dehors de deux gyrophares lents, d'une lampe qui grésille et des arbres (High : vent).

## Échelle des voitures garées : celle des voitures du jeu (Car, × 1,38), pour qu'elles tiennent côte à côte.
const S := 1.38
## Îlots plantés de l'enceinte : centres [x, z], demi-largeurs IHX (x) et IHZ (z), arrondi IR (mêmes valeurs que
## isl_h de tools/gen_arenas.py et PKG de docs/index.html).
const ISL := [[-51.7, -18.5], [-15.3, -18.5], [15.3, -18.5], [51.7, -18.5],
	[-51.7, 18.5], [-15.3, 18.5], [15.3, 18.5], [51.7, 18.5]]
const IHX := 1.3
const IHZ := 5.6
const IR := 1.0
## Carcasses de voitures brûlées sur les places de l'enceinte, obstacles fixes (collision et IA : Arena._build_islands) :
## [modèle, x, z, lacet, demi-largeur, demi-longueur, roulis, tangage]. Places des doubles rangées, loin des départs.
const WRECKS := [["wg", 28.55, 15.7, 0.03, 1.15, 3.2, 0.03, -0.04], ["ht", -48.35, 21.3, PI - 0.04, 1.16, 2.8, -0.04, 0.03],
	["ra", -45.05, 21.3, PI + 0.02, 1.24, 3.08, 0.02, 0.05], ["mu", -28.55, -15.7, PI + 0.03, 1.32, 3.33, -0.03, -0.03],
	["dt", 48.35, -21.3, -0.02, 1.21, 2.91, 0.04, 0.02], ["pk", 18.65, -21.3, 0.04, 1.13, 3.14, -0.02, -0.05]]
## Abris de chariots (CartShelters) : centres [x, z], long axe selon x, dans les places voisines des îlots.
const SHELTERS := [[22.3, 15.7], [-22.3, 15.7], [22.3, -15.7], [-22.3, -15.7]]
## Chariots isolés (en plus de ceux rangés sous les abris) : [x, z, lacet].
const CARTS := [[38.5, 9.0, 0.4], [-38.5, -29.5, 1.2], [6.5, -31.0, 2.4], [-9.0, 31.5, -0.6], [57.5, 29.0, 0.9], [-58.0, -10.5, -1.3]]
## Plan de la zone, hors de l'enceinte : rangées (z), allée, bande plantée, clôture (x et z), portail.
const XF := 98.0
const ZF := 69.2
const ROW_D := 6.6          # profondeur d'une place (voitures du jeu)
const ROW_W := 3.4          # largeur d'une place
const GATE := 8.0           # demi-largeur du portail (z)
const WGAP := [-16.0, -6.0] # accès dégagé à l'ouest (z)
## Hangars : [x, z, longueur x, largeur z, hauteur, toit 0 plat, 1 sheds, 2 voûte].
const HANGARS := [[150.0, -28.0, 44.0, 36.0, 11.0, 1], [150.0, 30.0, 40.0, 30.0, 9.0, 0], [208.0, 0.0, 46.0, 80.0, 14.0, 2],
	[-30.0, 112.0, 72.0, 30.0, 12.0, 1], [52.0, 114.0, 56.0, 34.0, 10.0, 0], [-12.0, -114.0, 90.0, 32.0, 11.0, 0],
	[78.0, -120.0, 40.0, 30.0, 14.0, 1], [-150.0, 18.0, 36.0, 60.0, 10.0, 0], [-150.0, -60.0, 40.0, 40.0, 9.0, 1]]
const CHIMNEY := Vector2(124.0, -78.0)
## Géométrie de la zone industrielle (High et xHigh), chargée seulement quand elle est construite.
const ZONE_DATA := "res://assets/arenas/zone_indus_data.gd"
const DATA := preload("res://assets/arenas/parking_cars_data.gd")
## Couleurs des classes de triangles des voitures cuites (0 peinture : couleur de l'instance).
const CLS := [0xffffff, 0x141416, 0x1c2630, 0x8a8c8e, 0xd8d6cc, 0x6e1410, 0xc8741c, 0xd6d4cc]
const PAINT := [0xe6e6e2, 0xb9bcbf, 0x8d9195, 0x3a3d42, 0x18191b, 0x2a3a5c, 0x6a1e1e, 0xb8ac90, 0x4a5a4c, 0x7a7466, 0x9aa7b4]
## Modèles des rangées du personnel et leur poids : compacte, mini, break, berline, deux SUV, pick-up.
const STAFF := [["ht", 4], ["ji", 2], ["wg", 3], ["mu", 2], ["dt", 3], ["ra", 3], ["pk", 2]]

var decor: ArenaDecor
var _rng := RandomNumberGenerator.new()
var _models := {}                 # id -> [positions, triangles, classes]
var _places: Array = []           # places occupées : [rang dans STAFF, rang dans PAINT, priorité, x, z, lacet]
var _lamp_mats: Array[StandardMaterial3D] = []
var _flick_mat: StandardMaterial3D
var _win_mats: Array[StandardMaterial3D] = []
var _sign_mats: Array[StandardMaterial3D] = []
var _beacons: Array[StandardMaterial3D] = []
var _night_nodes: Array[Node3D] = []
var _lights: Array[OmniLight3D] = []
var _sky_band: MeshInstance3D
var _red_mat: StandardMaterial3D
var _clad: StandardMaterial3D
var _zone_mats: Array[ShaderMaterial] = []
var _night := false
## Îlots franchissables : blocs de haie et touffes d'herbe qu'on écrase, arbres d'îlot qui plient au choc.
var _hedges: Array = []           # {"i": îlot, "x", "z", "hx", "hz", "h", "h0", "col"}
var _tufts: Array = []            # {"i": îlot, "x", "z", "a", "s", "f": écrasée}
var _bend: Array = []             # arbres d'îlot : {"p": pied, "t": inclinaison, "v": vitesse, "perm": pli gardé, "cd"}
var _hedge_mm: MultiMesh
var _tuft_mm: MultiMesh
var _tuft_mat: ShaderMaterial
var _trunk_mm: MultiMesh
var _crown_mm: MultiMesh
var _crown_b: Array[Basis] = []
var _fumees: Array = []            # fumée : [matériau, teinte de jour, teinte de nuit]
var _cartes: PackedInt32Array = []      # arbres en cartes (Standard et plus sur ordinateur) : rang de chaque arbre d'îlot dans Arbres
## Au-delà de Low (hors téléphones) : haie aérée et usure de l'herbe des îlots, 32 × 128 cases par îlot.
const TUW := [1.0, 0.98, 0.82, 0.55]          # touffe foulée : largeur, hauteur, penchée, teinte (TUW… du jeu web)
const TUS := [1.0, 0.6, 0.4, 0.22]
const TUT := [0.0, 0.06, 0.1, 0.12]
const TUC := [Color(1, 1, 1), Color(0.93, 0.86, 0.66), Color(0.98, 0.82, 0.55), Color(1.0, 0.78, 0.5)]
var _haie: ParkingHaie
var _use_data := PackedByteArray()
var _use_img: Image
var _use_tex: ImageTexture
var _use_sale := 0                      # îlots à revoir (un bit chacun)
var _use_t := 0.0
var _t := 0.0
var _flick_t := 0.0
var _flick_on := 1.0


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	name = "ZoneParking"
	_rng.seed = 20261223
	# Les arbres lointains d'ArenaDecor évitent la zone clôturée et les hangars.
	decor._occ.append([0.0, 0.0, XF + 6.0, ZF + 6.0])
	for h in HANGARS:
		decor._occ.append([h[0], h[1], h[2] * 0.5 + 6.0, h[3] * 0.5 + 6.0])
	decor._occ.append([CHIMNEY.x, CHIMNEY.y, 6.0, 6.0])


## Pieds des lampadaires des quatre îlots intérieurs (bout tourné vers l'allée centrale) : [x, z].
static func island_lamps() -> Array[Vector2]:
	var out: Array[Vector2] = []
	for c in ISL:
		if absf(c[0]) < 20.0:
			out.append(Vector2(c[0], c[1] - signf(c[1]) * (IHZ - 0.7)))
	return out


## Distance signée (négative dedans) au plus proche des îlots plantés de l'enceinte.
static func island_sdf(x: float, z: float) -> float:
	var d := 1e9
	for c in ISL:
		var qx := absf(x - c[0]) - (IHX - IR)
		var qz := absf(z - c[1]) - (IHZ - IR)
		d = minf(d, Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - IR)
	return d


func _ready() -> void:
	_decode_cars()
	_build_ground()
	_build_islands()
	_build_rows()
	_build_fence()
	_build_gate()
	_build_emergency()
	_build_wrecks()
	if decor.hq:
		_build_zone()
	else:
		_build_hangars()
	_build_red_light()
	_build_smoke()
	_build_lamps()
	_build_sky_band()
	set_night(Weather.night)


func _process(dt: float) -> void:
	_t += dt
	# Gyrophares lents (pas de stroboscope) : une respiration de 2,4 s, décalée entre police et ambulance.
	for i in _beacons.size():
		var k := 0.5 + 0.5 * sin(_t * TAU / 2.4 + i * 2.1)
		_beacons[i].emission_energy_multiplier = (0.35 + 1.6 * k * k) * (1.0 if _night else 0.45)
	# Lampe d'îlot qui grésille : de rares baisses brèves, la nuit seulement.
	if _flick_mat and _night:
		_flick_t -= dt
		if _flick_t <= 0.0:
			_flick_on = 0.35 if _flick_on > 0.9 and _rng.randf() < 0.6 else 1.0
			_flick_t = _rng.randf_range(0.04, 0.12) if _flick_on < 0.9 else _rng.randf_range(1.5, 5.0)
		_flick_mat.emission_energy_multiplier = 3.2 * _flick_on
	if _red_mat:
		_red_mat.emission_energy_multiplier = (2.5 if _night else 0.9) * (1.0 if fmod(_t, 2.0) < 0.9 else 0.15)


## Îlots franchissables : une voiture qui passe sur un îlot couche les touffes d'herbe et écrase les blocs de
## haie sous elle (feuilles qui volent, voiture un peu freinée) ; foncer dans l'arbre le fait plier dans le sens
## du choc, il revient en oscillant mais garde un pli, la voiture perd une partie de sa vitesse. Même règle que
## pkIsl dans docs/index.html.
func _physics_process(dt: float) -> void:
	var m := decor.arena.get_parent()
	var cs: Variant = m.get("cars") if m else null
	if cs is Array:
		for c in cs:
			if is_instance_valid(c) and c is Car:
				_island_hit(c as Car, dt)
	if _haie:
		_haie.step(dt)
		_usure_pas(dt)
	for k in _bend.size():
		var q: Dictionary = _bend[k]
		q["cd"] = maxf(0.0, float(q["cd"]) - dt)
		var t: Vector2 = q["t"]
		var v: Vector2 = q["v"]
		if t.is_equal_approx(q["perm"]) and v.length_squared() < 1e-6:
			continue
		v += (-(t - (q["perm"] as Vector2)) * 40.0 - v * 5.0) * dt
		t += v * dt
		if t.length() > 1.1:
			t = t.normalized() * 1.1
		q["t"] = t
		q["v"] = v
		if _cartes.size() > k:
			var ta := t.length()
			decor.arbres.plier(_cartes[k], t * (tan(ta) / ta) if ta > 1e-4 else t)
			continue
		var b := _tilt(t)
		_trunk_mm.set_instance_transform(k, Transform3D(b, q["p"]))
		_crown_mm.set_instance_transform(k, Transform3D(b * _crown_b[k], q["p"]))


## Base inclinée de l'angle |t| vers la direction t (x, z).
static func _tilt(t: Vector2) -> Basis:
	var a := t.length()
	if a < 1e-4:
		return Basis()
	return Basis(Vector3(t.y, 0.0, -t.x) / a, a)


func _island_hit(car: Car, pas: float) -> void:
	var p := car.global_position
	var near := -1
	for k in ISL.size():
		if absf(p.x - float(ISL[k][0])) < 5.5 and absf(p.z - float(ISL[k][1])) < 9.0:
			near = k
	if near < 0 or p.y > 1.6:
		return
	var ty: Dictionary = VehicleTypes.TYPES[car.type_id]
	var hl: float = (car.hf + car.hr) * 0.5         # longueur actuelle, tôle enfoncée comprise
	var hw: float = float(ty["W"]) * 0.5
	var fwd := car.global_basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 1e-4:
		return
	fwd = fwd.normalized()
	var side := Vector3(fwd.z, 0.0, -fwd.x)
	p += fwd * (car.hf - car.hr) * 0.5              # milieu de la boîte de contact
	var v := car.linear_velocity
	var vh := Vector3(v.x, 0.0, v.z)
	var sp := vh.length()
	# Haies : rectangle du bloc contre le rectangle de la voiture (axes séparateurs, comme ArenaBarn).
	for hd in _hedges:
		if int(hd["i"]) != near or float(hd["h"]) < 0.25:
			continue
		var d := Vector3(float(hd["x"]) - p.x, 0.0, float(hd["z"]) - p.z)
		var ex: float = hd["hx"]
		var ez: float = hd["hz"]
		if absf(d.x) > ex + absf(fwd.x) * hl + absf(side.x) * hw or absf(d.z) > ez + absf(fwd.z) * hl + absf(side.z) * hw:
			continue
		if absf(d.dot(fwd)) > hl + absf(fwd.x) * ex + absf(fwd.z) * ez or absf(d.dot(side)) > hw + absf(side.x) * ex + absf(side.z) * ez:
			continue
		hd["h"] = 0.2
		if _hedge_mm:
			_hedge_mm.set_instance_transform(_hedges.find(hd), _hedge_xf(hd))
		car.linear_velocity = Vector3(v.x * 0.88, v.y, v.z * 0.88)
		if Fx.inst:
			for k in 18:
				Fx.inst.mud.emit(Vector3(hd["x"], 0.6, hd["z"]) + Vector3(randf_range(-0.6, 0.6), 0.0, randf_range(-1.0, 1.0)),
					Vector3(v.x * 0.3 + randf_range(-2.0, 2.0), randf_range(1.0, 3.5), v.z * 0.3 + randf_range(-2.0, 2.0)),
					randf_range(0.8, 1.6), randf_range(0.05, 0.11), 0.0, Color(0.24, 0.36, 0.14, 1.0), 6.0)
	# Haie aérée : les bouquets traversés partent ; herbe : usure sous les roues. En Low : touffes couchées d'un coup.
	if _haie:
		_haie.choc(near, p, fwd, side, hl, hw, v)
		_usure(car, near, sp, pas)
	for i in (0 if _haie else _tufts.size()):
		var t: Dictionary = _tufts[i]
		if t["f"] or int(t["i"]) != near:
			continue
		var d := Vector3(float(t["x"]) - p.x, 0.0, float(t["z"]) - p.z)
		if absf(d.dot(fwd)) < hl + 0.1 and absf(d.dot(side)) < hw + 0.1:
			t["f"] = true
			_tuft_mm.set_instance_transform(i, _tuft_xf(t))
	# Arbre : il plie dans le sens du choc.
	var q: Dictionary = _bend[near]
	var tp: Vector3 = q["p"]
	var dt := Vector3(tp.x - p.x, 0.0, tp.z - p.z)
	if float(q["cd"]) <= 0.0 and sp > 1.5 and absf(dt.dot(fwd)) < hl + 0.35 and absf(dt.dot(side)) < hw + 0.35:
		var dir := Vector2(vh.x, vh.z) / sp
		q["v"] = (q["v"] as Vector2) + dir * minf(4.5, sp * 0.4)
		var pm: Vector2 = (q["perm"] as Vector2) + dir * minf(0.14, sp * 0.014)
		q["perm"] = pm.limit_length(0.45)
		q["cd"] = 0.6
		car.linear_velocity = Vector3(v.x * 0.8, v.y, v.z * 0.8)
		Sound.crash(minf(sp * 0.5, 8.0), tp + Vector3(0.0, 1.0, 0.0), false)
		if Fx.inst:
			for k in 26:
				Fx.inst.mud.emit(tp + Vector3(randf_range(-1.5, 1.5), randf_range(3.0, 5.0), randf_range(-1.5, 1.5)),
					Vector3(dir.x * sp * 0.3 + randf_range(-1.5, 1.5), randf_range(-0.5, 1.5), dir.y * sp * 0.3 + randf_range(-1.5, 1.5)),
					randf_range(1.2, 2.4), randf_range(0.05, 0.1), 0.0, Color(0.26, 0.38, 0.15, 1.0), 3.0)


func set_night(on: bool) -> void:
	_night = on
	if _tuft_mat:
		_tuft_mat.set_shader_parameter("key_dir", Vector3(-74.0, 48.0, -37.0).normalized())
		_tuft_mat.set_shader_parameter("soleil", 0.0 if on else 1.0)
	for f: Array in _fumees:
		(f[0] as ShaderMaterial).set_shader_parameter("teinte", f[2] if on else f[1])
	for m in _lamp_mats:
		m.emission_energy_multiplier = 3.2 if on else 0.0
	if _flick_mat:
		_flick_mat.emission_energy_multiplier = 3.2 if on else 0.0
	for m in _win_mats:
		m.emission_energy_multiplier = 1.6 if on else 0.15
	for m in _sign_mats:
		m.emission_energy_multiplier = 0.5 if on else 0.15
	for n in _night_nodes:
		n.visible = on
	for l in _lights:
		l.visible = on
	if _sky_band:
		_sky_band.visible = on
	for mat in _zone_mats:
		mat.set_shader_parameter("nuit", 1.0 if on else 0.0)
	if _clad:
		# Hangars en silhouette sur le ciel bleu de l'heure bleue, bardage clair le jour.
		_clad.albedo_color = Color(0.36, 0.38, 0.43) if on else Color(0.82, 0.84, 0.86)


# ---------------------------------------------------------------- outils

func _mat(hex: int, rough: float, metal := 0.0) -> StandardMaterial3D:
	var m := ArenaDecor.mat(hex, rough, metal, false)
	return m


func _emis(hex: int, e: float) -> StandardMaterial3D:
	var m := ArenaDecor.emissive_mat(hex, e)
	m.albedo_color = Color.hex((hex << 8) | 0xff).darkened(0.4)
	m.disable_receive_shadows = true
	return m


## Ajoute une boîte (centre c, taille s, lacet a) aux triangles tris (couleur col), à la manière de _flat_mesh.
static func _box_tris(c: Vector3, s: Vector3, a: float, col: Color, out: Array) -> void:
	var b := Basis(Vector3.UP, a)
	var h := s * 0.5
	var P := []
	for k in 8:
		P.append(c + b * Vector3(h.x if k & 1 else -h.x, h.y if k & 2 else -h.y, h.z if k & 4 else -h.z))
	for f in [[0, 4, 6, 2], [1, 3, 7, 5], [0, 1, 5, 4], [2, 6, 7, 3], [0, 2, 3, 1], [4, 5, 7, 6]]:
		out.append([P[f[0]], P[f[1]], P[f[2]], col])
		out.append([P[f[0]], P[f[2]], P[f[3]], col])


func _mesh_node(mesh: Mesh, m: Material, shadows := false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


func _multi(mesh: Mesh, m: Material, xf: Array, cols: Array = [], shadows := false) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = not cols.is_empty()
	mm.mesh = mesh
	mm.instance_count = xf.size()
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
		if not cols.is_empty():
			mm.set_instance_color(i, cols[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mmi.multimesh = mm
	mmi.material_override = m
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)
	return mmi


## Quadrilatère vertical texturé de p0 à p1 (au sol), de y0 à y1 ; u en mètres / tu, v de 0 (haut) à 1.
static func _wall_quad(st: SurfaceTool, p0: Vector2, p1: Vector2, y0: float, y1: float, tu: float, tv := 0.0, pied := false) -> void:
	var n2 := Vector2(p1.y - p0.y, p0.x - p1.x).normalized()
	var n := Vector3(n2.x, 0.0, n2.y)
	var L := p0.distance_to(p1) / tu
	var V := (y1 - y0) / tv if tv > 0.0 else 1.0
	var A := Vector3(p0.x, y0, p0.y)
	var B := Vector3(p1.x, y0, p1.y)
	var C := Vector3(p1.x, y1, p1.y)
	var D := Vector3(p0.x, y1, p0.y)
	var vb := 1.0 if pied else V      # pied : le bas de l'image au pied du mur (bardage des hangars)
	var vt := 1.0 - V if pied else 0.0
	for q in [[A, Vector2(0, vb)], [C, Vector2(L, vt)], [B, Vector2(L, vb)], [A, Vector2(0, vb)], [D, Vector2(0, vt)], [C, Vector2(L, vt)]]:
		st.set_normal(n)
		st.set_uv(q[1])
		st.add_vertex(q[0])


# ---------------------------------------------------------------- voitures cuites

func _decode_cars() -> void:
	var raw := Marshalls.base64_to_raw(DATA.B64)
	if raw.size() < 5 or raw.slice(0, 4).get_string_from_ascii() != "PKC1":
		push_error("ParkingZone : données des voitures illisibles")
		return
	var n := raw.decode_u8(4)
	var off := 5
	for _c in n:
		var id := raw.slice(off, off + 2).get_string_from_ascii()
		var nv := raw.decode_u16(off + 2)
		var nt := raw.decode_u16(off + 4)
		off += 6
		var pos := PackedVector3Array()
		pos.resize(nv)
		for i in nv:
			pos[i] = Vector3(raw.decode_s16(off), raw.decode_s16(off + 2), raw.decode_s16(off + 4)) / 2048.0
			off += 6
		var tri := PackedInt32Array()
		tri.resize(nt * 3)
		for i in nt * 3:
			tri[i] = raw.decode_u16(off)
			off += 2
		var cls := raw.slice(off, off + nt)
		off += nt
		_models[id] = [pos, tri, cls]
	var np_ := raw.decode_u16(off)
	off += 2
	for _i in np_:
		_places.append([raw.decode_u8(off), raw.decode_u8(off + 1), raw.decode_u8(off + 2),
			raw.decode_s16(off + 4) / 32.0, raw.decode_s16(off + 6) / 32.0, raw.decode_s16(off + 8) / 8192.0])
		off += 10


## Hasard fixe, identique dans le jeu web (h1 du bloc « car park » de docs/index.html) : 0 à 1.
static func h1(i: float, k: float) -> float:
	return fposmod(sin(i * 12.9898 + k * 78.233) * 43758.5453, 1.0)


## Maillages d'un modèle à l'échelle sc : [peinture (couleur de l'instance), détails (couleur des classes)].
## livery : fonction (centre du triangle, hauteur du modèle) -> couleur, pour peindre police et ambulance.
func _car_meshes(id: String, sc: float, livery := Callable()) -> Array:
	var d: Array = _models[id]
	var pos: PackedVector3Array = d[0]
	var tri: PackedInt32Array = d[1]
	var cls: PackedByteArray = d[2]
	var top := 0.0
	for p in pos:
		top = maxf(top, p.y)
	var pt: Array = []
	var dt: Array = []
	for t in cls.size():
		var a := pos[tri[t * 3]] * sc
		var b := pos[tri[t * 3 + 1]] * sc
		var c := pos[tri[t * 3 + 2]] * sc
		var k := int(cls[t])
		if k == 0:
			var col := Color.WHITE
			if livery.is_valid():
				col = livery.call((a + b + c) / 3.0, top * sc)
			pt.append([a, b, c, col])
		else:
			dt.append([a, b, c, ArenaDecor.srgb(CLS[k])])
	return [ArenaDecor._flat_mesh(pt), ArenaDecor._flat_mesh(dt), top * sc]


func _paint_mat() -> StandardMaterial3D:
	var m := ArenaDecor.std()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.42
	m.metallic = 0.35
	return m


func _detail_mat(double := false) -> StandardMaterial3D:
	var m := ArenaDecor.std()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.55
	if double:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


# ---------------------------------------------------------------- sol, îlots

## Verdure en images (haies, pelouses, touffes) : au-delà de Low, hors téléphones (VERT du jeu web).
static func _vert() -> bool:
	return Quality.level() > 0 and not Quality._phone()


static func _verdure(haie: bool) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/verdure.gdshader")
	m.set_shader_parameter("vert_tex", load("res://assets/textures/vert.webp"))
	m.set_shader_parameter("haie", haie)
	return m


func _build_ground() -> void:
	# Enrobé de la zone (allées, rangées, abords) et gravier au-delà de la voie qui longe la clôture.
	# Deux anneaux plats (rien sous le sol de l'enceinte ni sous l'enrobé : pas de pixels dessinés deux fois).
	var ax := decor.arena.data.origin_x
	var az := decor.arena.data.origin_z
	_ring(Vector2(ax, az), Vector2(XF + 22.0, ZF + 20.0), decor.OY - 0.02, ArenaDecor.grime(0x2e2e30, 0.92, 0.35, 0.35, 0.25))
	_ring(Vector2(XF + 22.0, ZF + 20.0), Vector2(450.0, 450.0), decor.OY - 0.03, ArenaDecor.grime(0x3a3b30, 1.0, 0.25, 0.4, 0.0))
	# Bandes plantées le long de la clôture (côtés nord et sud, bout ouest) : bordure de béton et pelouse.
	var tris: Array = []
	var grass := ArenaDecor.srgb(0x3b4a2a)
	for sz in [-1.0, 1.0]:
		_box_tris(Vector3(0.0, 0.08, sz * (ZF - 2.0)), Vector3(2.0 * XF - 4.0, 0.16, 3.0), 0.0, grass, tris)
	for sx in [-1.0, 1.0]:
		for seg in ([[-ZF + 3.5, WGAP[0] - 1.0], [WGAP[1] + 1.0, ZF - 3.5]] if sx < 0.0 else [[-ZF + 3.5, -GATE - 4.0], [GATE + 4.0, ZF - 3.5]]):
			var z0: float = seg[0]
			var z1: float = seg[1]
			_box_tris(Vector3(sx * (XF - 2.0), 0.08, (z0 + z1) * 0.5), Vector3(3.0, 0.16, z1 - z0), 0.0, grass, tris)
	if _vert():
		_use_data.resize(256 * 128)
		_use_img = Image.create_from_data(256, 128, false, Image.FORMAT_R8, _use_data)
		_use_tex = ImageTexture.create_from_image(_use_img)
		_mesh_node(_tapis_mesh(tris, false), _tapis_mat())
	else:
		_mesh_node(ArenaDecor._flat_mesh(tris), ArenaDecor.grime(0xffffff, 1.0, 0.6, 0.45, 0.0, false, true))


## Anneau rectangulaire au sol entre les demi-tailles a (trou) et b (bord), à la hauteur y.
func _ring(a: Vector2, b: Vector2, y: float, m: Material) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for r in [Rect2(-b.x, -b.y, 2.0 * b.x, b.y - a.y), Rect2(-b.x, a.y, 2.0 * b.x, b.y - a.y),
			Rect2(-b.x, -a.y, b.x - a.x, 2.0 * a.y), Rect2(a.x, -a.y, b.x - a.x, 2.0 * a.y)]:
		var p0 := Vector3(r.position.x, y, r.position.y)
		var p1 := Vector3(r.end.x, y, r.position.y)
		var p2 := Vector3(r.end.x, y, r.end.y)
		var p3 := Vector3(r.position.x, y, r.end.y)
		for q in [p0, p1, p2, p0, p2, p3]:
			st.set_normal(Vector3.UP)
			st.add_vertex(q)
	_mesh_node(st.commit(), m)


func _build_islands() -> void:
	var kerb: Array = []
	var top: Array = []
	var kc := ArenaDecor.srgb(0x9c978b)
	var lawn := ArenaDecor.srgb(0x46602e)
	var tl: Array = []
	var tc: Array = []
	for ii in ISL.size():
		var c: Array = ISL[ii]
		var cx: float = c[0]
		var cz: float = c[1]
		var sg := signf(cz)
		_kerb_tris(cx, cz, kc, kerb, lawn, top if _vert() else [])
		if not _vert():
			_box_tris(Vector3(cx, 0.17, cz), Vector3(2.0 * IHX - 0.3, 0.04, 2.0 * IHZ - 0.3), 0.0, lawn, top)
		# Deux blocs de haie taillée au milieu de l'îlot (écrasables) : [x, z, demi-longueur z, hauteur].
		for k in 2:
			var z0: float = cz + sg * [-2.7, -0.1][k]
			var h := 0.6 + 0.14 * h1(cx + k, cz)
			_hedges.append({"i": ii, "x": cx, "z": z0, "hz": 1.15, "hx": IHX - 0.42, "h": h, "h0": h,
				"col": ArenaDecor.srgb(0x3e5a2c).lerp(ArenaDecor.srgb(0x58723a), h1(cz + k, cx))})
		var n0 := _tufts.size()
		# Touffes d'herbe sur la pelouse (écrasables), hors des haies et du pied de l'arbre et de la lampe.
		var s := -IHZ + 0.55
		while s < IHZ - 0.5:
			var zz := cz + sg * s
			var in_h := (s > -3.85 and s < -1.55) or (s > -1.25 and s < 1.05) or absf(s - (IHZ - 1.6)) < 0.45 or absf(s + (IHZ - 0.7)) < 0.35
			if not in_h:
				for q in 5:
					var xx := cx - 0.84 + q * 0.42 + (h1(s * 7.0 + q, cx) - 0.5) * 0.2
					var zj := zz + (h1(q, s * 5.0 + cz) - 0.5) * 0.2
					_tufts.append({"i": ii, "x": xx, "z": zj, "a": h1(xx, zj) * TAU, "s": 0.8 + 0.5 * h1(zj, xx), "f": false})
					tc.append(ArenaDecor.srgb(0x4f6e2e).lerp(ArenaDecor.srgb(0x7a8c3a), h1(xx * 3.0, zj * 3.0)))
			s += 0.45
		if _vert():
			_semis_dense(ii, cx, cz, (_tufts.size() - n0) * 3, n0, tc)
	var km := ArenaDecor.grime(0xffffff, 0.9, 1.4, 0.4, 0.8, false, true)
	_mesh_node(ArenaDecor._flat_mesh(kerb), km, decor.hq)
	if _vert():
		_mesh_node(_tapis_mesh(top, true), _tapis_mat())
	else:
		_mesh_node(ArenaDecor._flat_mesh(top), ArenaDecor.grime(0xffffff, 1.0, 1.2, 0.5, 0.0, false, true))
	# Haies : un cube par bloc (MultiMesh), hauteur et couleur par instance.
	var cube: Array = []
	_box_tris(Vector3(0, 0.5, 0), Vector3.ONE, 0.0, Color.WHITE, cube)
	if _vert():
		_haie = ParkingHaie.new()
		add_child(_haie)
		_haie.build(_hedges, decor.hq)
	else:
		var hm := ArenaDecor.grime(0xffffff, 1.0, 3.0, 0.55, 0.0, false, true)
		for hd in _hedges:
			tl.append(_hedge_xf(hd))
		_hedge_mm = _multi(ArenaDecor._flat_mesh(cube), hm, tl, _hedges.map(func(hd: Dictionary) -> Color: return hd["col"]), decor.hq).multimesh
	# Touffes : trois brins croisés, couleur par instance.
	var bl: Array = []
	for k in 3:
		var a := k * PI / 3.0
		var d := Vector3(cos(a), 0, sin(a)) * 0.09
		bl.append([-d, d, Vector3(d.x * 0.2, 0.24, d.z * 0.2), Color.WHITE])
		bl.append([d, -d, Vector3(d.x * 0.2, 0.24, d.z * 0.2), Color.WHITE])
	var txf: Array = []
	for t in _tufts:
		txf.append(_tuft_xf(t))
	if _vert():
		# Au-delà de Low : cartes simples de la pelouse dense du Stade, trois fois plus nombreuses (mêmes triangles).
		var tm := ShaderMaterial.new()
		tm.shader = preload("res://shaders/grass_tuft.gdshader")
		tm.set_shader_parameter("tuft_tex", preload("res://assets/arenas/ground/tuft_dense.webp"))
		tm.set_shader_parameter("base_ombre", 0.85)
		tm.set_shader_parameter("pied_dechire", true)
		tm.set_shader_parameter("lumiere_haut", true)
		tm.set_shader_parameter("feuille", 1.0)
		tm.set_shader_parameter("reflet", 0.12)
		_tuft_mat = tm
		decor._wind_mats.append(tm)
		_tuft_mm = _multi(ArenaGrass._tuft_mesh(true, 1), tm, txf, tc).multimesh
	else:
		var gm := _detail_mat(true)
		gm.roughness = 0.95
		_tuft_mm = _multi(ArenaDecor._flat_mesh(bl), gm, txf, tc).multimesh
	# Un arbre par îlot, au bout opposé à l'allée centrale ; quelques arbres sur les bandes plantées.
	var trees: Array = []
	for c in ISL:
		trees.append(Vector3(c[0], 0.18, c[1] + signf(c[1]) * (IHZ - 1.6)))
	for sz in [-1.0, 1.0]:
		for k in 7:
			trees.append(Vector3(-72.0 + k * 24.0 + (h1(k, sz) - 0.5) * 3.0, 0.16, sz * (ZF - 2.0)))
	for z in [-48.0, -28.0, 28.0, 48.0]:
		trees.append(Vector3(-(XF - 2.0), 0.16, z))
	_build_trees(trees)
	for k in ISL.size():
		_bend.append({"p": trees[k], "t": Vector2.ZERO, "v": Vector2.ZERO, "perm": Vector2.ZERO, "cd": 0.0})


func _hedge_xf(hd: Dictionary) -> Transform3D:
	var h: float = hd["h"]
	var w := 1.0 + (float(hd["h0"]) - h) * 0.35         # écrasée, elle s'étale un peu
	return Transform3D(Basis.from_scale(Vector3(2.0 * float(hd["hx"]) * w, h, 2.0 * float(hd["hz"]))), Vector3(hd["x"], 0.19, hd["z"]))


func _tuft_xf(t: Dictionary) -> Transform3D:
	if _vert():          # f : palier d'usure, 0 à 3
		var f: int = t["f"]
		var sd: float = t["s"]
		var l: float = t.get("l", 0.0)      # carte couchée : elle bascule autour de sa propre base
		var base := Basis(Vector3.UP, t["a"]) * Basis(Vector3.RIGHT, TUT[f] + l) if l != 0.0 \
			else Basis(Vector3.RIGHT, TUT[f]) * Basis(Vector3.UP, t["a"])
		return Transform3D(base * Basis.from_scale(Vector3(sd * TUW[f], sd * float(t["hk"]) * TUS[f], sd * TUW[f])),
			Vector3(t["x"], 0.175 + 0.004 * f, t["z"]))
	var sc: float = t["s"]
	if t["f"]:
		return Transform3D(Basis(Vector3.UP, t["a"]) * Basis.from_scale(Vector3(sc * 1.5, 0.18, sc * 1.5)), Vector3(t["x"], 0.195, t["z"]))
	return Transform3D(Basis(Vector3.UP, t["a"]).scaled(Vector3(sc, sc, sc)), Vector3(t["x"], 0.19, t["z"]))


## Herbe sèche (dI du jeu web), 0 à 1.
static func _sec(x: float, z: float) -> float:
	return clampf((ArenaGrass._vnoise(x * 0.09 + 31.0, z * 0.09 + 7.0) - 0.42) * 2.6, 0.0, 1.0)


## Cartes d'un îlot, semées régulièrement (suite R2) sur toute l'herbe, hors haies et tronc : elles remplacent les
## touffes posées depuis le rang n0. Aux bouts arrondis, sans haie, les cartes sont couchées (l) pour couvrir le tapis,
## et les douze plus proches du bord suivent la bordure à intervalles réguliers, penchées vers l'intérieur.
func _semis_dense(ii: int, cx: float, cz: float, n: int, n0: int, tc: Array) -> void:
	var sg := signf(cz)
	var d := _sec(cx, cz)
	_tufts.resize(n0)
	tc.resize(n0)
	var bouts: Array = [[], []]      # [écart au bord, carte] pour chaque bout arrondi
	var j := 1
	while _tufts.size() - n0 < n and j < n * 40:
		var x := cx + (fposmod(0.5 + j * 0.7548776662466927, 1.0) * 2.0 - 1.0) * (IHX - 0.2) + (h1(j, ii) - 0.5) * 0.3
		var z := cz + (fposmod(0.5 + j * 0.5698402909980532, 1.0) * 2.0 - 1.0) * (IHZ - 0.2) + (h1(ii + 9, j) - 0.5) * 0.3
		j += 1
		var qx := absf(x - cx) - (IHX - IR)
		var qz := absf(z - cz) - (IHZ - IR)
		var eb := Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - IR
		if eb > -0.14 or Vector2(x - cx, z - cz - sg * (IHZ - 1.6)).length() < 0.24:
			continue
		var haie := false
		var sous := false
		for o in [-2.7, -0.1]:
			if absf(z - cz - sg * o) < 1.05:
				haie = haie or absf(x - cx) < 0.45
				sous = sous or absf(x - cx) < 0.95
		if haie or (sous and h1(j - 1, ii + 31) > 0.2):
			continue
		var v := 0.9 + 0.2 * h1(z * 5.0, x * 5.0)
		var col := Color((1.2 + 0.6 * d) * v * 0.82, (1.02 + 0.12 * d) * v * 0.78, (0.86 - 0.16 * d) * v * 0.9)
		var t := {"i": ii, "x": x, "z": z, "a": h1(x, z) * TAU, "l": 0.0,
			"s": (0.85 + 0.4 * h1(z, x)) * (0.55 if eb > -0.34 else 1.0), "hk": 1.0, "f": 0, "c": col}
		if absf(z - cz) > IHZ - 2.0:
			t["l"] = (1.0 if h1(j - 1, ii + 57) > 0.5 else -1.0) * (0.85 + 0.3 * h1(ii + 3, j - 1))
			t["s"] = (0.85 + 0.4 * h1(z, x)) * 1.05
			t["hk"] = 1.7
			bouts[1 if z > cz else 0].append([eb, t])
		_tufts.append(t)
		tc.append(col)
	var r := IR - 0.3                # arrondi suivi par le bord : 6 cm en dedans de la bordure
	var zc := IHZ - IR
	var droit := zc - 3.6
	var arc := PI * r / 2.0
	var tour := 2.0 * (droit + arc + IHX - IR)
	for e in 2:
		var ez := 1.0 if e == 1 else -1.0
		var bord: Array = bouts[e]
		bord.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
		for q in mini(12, bord.size()):
			var t: Dictionary = bord[q][1]
			var u := (q + 0.5) * tour / 12.0
			var sd := 1.0
			if u > tour / 2.0:
				u = tour - u
				sd = -1.0
			var o := clampf((u - droit) / r, 0.0, PI / 2.0)
			t["x"] = cx + sd * (-(IHX - IR + r * cos(o)) + maxf(u - droit - arc, 0.0))
			t["z"] = cz + ez * (3.6 + u if u < droit else zc + r * sin(o))
			t["a"] = atan2(sd * cos(o), -ez * sin(o)) + (h1(q, ii + 7 + e) - 0.5) * 0.5
			t["l"] = 0.55 + 0.25 * h1(q + e, ii)
			t["s"] = (0.85 + 0.4 * h1(t["z"], t["x"])) * 0.85


## Usure de l'herbe d'un îlot sous les quatre roues : chaque passage ajoute la même quantité quelle que soit la
## vitesse (environ un tiers) ; le patinage use aussi (pkUsure du jeu web).
func _usure(car: Car, n: int, sp: float, pas: float) -> void:
	var v := maxf(sp, car.spin * 5.0)
	if car.in_air or v < 0.4:
		return
	var cx: float = ISL[n][0]
	var cz: float = ISL[n][1]
	var r := car.ww * 0.5 + 0.03
	var du := 2.0 * IHX / 32.0
	var dv := 2.0 * IHZ / 128.0
	var add := 85.0 * v * pas / (2.0 * r)
	for w in car.wheels:
		var pw: Vector3 = car.global_transform * Vector3(w["x"], 0.0, w["z"])
		var lx := pw.x - cx
		var lz := pw.z - cz
		if absf(lx) > IHX - 0.12 + r or absf(lz) > IHZ - 0.12 + r:
			continue
		for j in range(maxi(0, floori((lz + IHZ - r) / dv)), mini(127, floori((lz + IHZ + r) / dv)) + 1):
			for i in range(maxi(0, floori((lx + IHX - r) / du)), mini(31, floori((lx + IHX + r) / du)) + 1):
				var d := Vector2((i + 0.5) * du - IHX - lx, (j + 0.5) * dv - IHZ - lz).length() / r
				if d >= 1.0:
					continue
				var o := j * 256 + n * 32 + i
				var q := _use_data[o]
				if q < 255:
					_use_data[o] = mini(255, int(q + add * (1.0 if d < 0.6 else (1.0 - d) * 2.5) + randf()))
					_use_sale |= 1 << n


## Texture d'usure renvoyée et touffes revues, au plus huit fois par seconde.
func _usure_pas(dt: float) -> void:
	_use_t += dt
	if _use_sale == 0 or _use_t < 0.12:
		return
	_use_t = 0.0
	_use_img.set_data(256, 128, false, Image.FORMAT_R8, _use_data)
	_use_tex.update(_use_img)
	for k in _tufts.size():
		var t: Dictionary = _tufts[k]
		var n: int = t["i"]
		if not _use_sale & (1 << n):
			continue
		var x: float = float(t["x"]) - ISL[n][0]
		var z: float = float(t["z"]) - ISL[n][1]
		var q := 0
		for o in [Vector2.ZERO, Vector2(0.18, 0.0), Vector2(-0.18, 0.0), Vector2(0.0, 0.18), Vector2(0.0, -0.18)]:
			var i := clampi(floori((x + o.x + IHX) / (2.0 * IHX) * 32.0), 0, 31)
			var j := clampi(floori((z + o.y + IHZ) / (2.0 * IHZ) * 128.0), 0, 127)
			q = maxi(q, _use_data[j * 256 + n * 32 + i])
		var f := 3 if q >= 185 else 2 if q >= 115 else 1 if q >= 45 else 0
		if f > int(t["f"]):
			t["f"] = f
			_tuft_mm.set_instance_transform(k, _tuft_xf(t))
			_tuft_mm.set_instance_color(k, (t["c"] as Color) * (TUC[f] as Color))
	_use_sale = 0


## Tapis des zones plantées : triangles de _flat_mesh avec, par sommet, la case d'usure (îlots) et l'herbe sèche.
func _tapis_mesh(tris: Array, ilots: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for t in tris:
		var a: Vector3 = t[0]
		var b: Vector3 = t[1]
		var c: Vector3 = t[2]
		var nm := (c - b).cross(a - b).normalized()
		var ii := -1
		if ilots:
			var m := (a + b + c) / 3.0
			for k in ISL.size():
				if absf(m.x - float(ISL[k][0])) < 3.0 and absf(m.z - float(ISL[k][1])) < 8.0:
					ii = k
		for p: Vector3 in [a, c, b]:
			if ii >= 0:
				var cx: float = ISL[ii][0]
				var cz: float = ISL[ii][1]
				st.set_uv(Vector2((ii + clampf((p.x - cx + IHX) / (2.0 * IHX), 0.0, 1.0)) / 8.0, clampf((p.z - cz + IHZ) / (2.0 * IHZ), 0.0, 1.0)))
				st.set_uv2(Vector2(_sec(cx, cz), 0.0))
			else:
				st.set_uv(Vector2(-1.0, 0.0))
				st.set_uv2(Vector2(_sec(p.x, p.z), 0.0))
			st.set_normal(nm)
			st.add_vertex(p)
	return st.commit()


func _tapis_mat() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/ilot_pelouse.gdshader")
	m.set_shader_parameter("pel_tex", preload("res://assets/arenas/ground/pelouse.webp"))
	m.set_shader_parameter("use_tex", _use_tex)
	return m


## Bordure haute d'un îlot : anneau de 0,24 m de large et 0,22 m de haut qui suit le rectangle arrondi
## (dessus, face extérieure, face intérieure), 6 pas par arrondi.
static func _kerb_tris(cx: float, cz: float, col: Color, out: Array, lawn: Color, top: Array) -> void:
	var o: Array[Vector3] = []
	var n: Array[Vector3] = []
	var corners := [[1.0, 1.0], [1.0, -1.0], [-1.0, -1.0], [-1.0, 1.0]]
	for k in 4:
		var c0 := Vector2(cx + corners[k][0] * (IHX - IR), cz + corners[k][1] * (IHZ - IR))
		for i in 7:
			var t := PI * 0.5 - k * PI * 0.5 - i * PI * 0.5 / 6.0
			var d := Vector2(cos(t), sin(t))
			o.append(Vector3(c0.x + d.x * IR, 0.0, c0.y + d.y * IR))
			n.append(Vector3(d.x, 0.0, d.y))
	var m := o.size()
	for i in m:
		var j := (i + 1) % m
		var a := o[i]
		var b := o[j]
		var ai := a - n[i] * 0.24
		var bi := b - n[j] * 0.24
		var h := Vector3(0.0, 0.22, 0.0)
		var y := Vector3(0.0, 0.19, 0.0)      # pelouse : elle suit l'arrondi (le simple pavé de Low et des téléphones dépasse aux coins)
		_tri_dir(Vector3(cx, 0.19, cz), a - n[i] * 0.12 + y, b - n[j] * 0.12 + y, Vector3.UP, lawn, top)
		_tri_dir(a + h, b + h, bi + h, Vector3.UP, col, out)
		_tri_dir(a + h, bi + h, ai + h, Vector3.UP, col, out)
		_tri_dir(a, b, b + h, n[i] + n[j], col, out)
		_tri_dir(a, b + h, a + h, n[i] + n[j], col, out)
		_tri_dir(ai, bi, bi + h, -(n[i] + n[j]), col, out)
		_tri_dir(ai, bi + h, ai + h, -(n[i] + n[j]), col, out)


## Triangle (ordre de three.js, comme _flat_mesh) dont la face regarde vers dir.
static func _tri_dir(a: Vector3, b: Vector3, c: Vector3, dir: Vector3, col: Color, out: Array) -> void:
	if (c - b).cross(a - b).dot(dir) < 0.0:
		out.append([a, c, b, col])
	else:
		out.append([a, b, c, col])


func _build_trees(at: Array) -> void:
	# Standard et plus sur ordinateur : les feuillus de la Clairière, en cartes (Arbres), à la taille des arbres d'alignement.
	# Low et téléphones gardent tronc et boules : aucune image de plus. Même choix que le jeu web (treeSet).
	if Quality.level() > 0 and not Quality._phone():
		var l: Array = []
		for i in at.size():
			var p: Vector3 = at[i]
			l.append([p.x, p.y, p.z, 0.82 * (0.85 + 0.3 * h1(i, 1.0)), [4, 5, 7][i % 3], h1(i, 5.0)])
		decor.arbres = Arbres.new(l, true)
		add_child(decor.arbres)
		for m in decor.arbres.materials():
			decor._time_mats.append(m)
			decor._wind_mats.append(m)
		for k in ISL.size():
			_cartes.append(decor.arbres.indice(at[k].x, at[k].z))
		return
	# Feuillus : tronc et houppier de trois boules à facettes (couleur de l'instance), qui ondulent en High.
	var trunk: Array = []
	ArenaDecor._cyl_tris(0.14, 0.2, 3.2, 7, Transform3D(Basis(), Vector3(0, 1.6, 0)), ArenaDecor.srgb(0x3b3026), trunk)
	_trunk_mm = _multi(ArenaDecor._flat_mesh(trunk), _detail_mat(), at.map(func(p: Vector3) -> Transform3D: return Transform3D(Basis(), p)), [], decor.hq).multimesh
	var crown := SurfaceTool.new()
	crown.begin(Mesh.PRIMITIVE_TRIANGLES)
	var blobs := [[Vector3(0, 4.3, 0), 2.1], [Vector3(0.9, 3.7, 0.5), 1.6], [Vector3(-0.8, 3.9, -0.6), 1.5]]
	var bm: ArrayMesh = ArenaDecor._bush_mesh(1.0)
	var arr := bm.surface_get_arrays(0)
	for b in blobs:
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		for i in v.size():
			crown.set_color(Color.WHITE)
			crown.set_normal(nn[i])
			crown.add_vertex(v[i] * float(b[1]) + (b[0] as Vector3))
	var cm := decor._sway_mat(0xffffff, 0.95)
	if cm is StandardMaterial3D:
		(cm as StandardMaterial3D).vertex_color_use_as_albedo = true
	var xf: Array = []
	var cols: Array = []
	for i in at.size():
		var p: Vector3 = at[i]
		var s := 0.85 + 0.3 * h1(i, 1.0)
		var cb := Basis(Vector3.UP, h1(i, 2.0) * TAU).scaled(Vector3(s, s * (0.9 + 0.2 * h1(i, 3.0)), s))
		_crown_b.append(cb)
		xf.append(Transform3D(cb, p))
		cols.append(ArenaDecor.srgb(0x2f4a22).lerp(ArenaDecor.srgb(0x556b2c), h1(i, 4.0)))
	_crown_mm = _multi(crown.commit(), cm, xf, cols, decor.hq).multimesh


# ---------------------------------------------------------------- rangées du personnel

func _build_rows() -> void:
	var z0 := decor.AZ + decor.DB + 0.4
	# Lignes des places : bandes blanches usées, une par séparation (nord, sud), et la rangée ouest.
	var lines: Array = []
	var wc := ArenaDecor.srgb(0xcfcabd)
	for sz in [-1.0, 1.0]:
		for k in 39:
			var x := -66.3 + k * ROW_W
			lines.append([x, sz * (z0 + ROW_D * 0.5), 0.0, ROW_D])
		lines.append([0.0, sz * (z0 + ROW_D), PI * 0.5, 38.0 * ROW_W])
	var xw := -(decor.AX + decor.DB + 0.4)
	for k in 25:
		var z := -40.0 + k * ROW_W
		if z > WGAP[0] - 5.0 and z < WGAP[1] + 3.0:
			continue
		lines.append([xw - ROW_D * 0.5, z, PI * 0.5, ROW_D])
	var tris: Array = []
	for l in lines:
		var b := Basis(Vector3.UP, l[2])
		var c := Vector3(l[0], 0.012, l[1])
		var h := b * Vector3(0.06, 0.0, l[3] * 0.5)
		var w := b * Vector3(0.06, 0.0, 0.0)
		var a := c - h - w
		var bb := c - h + w
		var cc := c + h + w
		var dd := c + h - w
		tris.append([a, cc, bb, wc])
		tris.append([a, dd, cc, wc])
	var lm := ArenaDecor.grime(0xffffff, 0.8, 2.5, 0.5, 0.0, false, true)
	_mesh_node(ArenaDecor._flat_mesh(tris), lm)
	# Voitures garées : places cuites par tools/gen_parking_cars.py (modèle, couleur, petite dérive dans la
	# place, une sur huit garée en marche arrière) ; on garde celles dont la priorité passe le réglage Décors.
	var lim := 255.0 * (0.48 + 0.2 * decor.k_decor)
	var per := {}
	for pl in _places:
		if float(pl[2]) >= lim:
			continue
		var id: String = STAFF[int(pl[0])][0]
		var xf := Transform3D(Basis(Vector3.UP, pl[5]), Vector3(pl[3], decor.OY + 0.01, pl[4]))
		if not per.has(id):
			per[id] = [[], []]
		per[id][0].append(xf)
		per[id][1].append(ArenaDecor.srgb(PAINT[int(pl[1])]))
	var pmat := _paint_mat()
	var dmat := _detail_mat()
	for id in per:
		var ms := _car_meshes(id, S)
		_multi(ms[0], pmat, per[id][0], per[id][1], decor.hq)
		_multi(ms[1], dmat, per[id][0], [], false)


# ---------------------------------------------------------------- clôture, portail, poste de garde

func _build_fence() -> void:
	var tex := load("res://assets/textures/zone_fence.png") as Texture2D
	var m := ArenaDecor.std()
	m.albedo_texture = tex
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.5
	if Quality.a2c():
		# Fils du grillage répartis sur les échantillons du MSAA (a2c du jeu web) : 0,1 + 0,4 = bord à 0,5.
		m.alpha_scissor_threshold = 0.1
		m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
		m.alpha_antialiasing_edge = 0.4
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.6
	m.metallic = 0.3
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var runs := [
		[Vector2(-XF, -ZF), Vector2(XF, -ZF)], [Vector2(-XF, ZF), Vector2(XF, ZF)],
		[Vector2(XF, -ZF), Vector2(XF, -GATE - 2.2)], [Vector2(XF, GATE + 2.2), Vector2(XF, ZF)],
		[Vector2(-XF, -ZF), Vector2(-XF, WGAP[0])], [Vector2(-XF, WGAP[1]), Vector2(-XF, ZF)],
	]
	var posts: Array = []
	for r in runs:
		var a: Vector2 = r[0]
		var b: Vector2 = r[1]
		_wall_quad(st, a, b, 0.0, 2.0, 2.5)
		var n := int(ceil(a.distance_to(b) / 2.5))
		for k in n + 1:
			var p := a.lerp(b, float(k) / n)
			posts.append(Transform3D(Basis(), Vector3(p.x, 1.05, p.y)))
	_mesh_node(st.commit(), m)
	var pb := BoxMesh.new()
	pb.size = Vector3(0.07, 2.1, 0.07)
	_multi(pb, _mat(0x46524a, 0.55, 0.4), posts)


func _build_gate() -> void:
	var steel := _mat(0x3c4842, 0.5, 0.45)
	var concrete := ArenaDecor.grime(0x8e8a80, 0.9, 1.2, 0.35, 1.0, false)
	var tris: Array = []
	var sc := ArenaDecor.srgb(0xffffff)
	# Portail coulissant fermé : cadre, barreaudage serré, rail au sol ; deux piliers de béton.
	var gx := XF
	var bars: Array = []
	for k in 2:
		var yy: float = [0.12, 2.0][k]
		_box_tris(Vector3(gx, yy, 0.0), Vector3(0.09, 0.12, 2.0 * GATE + 0.6), 0.0, sc, tris)
	for k in 2:
		_box_tris(Vector3(gx, 1.06, [-GATE - 0.25, GATE + 0.25][k]), Vector3(0.1, 2.0, 0.1), 0.0, sc, tris)
	var z := -GATE
	while z <= GATE:
		bars.append(Transform3D(Basis(), Vector3(gx, 1.06, z)))
		z += 0.14
	_box_tris(Vector3(gx, 0.02, 0.0), Vector3(0.14, 0.04, 2.0 * GATE + 6.0), 0.0, sc, tris)
	# Portique : deux poteaux, la traverse et l'enseigne de la zone tournée vers l'enceinte.
	for sz in [-1.0, 1.0]:
		_box_tris(Vector3(gx + 0.6, 3.3, sz * (GATE + 1.6)), Vector3(0.36, 6.6, 0.36), 0.0, sc, tris)
	_box_tris(Vector3(gx + 0.6, 6.7, 0.0), Vector3(0.4, 0.3, 2.0 * GATE + 3.6), 0.0, sc, tris)
	_mesh_node(ArenaDecor._flat_mesh(tris), steel, decor.hq)
	var bm := BoxMesh.new()
	bm.size = Vector3(0.04, 1.8, 0.04)
	_multi(bm, steel, bars)
	var pill: Array = []
	for sz in [-1.0, 1.0]:
		_box_tris(Vector3(gx, 1.3, sz * (GATE + 0.75)), Vector3(0.6, 2.6, 0.6), 0.0, sc, pill)
	_mesh_node(ArenaDecor._flat_mesh(pill), concrete, decor.hq)
	var sign_tex := load("res://assets/textures/zone_sign.png") as Texture2D
	_sign(sign_tex, Rect2(0, 0, 1, 0.5), Vector3(gx + 0.35, 5.35, 0.0), Vector2(2.0 * GATE + 2.0, 2.4), -PI * 0.5)
	# Lampe sous la traverse, au-dessus du portail (repère de nuit).
	var lamp := _emis(0xffc070, 3.2)
	_lamp_mats.append(lamp)
	var lb := BoxMesh.new()
	lb.size = Vector3(0.5, 0.16, 0.9)
	var lh := _mesh_node(lb, lamp)
	lh.position = Vector3(gx + 0.2, 6.45, 0.0)
	_pool(Vector3(gx - 3.0, 0.0, 0.0), 9.0, Color(1.0, 0.72, 0.4))
	_light(Vector3(gx - 0.6, 6.0, 0.0), Color(1.0, 0.75, 0.45), 18.0, 2.2)
	# Poste de garde à droite du portail (côté enceinte), fenêtre chaude tournée vers l'enceinte et le portail.
	var gp := Vector3(XF - 4.6, 0.0, GATE + 5.2)
	var gt: Array = []
	_box_tris(gp + Vector3(0, 1.4, 0), Vector3(4.4, 2.8, 3.2), 0.0, sc, gt)
	_mesh_node(ArenaDecor._flat_mesh(gt), ArenaDecor.grime(0xc4beae, 0.9, 1.0, 0.35, 0.6, false), decor.hq)
	var rt: Array = []
	_box_tris(gp + Vector3(0, 2.92, 0), Vector3(5.0, 0.24, 3.8), 0.0, sc, rt)
	_box_tris(gp + Vector3(-2.21, 1.05, -0.9), Vector3(0.04, 2.1, 0.95), 0.0, ArenaDecor.srgb(0x2a2c30), rt)
	_mesh_node(ArenaDecor._flat_mesh(rt), _detail_mat())
	var win := _emis(0xffc27a, 1.6)
	win.albedo_color = Color(0.35, 0.3, 0.22)
	_win_mats.append(win)
	var wq := QuadMesh.new()
	wq.size = Vector2(2.2, 1.0)
	var w1 := _mesh_node(wq, win)
	w1.position = gp + Vector3(-2.215, 1.75, 0.55)
	w1.rotation.y = -PI * 0.5
	var wq2 := QuadMesh.new()
	wq2.size = Vector2(1.6, 1.0)
	var w2 := _mesh_node(wq2, win)
	w2.position = gp + Vector3(0.4, 1.75, -1.615)
	w2.rotation.y = PI
	_sign(sign_tex, Rect2(0, 0.5, 0.5, 0.5), gp + Vector3(-2.24, 2.55, 0.55), Vector2(2.4, 1.2 * 0.5), -PI * 0.5)
	_pool(gp + Vector3(-4.0, 0.0, -0.3), 6.0, Color(1.0, 0.78, 0.5))
	_light(gp + Vector3(-3.0, 1.8, 0.0), Color(1.0, 0.78, 0.5), 9.0, 1.1)
	# Panneau du quai sur un poteau, côté nord de l'esplanade.
	_sign(sign_tex, Rect2(0.5, 0.5, 0.5, 0.5), Vector3(XF - 8.0, 2.4, -GATE - 6.0), Vector2(2.0, 1.0), -PI * 0.5)
	var sp := BoxMesh.new()
	sp.size = Vector3(0.08, 1.9, 0.08)
	_mesh_node(sp, steel).position = Vector3(XF - 7.95, 0.95, -GATE - 6.0)


## Panneau texturé (partie uv de l'atlas) centré en c, taille sz, tourné de a autour de y.
func _sign(tex: Texture2D, uv: Rect2, c: Vector3, sz: Vector2, a: float) -> void:
	var m := ArenaDecor.std()
	m.albedo_texture = tex
	m.uv1_scale = Vector3(uv.size.x, uv.size.y, 1.0)
	m.uv1_offset = Vector3(uv.position.x, uv.position.y, 0.0)
	m.roughness = 0.6
	m.emission_enabled = true
	m.emission_texture = tex
	m.emission = Color(0.25, 0.25, 0.25)
	m.emission_energy_multiplier = 0.15
	_sign_mats.append(m)
	var q := QuadMesh.new()
	q.size = sz
	var mi := _mesh_node(q, m)
	mi.position = c
	mi.rotation.y = a


# ---------------------------------------------------------------- police, ambulance

func _build_emergency() -> void:
	var pmat := _paint_mat()
	var dmat := _detail_mat()
	# Police : berline blanche, bas de caisse bleu nuit et filet bleu, rampe de toit (feux bleus lents).
	var pol := _car_meshes("mu", S, func(c: Vector3, h: float) -> Color:
		if c.y < h * 0.46:
			return ArenaDecor.srgb(0x1c2852)
		if c.y < h * 0.5:
			return ArenaDecor.srgb(0x3f6fc4)
		return ArenaDecor.srgb(0xe8e8e4))
	var pxf := Transform3D(Basis(Vector3.UP, -PI * 0.5 + 0.35), Vector3(XF - 11.0, decor.OY + 0.01, -GATE - 4.5))
	_car_node(pol, pmat, dmat, pxf, Vector3(0.0, pol[2], -0.15 * S), Vector3(1.15, 0.12, 0.26))
	# Ambulance : fourgon blanc à bande en damier jaune et vert, gyrophares sur la cellule.
	var sa := S * 0.82
	var amb := _car_meshes("tr", sa, func(c: Vector3, h: float) -> Color:
		if c.y > h * 0.3 and c.y < h * 0.44:
			var k := int(floor(c.z / 0.6)) + int(floor((c.y - h * 0.3) / (h * 0.07)))
			return ArenaDecor.srgb(0xe2c22a if k % 2 == 0 else 0x2e8a48)
		return ArenaDecor.srgb(0xecece8))
	var axf := Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(-(decor.AX + decor.DB + 9.0), decor.OY + 0.01, (WGAP[0] + WGAP[1]) * 0.5))
	_car_node(amb, pmat, dmat, axf, Vector3(0.0, amb[2], 2.3 * sa), Vector3(1.3, 0.14, 0.3))


func _car_node(ms: Array, pmat: Material, dmat: Material, xf: Transform3D, bar: Vector3, bsz: Vector3) -> void:
	for k in 2:
		var mi := _mesh_node(ms[k], pmat if k == 0 else dmat, k == 0 and decor.hq)
		mi.transform = xf
	var b := BoxMesh.new()
	b.size = bsz
	var bm := _emis(0x3a6cff, 1.0)
	_beacons.append(bm)
	var mi2 := _mesh_node(b, bm)
	mi2.transform = xf * Transform3D(Basis(), bar + Vector3(0, bsz.y * 0.5, 0))


# ---------------------------------------------------------------- carcasses brûlées

## Carcasses : les carrosseries cuites sans pneus (les roues sont les 120 derniers triangles : on n'en garde que
## les jantes), ni vitres, ni feux, ni plaque ; peinture carbonisée, cendre sur le dessus, rouille par endroits ;
## posées sur les jantes, un peu de travers.
## Même construction que le bloc « burnt-out wrecks » de docs/index.html.
func _build_wrecks() -> void:
	var m: Material
	if _vert():
		m = ShaderMaterial.new()
		(m as ShaderMaterial).shader = preload("res://shaders/tole_brulee.gdshader")
	else:
		m = _detail_mat(true)
		(m as StandardMaterial3D).roughness = 0.95
	var C0 := ArenaDecor.srgb(0x1b1917)
	var C1 := ArenaDecor.srgb(0x2c2723)
	var R0 := ArenaDecor.srgb(0x4a3326)
	var ash := ArenaDecor.srgb(0x77716a)
	var dk := ArenaDecor.srgb(0x161514)
	var rb := ArenaDecor.srgb(0x8a5230)
	for w in WRECKS:
		var d: Array = _models[w[0]]
		var pos: PackedVector3Array = d[0]
		var tri: PackedInt32Array = d[1]
		var cls: PackedByteArray = d[2]
		var nt := cls.size() - 120
		var y0 := 1e9
		var top := 0.0
		for p in pos:
			top = maxf(top, p.y)
		for t in range(nt, cls.size()):
			if cls[t] == 3:
				for k in 3:
					y0 = minf(y0, pos[tri[t * 3 + k]].y)
		# Tôle lissée (normales par sommet) et teintes en larges plages : suie, rouille à mi-hauteur, cendre sur le dessus.
		# Les facettes tirées une à une faisaient un camouflage. Même calcul dans le jeu web.
		var hs := (top - y0) * S
		var vs := PackedVector3Array()
		vs.resize(pos.size())
		for i in pos.size():
			vs[i] = Vector3(pos[i].x * S, (pos[i].y - y0) * S + 0.03, pos[i].z * S)
		var nn := PackedVector3Array()
		nn.resize(pos.size())
		var keep := func(t: int) -> bool:
			var k := int(cls[t])
			return (k == 0 or k == 1 or k == 3) if t < nt else k == 3
		for t in cls.size():
			if not keep.call(t):
				continue
			var fn := (vs[tri[t * 3 + 2]] - vs[tri[t * 3 + 1]]).cross(vs[tri[t * 3]] - vs[tri[t * 3 + 1]])
			for q in 3:
				nn[tri[t * 3 + q]] += fn
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var cv := PackedColorArray()      # teinte de la tôle : calculée une fois par sommet
		cv.resize(pos.size())
		var fait := PackedByteArray()
		fait.resize(pos.size())
		for t in cls.size():
			if not keep.call(t):
				continue
			var k := int(cls[t])
			# Ordre inverse pour Godot (faces visibles dans le sens horaire), comme ArenaDecor._flat_mesh : dans l'ordre du
			# fichier, le matériau à deux faces retournait la normale et l'éclairage s'inversait.
			for q: int in [0, 2, 1]:
				var j := tri[t * 3 + q]
				var p := vs[j]
				var n := nn[j].normalized() if nn[j].length_squared() > 0.0 else Vector3.UP
				var col := dk
				if t >= nt:
					col = R0.lerp(dk, 0.5)
				elif k == 0:
					if fait[j] == 0:
						fait[j] = 1
						var hh := p.y / hs
						var n1 := _vn3(p * 1.6)
						var n2 := _vn3(p * 0.9 + Vector3(7.0, 0.0, 3.0))
						var n3 := _vn3(p * 4.5 + Vector3(0.0, 5.0, 0.0))
						var c := C0.lerp(C1, n1)
						c = c.lerp(R0.lerp(rb, n3), smoothstep(0.4, 0.56, n2) * smoothstep(0.08, 0.3, hh) * (1.0 - smoothstep(0.8, 0.98, hh)) * 0.95)
						c = c.lerp(ash.lerp(C1, n3 * 0.5), smoothstep(0.35, 0.8, n.y) * smoothstep(0.25, 0.5, n1) * 0.85)
						c = c * (0.72 + 0.28 * smoothstep(0.0, 0.3, hh))
						c.a = 1.0
						cv[j] = c
					col = cv[j]
				st.set_color(col)
				st.set_normal(n)
				st.add_vertex(p)
		var mi := _mesh_node(st.commit(), m, decor.hq)
		mi.transform = Transform3D(Basis(Vector3.UP, w[3]) * Basis(Vector3.RIGHT, w[7]) * Basis(Vector3.BACK, w[6]), Vector3(w[1], decor.OY, w[2]))


## Fumée (Standard et plus) : panache de la cheminée, plan fixe tourné vers le parking, et filets au-dessus de trois épaves
## brûlées, plans tournés vers la caméra par le shader (shaders/fumee.gdshader). Mêmes cotes que le jeu web.
func _build_smoke() -> void:
	if Quality.level() == 0:
		return
	var f := _smoke(Vector2(30.0, 50.0), Vector3(CHIMNEY.x, decor.OY + 44.6, CHIMNEY.y), 0.42, 0.5, false, Vector3(0.55, 0.56, 0.6), Vector3(0.035, 0.04, 0.055))
	f.rotation.y = atan2(-CHIMNEY.x, -CHIMNEY.y)
	for i: int in [0, 2, 4]:
		var w: Array = WRECKS[i]
		_smoke(Vector2(2.4, 6.5), Vector3(w[1], decor.OY + 0.9, w[2]), 0.3, 0.38, true, Vector3(0.17, 0.17, 0.18), Vector3(0.02, 0.02, 0.026))


func _smoke(size: Vector2, pos: Vector3, k: float, a: float, carte: bool, jour: Vector3, nuit: Vector3) -> MeshInstance3D:
	var q := QuadMesh.new()
	q.size = size
	q.center_offset = Vector3(0.0, size.y * 0.5, 0.0)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/fumee.gdshader")
	m.set_shader_parameter("k", k)
	m.set_shader_parameter("a", a)
	m.set_shader_parameter("carte", carte)
	m.set_shader_parameter("taille", size)
	m.set_shader_parameter("teinte", jour)
	var mi := _mesh_node(q, m)
	mi.position = pos
	mi.extra_cull_margin = size.x
	decor._time_mats.append(m)
	_fumees.append([m, jour, nuit])
	return mi


## Bruit lissé à trois dimensions (0 à 1), le même que vn3 du jeu web.
static func _vn3(p: Vector3) -> float:
	var i := p.floor()
	var f := p - i
	f = f * f * (Vector3(3.0, 3.0, 3.0) - 2.0 * f)
	return lerpf(lerpf(lerpf(_h3(i.x, i.y, i.z), _h3(i.x + 1.0, i.y, i.z), f.x), lerpf(_h3(i.x, i.y + 1.0, i.z), _h3(i.x + 1.0, i.y + 1.0, i.z), f.x), f.y),
		lerpf(lerpf(_h3(i.x, i.y, i.z + 1.0), _h3(i.x + 1.0, i.y, i.z + 1.0), f.x), lerpf(_h3(i.x, i.y + 1.0, i.z + 1.0), _h3(i.x + 1.0, i.y + 1.0, i.z + 1.0), f.x), f.y), f.z)


static func _h3(a: float, b: float, c: float) -> float:
	return fposmod(sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453, 1.0)


# ---------------------------------------------------------------- hangars, cheminée

func _build_hangars() -> void:
	var clad := ArenaDecor.std()
	clad.albedo_texture = load("res://assets/textures/zone_clad.png")
	clad.roughness = 0.7
	clad.metallic = 0.2
	clad.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	clad.cull_mode = BaseMaterial3D.CULL_DISABLED
	_clad = clad
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var roof: Array = []
	var doors: Array = []
	var rc := ArenaDecor.srgb(0x3b3e42)
	var dc := ArenaDecor.srgb(0x24272b)
	var tint := [0x9aa3ab, 0xa9a28f, 0x8d9aa0]
	for i in HANGARS.size():
		var h: Array = HANGARS[i]
		var cx: float = h[0]
		var cz: float = h[1]
		var hx: float = h[2] * 0.5
		var hz: float = h[3] * 0.5
		var H: float = h[4]
		var c := [Vector2(cx - hx, cz - hz), Vector2(cx + hx, cz - hz), Vector2(cx + hx, cz + hz), Vector2(cx - hx, cz + hz)]
		for k in 4:
			_wall_quad(st, c[k], c[(k + 1) % 4], 0.0, H, 8.0, 16.0, true)      # l'image couvre 16 m de haut
		var kind: int = h[5]
		if kind == 1:
			var n := int(h[2] / 9.0)
			for k in n:
				var x0: float = cx - hx + k * float(h[2]) / n
				var x1: float = x0 + float(h[2]) / n
				var A := Vector3(x0, H, cz - hz)
				var B := Vector3(x1, H, cz - hz)
				var C := Vector3(x0, H + 3.0, cz - hz)
				var A2 := Vector3(x0, H, cz + hz)
				var B2 := Vector3(x1, H, cz + hz)
				var C2 := Vector3(x0, H + 3.0, cz + hz)
				roof.append([A, C, C2, rc])
				roof.append([A, C2, A2, rc])
				roof.append([C, B, B2, rc])
				roof.append([C, B2, C2, rc])
				roof.append([A, B, C, rc])
				roof.append([A2, C2, B2, rc])
		elif kind == 2:
			var segs := 10
			for k in segs:
				var a0 := PI * k / segs
				var a1 := PI * (k + 1) / segs
				var p0 := Vector3(cx + cos(a0) * hx, H + sin(a0) * hx * 0.3, 0)
				var p1 := Vector3(cx + cos(a1) * hx, H + sin(a1) * hx * 0.3, 0)
				roof.append([Vector3(p0.x, p0.y, cz - hz), Vector3(p1.x, p1.y, cz - hz), Vector3(p1.x, p1.y, cz + hz), rc])
				roof.append([Vector3(p0.x, p0.y, cz - hz), Vector3(p1.x, p1.y, cz + hz), Vector3(p0.x, p0.y, cz + hz), rc])
				for sz in [-1.0, 1.0]:
					roof.append([Vector3(cx, H, cz + sz * hz), Vector3(p0.x, p0.y, cz + sz * hz), Vector3(p1.x, p1.y, cz + sz * hz), rc])
		else:
			_box_tris(Vector3(cx, H + 0.25, cz), Vector3(h[2] - 0.3, 0.5, h[3] - 0.3), 0.0, rc, roof)
		# Quais et portes sectionnelles sur la face tournée vers le parking.
		var fx := 1.0 if absf(cx) > absf(cz) else 0.0
		var face := Vector2(-signf(cx) * fx, -signf(cz) * (1.0 - fx))
		var span := hz if fx > 0.0 else hx
		var nd := clampi(int(span / 6.0), 2, 6)
		for k in nd:
			var o := -span + (k + 0.5) * 2.0 * span / nd
			var p := Vector3(cx + face.x * (hx + 0.06) + (0.0 if fx > 0.0 else o), 2.2, cz + face.y * (hz + 0.06) + (o if fx > 0.0 else 0.0))
			_box_tris(p, Vector3(0.1, 4.0, 3.6) if fx > 0.0 else Vector3(3.6, 4.0, 0.1), 0.0, dc, doors)
		# Une fenêtre éclairée par hangar visible depuis le parking.
		var wp := Vector3(cx + face.x * (hx + 0.08) + (0.0 if fx > 0.0 else -span * 0.6), H * 0.62, cz + face.y * (hz + 0.08) + (span * 0.55 if fx > 0.0 else 0.0))
		var win := _emis(0xffbe78 if i % 3 else 0xdfe8ff, 1.6)
		win.albedo_color = Color(0.2, 0.2, 0.2)
		_win_mats.append(win)
		var q := QuadMesh.new()
		q.size = Vector2(2.4, 1.1)
		var wm := _mesh_node(q, win)
		wm.position = wp
		wm.rotation.y = atan2(face.x, face.y)
	var mi := _mesh_node(st.commit(), clad, decor.hq)
	mi.name = "Hangars"
	_mesh_node(ArenaDecor._flat_mesh(roof), _detail_mat(true), decor.hq)
	_mesh_node(ArenaDecor._flat_mesh(doors), _detail_mat())
	# Cheminée de 44 m, deux bagues sombres, feu rouge lent au sommet (visible de partout).
	var ch: Array = []
	ArenaDecor._cyl_tris(1.3, 1.9, 44.0, 14, Transform3D(Basis(), Vector3(CHIMNEY.x, 22.0, CHIMNEY.y)), ArenaDecor.srgb(0x8f8a80), ch)
	for y in [30.0, 40.0]:
		ArenaDecor._cyl_tris(1.48, 1.52, 1.2, 14, Transform3D(Basis(), Vector3(CHIMNEY.x, y, CHIMNEY.y)), ArenaDecor.srgb(0x2c2a28), ch)
	_mesh_node(ArenaDecor._flat_mesh(ch), _detail_mat(), decor.hq)


## Feu rouge lent au sommet de la cheminée de 44 m (hangars ou zone industrielle).
func _build_red_light() -> void:
	_red_mat = _emis(0xff2a1a, 2.5)
	var rb := BoxMesh.new()
	rb.size = Vector3(0.6, 0.4, 0.6)
	_mesh_node(rb, _red_mat).position = Vector3(CHIMNEY.x, 44.3, CHIMNEY.y)


# ---------------------------------------------------------------- zone industrielle

## Zone industrielle des quatre côtés (ZoneIndus : mêmes données que le jeu web).
func _build_zone() -> void:
	_zone_mats = ZoneIndus.build(self, ZONE_DATA, decor.OY)


# ---------------------------------------------------------------- éclairage public

func _build_lamps() -> void:
	# [position du pied, direction du bras (lacet), îlot] : îlots intérieurs (vers l'allée centrale),
	# bandes plantées nord et sud, bande ouest.
	var L: Array = []
	for c in ISL:
		if absf(c[0]) < 20.0:
			L.append([Vector3(c[0], 0.18, c[1] - signf(c[1]) * (IHZ - 0.7)), PI * 0.5 + signf(c[1]) * PI * 0.5, true])
	for sz in [-1.0, 1.0]:
		for k in 8:
			L.append([Vector3(-84.0 + k * 24.0, 0.16, sz * (ZF - 2.0)), PI if sz > 0.0 else 0.0, false])
	for z in [-38.0, 38.0]:
		L.append([Vector3(-(XF - 2.0), 0.16, z), PI * 0.5, false])
	var tris: Array = []
	var pc := ArenaDecor.srgb(0x6b6e70)
	ArenaDecor._cyl_tris(0.07, 0.11, 7.6, 7, Transform3D(Basis(), Vector3(0, 3.8, 0)), pc, tris)
	_box_tris(Vector3(0, 7.55, 0.7), Vector3(0.09, 0.09, 1.5), 0.0, pc, tris)
	_box_tris(Vector3(0, 7.5, 1.45), Vector3(0.34, 0.16, 0.62), 0.0, ArenaDecor.srgb(0x3a3c3e), tris)
	var pole := ArenaDecor._flat_mesh(tris)
	var head := BoxMesh.new()
	head.size = Vector3(0.3, 0.04, 0.56)
	var xf: Array = []
	var heads := [[], []]
	var warm := _emis(0xffb060, 3.2)
	var pale := _emis(0xffd49a, 3.2)
	_lamp_mats.append(warm)
	_lamp_mats.append(pale)
	var flick_done := false
	var real := 0
	for i in L.size():
		var e: Array = L[i]
		var p: Vector3 = e[0]
		var b := Basis(Vector3.UP, e[1])
		var t := Transform3D(b, p)
		xf.append(t)
		var hp := t * Vector3(0, 7.41, 1.45)
		var col := Color(1.0, 0.66, 0.36) if i % 3 else Color(1.0, 0.8, 0.56)
		if e[2] and not flick_done and p.x < 0.0 and p.z > 0.0:
			# Lampe d'îlot qui grésille (près de l'allée centrale, côté nord-ouest).
			flick_done = true
			_flick_mat = _emis(0xffb060, 3.2)
			var fh := _mesh_node(head, _flick_mat)
			fh.transform = Transform3D(b, hp)
		else:
			heads[0 if i % 3 else 1].append(Transform3D(b, hp))
		_pool(Vector3(hp.x, 0.0, hp.z), 6.0 if e[2] else 6.5, col)
		if e[2] and real < 4:
			real += 1
			_light(hp + Vector3(0, -0.4, 0), col, 15.0, 1.6)
	_multi(pole, _detail_mat(), xf, [], decor.hq)
	_multi(head, warm, heads[0])
	_multi(head, pale, heads[1])


## Flaque de lumière au sol sous une lampe (quad additif, la nuit seulement ; dès Low).
func _pool(p: Vector3, r: float, col: Color) -> void:
	var m := ShaderMaterial.new()
	m.shader = POOL
	m.set_shader_parameter("col", col)
	var q := PlaneMesh.new()
	q.size = Vector2(2.0 * r, 2.0 * r)
	var mi := _mesh_node(q, m)
	mi.position = Vector3(p.x, decor.OY + 0.03, p.z)
	_night_nodes.append(mi)


## Vraie lumière (High et xHigh seulement), sans ombre.
func _light(p: Vector3, col: Color, rng: float, e: float) -> void:
	if not decor.hq:
		return
	var l := OmniLight3D.new()
	l.light_color = col
	l.light_energy = e
	l.omni_range = rng
	l.omni_attenuation = 1.4
	l.shadow_enabled = false
	l.position = p
	add_child(l)
	_lights.append(l)


const POOL := preload("res://shaders/light_pool.gdshader")
const BAND := preload("res://shaders/sky_band.gdshader")


## Heure bleue : bande dégradée bleu profond tout autour de l'horizon, derrière les hangars (nuit seulement).
func _build_sky_band() -> void:
	var cm := CylinderMesh.new()
	cm.top_radius = 470.0
	cm.bottom_radius = 470.0
	cm.height = 90.0
	cm.radial_segments = 48
	cm.rings = 1
	cm.cap_top = false
	cm.cap_bottom = false
	var m := ShaderMaterial.new()
	m.shader = BAND
	_sky_band = _mesh_node(cm, m)
	_sky_band.position.y = 40.0
