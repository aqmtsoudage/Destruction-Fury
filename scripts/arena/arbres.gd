class_name Arbres
extends Node3D
## Arbres de la Clairière, arbres d'alignement du Skatepark (SkateDecor), du Parking (ParkingZone) et de City (CityDecor), arbres du
## lointain du Champ de maïs (MaisDecor) : une carte de cinq rangs par arbre, ajustée à sa silhouette et tournée vers la caméra
## (shaders/arbre.gdshader), un seul dessin pour toute la forêt et un autre pour son ombre (shaders/arbre_ombre.gdshader,
## carte tournée vers le soleil). Huit arbres modélisés sous Blender (tools/blender/blend_arbres.py, post_arbres.py), couleur
## et lumière enregistrées. Même calcul que treeSet dans docs/index.html.

## Demi-largeurs gauche et droite de chaque espèce, du pied à la cime (part de la carte), données par post_arbres.py.
const HULL := [
	[-0.474, 0.5, -0.5, 0.491, -0.318, 0.322, -0.19, 0.204, -0.028, 0.035],
	[-0.312, 0.256, -0.435, 0.436, -0.252, 0.268, -0.149, 0.146, -0.028, 0.028],
	[-0.344, 0.277, -0.473, 0.5, -0.27, 0.279, -0.184, 0.158, -0.044, 0.032],
	[-0.054, 0.056, -0.092, 0.253, -0.407, 0.477, -0.48, 0.314, -0.17, 0.158],
	[-0.054, 0.05, -0.355, 0.367, -0.5, 0.5, -0.324, 0.39, -0.038, 0.028],
	[-0.057, 0.048, -0.451, 0.5, -0.44, 0.499, -0.313, 0.09, -0.028, 0.028],
	[-0.153, 0.034, -0.396, 0.355, -0.407, 0.5, -0.312, 0.299, -0.069, 0.074],
	[-0.044, 0.042, -0.39, 0.442, -0.5, 0.476, -0.246, 0.329, -0.032, 0.028]
]

var _l: Array = []                 # [x, y, z, échelle, case, tirage]
var _mm: MultiMesh
var _mat: ShaderMaterial
var _smat: ShaderMaterial
var _sun := Vector3.ZERO
var _petit := false
var _ville := false


## list : [x, y, z, échelle, case (0 à 3 conifères, 4 à 7 feuillus), tirage].
## petit : peu d'arbres, vus de loin (Skatepark) : l'image de 1024 suffit quel que soit le niveau des textures.
## ville : arbres de rue vus de près (City) : pleine définition, sans brume de forêt.
func _init(list: Array, petit := false, ville := false) -> void:
	name = "Arbres"
	_l = list
	_petit = petit
	_ville = ville
	# Du centre vers l'extérieur : les arbres de devant cachent les autres avant qu'ils ne soient calculés.
	_l.sort_custom(func(a: Array, b: Array) -> bool: return Vector2(a[0], a[2]).length_squared() < Vector2(b[0], b[2]).length_squared())
	var lit := Quality.level() > 0
	var h := PackedVector2Array()
	for r: Array in HULL:
		for i in 5:
			h.append(Vector2(r[i * 2], r[i * 2 + 1]))
	var ta := Tribune.tex("arbres_a" + ("2k" if Quality.value("tx") >= 2 and not petit else "1k"))
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/arbre.gdshader")
	_smat = ShaderMaterial.new()
	_smat.shader = preload("res://shaders/arbre_ombre.gdshader")
	for m: ShaderMaterial in [_mat, _smat]:
		m.set_shader_parameter("arbres_a", ta)
		m.set_shader_parameter("hull", h)
	_mat.set_shader_parameter("lumiere", lit)
	if lit:
		_mat.set_shader_parameter("arbres_l", Tribune.tex("arbres_l1k"))
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var ix := PackedInt32Array()
	for j in 5:
		for s in 2:
			v.append(Vector3(s - 0.5, j, 0.0))
			uv.append(Vector2(s, j))
	for j in range(0, 8, 2):
		ix.append_array([j, j + 1, j + 3, j, j + 3, j + 2])
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_mm = MultiMesh.new()
	_mm.transform_format = MultiMesh.TRANSFORM_3D
	_mm.use_custom_data = true
	_mm.mesh = mesh
	_mm.instance_count = _l.size()
	for i in _l.size():
		_mm.set_instance_transform(i, Transform3D(Basis(), Vector3(_l[i][0], _l[i][1], _l[i][2])))
	for k in 2:
		var n := MultiMeshInstance3D.new()
		n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		n.multimesh = _mm
		n.material_override = _mat if k == 0 else _smat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if k == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		n.custom_aabb = AABB(Vector3(-260.0, -2.0, -260.0), Vector3(520.0, 40.0, 520.0))
		add_child(n)


## Arbres du lointain du Champ de maïs (hors de l'aire de jeu, les plus proches à une trentaine de mètres de son bord) :
## chacun suit l'ombre du nuage à son pied
## (shaders/inc/front.gdshaderinc, comme le maillage du lointain) et aucun ne porte d'ombre (le dessin des ombres est retiré).
func lointain() -> void:
	_mat.set_shader_parameter("front", true)
	var n := get_child(1)
	remove_child(n)
	n.free()


## Rang de l'arbre planté en (x, z) : la liste est triée à la création. -1 s'il n'y en a pas.
func indice(x: float, z: float) -> int:
	for i in _l.size():
		if absf(_l[i][0] - x) < 0.01 and absf(_l[i][2] - z) < 0.01:
			return i
	return -1


## Penche l'arbre i de la pente t (x, z) : arbres d'îlot du Parking pliés par une voiture (ParkingZone). L'axe vertical de
## l'instance porte la pente, lue par les deux shaders.
func plier(i: int, t: Vector2) -> void:
	_mm.set_instance_transform(i, Transform3D(Basis(Vector3.RIGHT, Vector3(t.x, 1.0, t.y), Vector3.BACK), Vector3(_l[i][0], _l[i][1], _l[i][2])))


## Vrai : pas de brume entre les arbres de la forêt le jour (le paysage au loin donne la profondeur).
var sans_brume := false


## Matériaux animés par le temps et le vent (ArenaDecor).
func materials() -> Array[ShaderMaterial]:
	return [_mat, _smat]


## Lumière du moment : direction du soleil, puis couleurs linéaires déjà multipliées par leur force ; hz : couleur affichée de
## l'horizon. Appelé par Weather à chaque changement.
func light(sd: Vector3, sun: Color, sky: Color, gnd: Color, fil: Color, hz: Color, night: bool) -> void:
	if not sd.is_equal_approx(_sun):
		_sun = sd
		_shade(sd)
		for m in materials():
			m.set_shader_parameter("sun_dir", sd)
	if night:
		sun *= 0.55
		sky *= 0.7
	for p: Array in [["sun_c", sun], ["sky_c", sky], ["gnd_c", gnd], ["fil_c", fil]]:
		_mat.set_shader_parameter(p[0], Vector3(p[1].r, p[1].g, p[1].b))
	_mat.set_shader_parameter("brume", Vector3(hz.r * hz.r, hz.g * hz.g, hz.b * hz.b) * 1.6)
	# Arbres de ville : pas de brume de forêt entre eux.
	_mat.set_shader_parameter("brume_k", Vector3(0.002, 0.4, 0.0) if night else Vector3(0.0015, 0.5, 0.0) if _petit or _ville else Vector3(0.0 if sans_brume else 0.0046, 0.5, 0.2))


## Hauteur sous laquelle chaque arbre est à l'ombre de ceux qui le séparent du soleil (au plus 70 m). Les arbres sont rangés
## par leur écart à l'axe du soleil : chacun n'est comparé qu'à ses voisins de couloir.
func _shade(sd: Vector3) -> void:
	var h := Vector2(sd.x, sd.z)
	var u := h.normalized() if h.length() > 0.001 else Vector2.RIGHT
	var tn := sd.y / maxf(h.length(), 0.001)
	var q: Array = []
	for i in _l.size():
		var a: Array = _l[i]
		q.append([a[0] * u.y - a[2] * u.x, a[0] * u.x + a[2] * u.y, i])
	q.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var top := PackedFloat32Array()
	top.resize(_l.size())
	top.fill(-9.0)
	for i in q.size():
		for j in range(i + 1, q.size()):
			var dp: float = q[j][0] - q[i][0]
			if dp > 5.2:
				break
			# b est du côté du soleil.
			var fwd: bool = q[j][1] > q[i][1]
			var ia: int = q[i][2] if fwd else q[j][2]
			var b: Array = _l[q[j][2] if fwd else q[i][2]]
			var dl := absf(q[j][1] - q[i][1])
			if dl < 1.5 or dl > 70.0:
				continue
			var con: bool = b[4] < 4
			var w: float = dp / (b[3] * (1.7 if con else 2.3))
			if w < 1.0:
				top[ia] = maxf(top[ia], b[1] + b[3] * (9.6 * (1.0 - w * 0.85) if con else 8.0 * (1.0 - w * w * 0.4)) - dl * tn)
	for i in _l.size():
		var a: Array = _l[i]
		_mm.set_instance_custom_data(i, Color(a[4], a[5], top[i], a[3]))
