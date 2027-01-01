class_name Roches
extends RefCounted
## Banque de roches : douze modèles réutilisables (assets/roches/, tools/blender/blend_roches.py, catalogue
## guides/roches.md) ; même règle que roches() dans docs/index.html. Rien n'est lu avant le premier appel.
## Exemple : add_child(Roches.poser(1, [Transform3D(Basis(Vector3.UP, 0.6), Vector3(4, 0, 2))], {"dq": 0.4, "pied": 0.9}))

const DIR := "res://assets/roches/"

static var _geo: Dictionary = {}               # modèle -> [Mesh Low, Standard, High, xHigh]
static var _tex: Dictionary = {}


static func famille(n: int) -> String:
	return "gres" if n < 5 else ("claire" if n < 9 else "commune")


## Niveau affiché : celui du réglage, Standard au plus sur téléphone.
static func niveau(q: int = -1) -> int:
	return mini(Quality.level() if q < 0 else q, 1 if Quality._phone() or Phone.app() else 3)


static func maillage(n: int, q: int = -1) -> Mesh:
	if not _geo.has(n):
		var l: Array = [null, null, null, null]
		var s: Node = (load(DIR + "roche_%02d.glb" % n) as PackedScene).instantiate()
		for m: Node in s.find_children("n?", "MeshInstance3D", true, false):
			l[int(String(m.name).substr(1))] = (m as MeshInstance3D).mesh
		s.free()
		_geo[n] = l
	return _geo[n][niveau(q)]


static func _image(nom: String) -> Texture2D:
	if not _tex.has(nom):
		var im: Image = (load(DIR + nom + ".webp") as Texture2D).get_image()
		if im.is_compressed():
			im.decompress()
		if not im.has_mipmaps():
			im.generate_mipmaps()
		_tex[nom] = ImageTexture.create_from_image(im)
	return _tex[nom]


## Matière d'une famille. o (facultatif) : depot (Vector3 linéaire : sable, neige, mousse), dq sa quantité sur les replats
## (0 à 1), pied (0 à 1, même dépôt au ras du sol), hum (0 à 1, pied mouillé), teinte (Vector3).
static func matiere(fam: String, q: int = -1, o: Dictionary = {}) -> ShaderMaterial:
	var hq := niveau(q) >= 2
	var z := "2k" if hq else "1k"
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/roche.gdshader")
	m.set_shader_parameter("tex_c", _image(fam + "_c" + z))
	m.set_shader_parameter("tex_n", _image(fam + "_n" + z))
	m.set_shader_parameter("grain", hq)
	if hq:
		m.set_shader_parameter("tex_g", _image("grain"))
	for k: String in ["depot", "dq", "pied", "hum", "teinte"]:
		if o.has(k):
			m.set_shader_parameter(k, o[k])
	return m


## Pose le modèle n à chaque transformation (échelle uniforme), en un seul dessin.
static func poser(n: int, places: Array, o: Dictionary = {}, q: int = -1) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = maillage(n, q)
	mm.instance_count = places.size()
	for i in places.size():
		mm.set_instance_transform(i, places[i])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = matiere(famille(n), q, o)
	return mi
