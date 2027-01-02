class_name Batiments
extends RefCounted
## Banque de bâtiments : trente modèles réutilisables (assets/batiments/, tools/blender/blend_batiments.py, catalogue
## guides/batiments.md) ; même règle que batiments() dans docs/index.html. Rien n'est lu avant le premier appel.
## Banque d'usine (assets/industrie/, guides/industrie.md) : même mécanique, Batiments.industrie("conteneur", …).
## Exemple : add_child(Batiments.poser("maison1", [[Transform3D(Basis(Vector3.UP, 0.6), Vector3(4, 0, 2)), {"usure": 0.8}]], {"dq": 0.4}))


static var nuit := -1.0                        ## 0 jour, 1 nuit ; -1 : suit Weather.night
static var ciel := Vector3(0.45, 0.55, 0.72)   ## reflet du ciel dans les vitres (linéaire)
static var horloge := -1.0                     ## essais : instant figé des panaches, en secondes ; -1 : horloge du jeu
static var _cat: Dictionary = {}               # banque -> catalogue
static var _geo: Dictionary = {}               # modèle -> {g0…g3, m0…m3, l}
static var _tex: Dictionary = {}


static func dossier(banque: String) -> String:
	return "res://assets/" + banque + "/"


static func catalogue(banque: String = "batiments") -> Dictionary:
	if not _cat.has(banque):
		_cat[banque] = JSON.parse_string(FileAccess.get_file_as_string(dossier(banque) + banque + ".json"))
	return _cat[banque]


## Niveau affiché : celui du réglage, Standard au plus sur téléphone.
static func niveau(q: int = -1) -> int:
	return mini(Quality.level() if q < 0 else q, 1 if Quality._phone() or Phone.app() else 3)


## Maillages d'un modèle, en mètres, sans les niveaux automatiques de Godot (la banque a les siens).
static func maillages(id: String, banque: String = "batiments") -> Dictionary:
	if not _geo.has(banque + id):
		var r: Dictionary = {}
		var s: Node = (load(dossier(banque) + id + ".glb") as PackedScene).instantiate()
		for n: Node in s.find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			var a: Array = mi.mesh.surface_get_arrays(0)
			var k := mi.transform.basis.get_scale().x
			var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			for i in p.size():
				p[i] *= k
			a[Mesh.ARRAY_VERTEX] = p
			a[Mesh.ARRAY_TANGENT] = null
			var m := ArrayMesh.new()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			r[String(mi.name)] = m
		s.free()
		_geo[banque + id] = r
	return _geo[banque + id]


static func _image(nom: String, banque: String = "batiments") -> Texture2D:
	nom = dossier(banque) + nom
	if not _tex.has(nom):
		var im: Image = (load(nom + ".webp") as Texture2D).get_image()
		if im.is_compressed():
			im.decompress()
		if not im.has_mipmaps():
			im.generate_mipmaps()
		_tex[nom] = ImageTexture.create_from_image(im)
	return _tex[nom]


## Shader d'un lot ; en Low et Standard, les deux côtés des faces sont dessinés (modèles sans dos de muret ni dessous de dalle).
## usine : métal, rouille, quatrième matière et teinte secondaire, compilés pour la seule banque d'usine.
static func _shader(nom: String, deux: bool, usine: bool = false, plein: bool = false) -> Shader:
	var sh: Shader = load("res://shaders/" + nom + ".gdshader")
	if not deux and not usine:
		return sh
	var k := "%s_%s%s%s" % [nom, deux, usine, plein]
	if not _tex.has(k):
		var s := Shader.new()
		s.code = sh.code.replace("cull_back", "cull_disabled") if deux else sh.code
		if usine:
			s.code = s.code.replace("#define LOT", "#define USINE\n#define LOT")
		if plein:
			s.code = s.code.replace("depth_draw_never", "depth_draw_always")
		_tex[k] = s
	return _tex[k]


static func _v3(a: Variant) -> Vector3:
	if a is Vector3:
		return a
	return Vector3(a.r, a.g, a.b) if a is Color else Vector3(a[0], a[1], a[2])


## Graine d'une copie sans graine donnée : tirée de sa place en millimètres entiers (Godot les garde en simple précision), comme bat01 dans le jeu web.
static func hasard(x: float) -> float:
	x = sin(fmod(roundf(x * 100.0), 1.0e6) * 0.0129898) * 43758.5453
	return roundf((x - floorf(x)) * 1000.0) / 1000.0


## Pose toutes les copies du modèle id. places : Transform3D (échelle uniforme), ou [Transform3D, {réglages}].
## Réglages, par copie ou pour toutes (o) : mur et volets (Vector3 linéaires), usure (0 à 1), dq et pied (0 à 1 : neige ou
## sable sur le toit, au pied), allume (0 à 1 : part des fenêtres éclairées la nuit), graine (0 à 1).
## fumee (true ou false) : panache des modèles qui en ont un au catalogue ; sans rien dire, selon le catalogue (auto).
## o seul : fumee ({r, h, c, a, derive, duree}) : panache réglé ; vent (Vector2) : sa direction ;
## depot (Vector3 linéaire), couleur du dépôt ; banque (« batiments » ou « industrie ») ; loin (true : version de loin
## seule, sans textures de près) ; ombre (false : sans ombre portée) ; sobre (images 1K au plus,
## pour un bâtiment qu'on n'approche pas à moins de 20 m).
static func poser(id: String, places: Array, o: Dictionary = {}, q: int = -1) -> Node3D:
	var n := Copies.new()
	n.name = "Batiments_" + id
	n.preparer(id, places, o, niveau(q))
	return n


## Banque d'usine : même appel ; mur : teinte principale, volets : teinte secondaire.
static func industrie(id: String, places: Array, o: Dictionary = {}, q: int = -1) -> Node3D:
	var r := o.duplicate()
	r["banque"] = "industrie"
	return poser(id, places, r, q)


## Copies d'un modèle : trois dessins au plus (murs et toit, menuiseries, version de loin), triés par champ et distance ;
## l'ombre portée est un quatrième maillage, jamais dessiné à l'écran.
class Copies extends Node3D:
	var loin := 0.0                            ## distance du passage à la boîte de loin
	var _bande := 3.0
	var _que_loin := false                     # option loin : ni modèle détaillé ni textures de près
	var _l: Array = []                         # {t: Transform3D, c: centre, r: rayon}
	var _mi: Array[MultiMeshInstance3D] = []
	var _cle := "-"
	var _nuit := -1.0
	var _ciel := Vector3.ZERO

	func preparer(id: String, places: Array, o: Dictionary, q: int) -> void:
		var bq: String = o.get("banque", "batiments")
		var usine := bq == "industrie"
		var cat := Batiments.catalogue(bq)
		var d: Dictionary = cat[bq][id]
		var mats: Dictionary = cat["matieres"]
		var f: Array = d["mat"]
		var tel := Quality._phone() or Phone.app()
		var h: float = d["h"]
		_que_loin = o.get("loin", false)
		loin = d["dist"][q] if d.has("dist") else (3.0 + 0.9 * h) * [3.2, 4.2, 5.6, 7.0][q]
		_bande = 0.0 if tel else 3.0
		var im := Image.create(maxi(places.size() * 3, 1), 1, false, Image.FORMAT_RGBAF)
		var boite := AABB()
		for i in places.size():
			var t: Transform3D = places[i][0] if places[i] is Array else places[i]
			var r: Dictionary = o.duplicate()
			if places[i] is Array and places[i].size() > 1:
				r.merge(places[i][1], true)
			var m := Batiments._v3(r.get("mur", d["mur"]))
			var v := Batiments._v3(r.get("volets", d["volets"]))
			var g: float = r.get("graine", Batiments.hasard(roundf(t.origin.x * 1000.0) * 0.37 + roundf(t.origin.z * 1000.0) * 0.73 + i * 110.0))
			im.set_pixel(i * 3, 0, Color(m.x, m.y, m.z, r.get("usure", d["usure"])))
			im.set_pixel(i * 3 + 1, 0, Color(v.x, v.y, v.z, r.get("allume", 0.25)))
			im.set_pixel(i * 3 + 2, 0, Color(r.get("dq", 0.0), r.get("pied", 0.0), g, 0.0))
			var s := t.basis.get_scale().x
			var c := t.origin + Vector3(0, h * s / 2.0, 0)
			var ray := Vector3(d["dim"][0], h, d["dim"][2]).length() / 2.0 * s
			_l.append({"t": t, "c": c, "r": ray})
			var b := AABB(c - Vector3.ONE * ray, Vector3.ONE * ray * 2.0)
			boite = b if i == 0 else boite.merge(b)
		var copies := ImageTexture.create_from_image(im)
		var z := "2k" if q >= 2 and not o.get("sobre", false) else ("1k" if q >= 1 and Quality.value("tx") > 0 else "512")
		var geo := Batiments.maillages(id, bq)
		var treillis: bool = d.get("treillis", false)
		for lot in 3:
			if _que_loin and lot < 2:
				continue
			var m := ShaderMaterial.new()
			if lot == 2 and treillis:
				m.shader = Batiments._shader("batiment_treillis", false, true, d.get("plein", false))
			else:
				m.shader = Batiments._shader(["batiment", "batiment_menu", "batiment_loin"][lot], q < 2, usine)
			var p := {"copies": copies, "fondu": Vector2(loin, 1000.0 if tel else 0.2), "relief": q > 0, "hq": q > 1}
			if o.has("depot"):
				p["depot"] = Batiments._v3(o["depot"])
			if lot == 0:
				var a: Dictionary = mats[f[0]]
				var pi: Array = a["piece"] + [0, 0, 0, 0, 0]
				for k in f.size():
					var dos: String = mats[f[k]].get("dossier", bq)          # une matière peut venir de l'autre banque
					p[["a_c", "b_c", "t_c", "d_c"][k]] = Batiments._image(f[k] + "_c" + z, dos)
					if q > 0:
						p[["a_n", "b_n", "t_n", "d_n"][k]] = Batiments._image(f[k] + "_n" + z, dos)
				if usine:
					var v4 := func(cle: String) -> Vector4: return Vector4(mats[f[0]][cle], mats[f[1]][cle], mats[f[2]][cle], mats[f[3]][cle])
					p["metal"] = v4.call("metal")
					p["rouillable"] = v4.call("rouille")
					p["cote_d"] = 1.0 / mats[f[3]]["cote"]
				p["masque"] = Batiments._image(id + "_m" + ("1k" if q > 1 else "512"), bq)
				p["piece"] = Vector4(a["jeu"], pi[2], pi[3], pi[4])
				p["taille"] = Vector2(1.0 / pi[0] if pi[0] > 0 else 0.0, 1.0 / pi[1] if pi[1] > 0 else 0.0)
				p["cote"] = Vector3(1.0 / mats[f[0]]["cote"], 1.0 / mats[f[1]]["cote"], 1.0 / mats[f[2]]["cote"])
				p["pierre"] = Batiments._v3(d["pierre"])
				var s: Vector3 = Batiments._v3(d["sous"])
				p["sous"] = Vector4(s.x, s.y, s.z, a["ecaille"])
				p["mousse"] = Batiments._v3(d["mousse"])
				p["facade"] = float(a["facade"])
			elif lot == 1:
				p["a_c"] = Batiments._image("menu_c" + z, bq)
				p["a_n"] = Batiments._image("menu_n" + z, bq)
				p["pieces"] = cat["interieurs"].map(func(e: Array) -> Vector4: return Vector4(e[0], e[1], e[2], e[3]))
			else:
				p["a_c"] = Batiments._image(id + "_l", bq)
				if treillis:
					p["teinte0"] = Batiments._v3(d["mur"])
					p["teinte1"] = Batiments._v3(d["volets"])
			if usine and lot < 2:
				p["r_c"] = Batiments._image("rouille_c" + z, bq)
			for k: String in p:
				m.set_shader_parameter(k, p[k])
			_mi.append(_lot(geo[["g%d" % q, "m%d" % q, "l"][lot]], m, boite))
		if not o.get("ombre", true):
			_process(0.0)
			return
		var om := _lot(geo["g%d" % mini(q, 2)], null, boite)                # le maillage percé : en Standard les pignons ne le sont pas
		om.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		for i in _l.size():
			om.multimesh.set_instance_transform(i, _l[i]["t"])
		om.multimesh.visible_instance_count = -1
		om.visible = true
		if d.has("fumee"):
			var fu: Dictionary = d["fumee"].duplicate()
			if o.get("fumee") is Dictionary:
				fu.merge(o["fumee"], true)
			var bouches: Array[Transform3D] = []
			for i in places.size():
				var r: Variant = o.get("fumee")
				if places[i] is Array and places[i].size() > 1:
					r = places[i][1].get("fumee", r)
				if fu["auto"] if r == null else (r is Dictionary or r == true):
					bouches.append(_l[i]["t"])
			if not bouches.is_empty():
				_panache(fu, bouches, [9, 13][mini(q, 1)] if tel else [10, 18, 30, 42][q], o.get("vent", Vector2(0.94, -0.34)))
		_process(0.0)

	## Vapeur ou fumée : un seul dessin pour toutes les copies (shaders/batiment_panache.gdshader) ; même règle que batFum dans docs/index.html.
	func _panache(f: Dictionary, bouches: Array[Transform3D], n: int, vent: Vector2) -> void:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		var carre := QuadMesh.new()
		mm.mesh = carre
		mm.instance_count = n * bouches.size()
		var boite := AABB()
		var haut: float = f["h"]
		var gros: float = f["r"][1]
		for i in bouches.size():
			var t := bouches[i]
			var s := t.basis.get_scale().x
			var p := t.origin + Vector3(0, f["y"] * s, 0)
			for j in n:
				mm.set_instance_transform(i * n + j, Transform3D(Basis(), p))
				mm.set_instance_custom_data(i * n + j, Color(n - 1 - j, Batiments.hasard(i * 11 + 3.7), s, 0.0))
			var l: float = (haut * f["derive"] + gros * 2.0) * s
			var b := AABB(p - Vector3(l, gros * s, l), Vector3(l * 2.0, (haut * 1.1 + gros * 3.0) * s, l * 2.0))
			boite = b if i == 0 else boite.merge(b)
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/batiment_panache.gdshader")
		m.set_shader_parameter("bouffees", load("res://assets/arenas/volcan_puff.webp"))
		m.set_shader_parameter("couleur", Batiments._v3(f["c"]))
		m.set_shader_parameter("forme", Vector4(f["r"][0], gros, haut, haut * f["derive"]))
		m.set_shader_parameter("allure", Vector4(f["duree"], f["a"], vent.x, vent.y))
		m.set_shader_parameter("nombre", float(n))
		m.set_shader_parameter("temps", Batiments.horloge)
		var mi := MultiMeshInstance3D.new()
		mi.name = "Panache"
		mi.multimesh = mm
		mi.custom_aabb = boite
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

	func _lot(mesh: Mesh, m: Material, boite: AABB) -> MultiMeshInstance3D:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = m != null                  # blanc : sans couleur de copie, le rendu Compatibilité met COLOR à zéro
		mm.use_custom_data = m != null
		mm.mesh = mesh
		mm.instance_count = _l.size()
		mm.visible_instance_count = 0
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.custom_aabb = boite
		if m:
			mi.material_override = m
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
		return mi

	func _process(_d: float) -> void:
		var n := Batiments.nuit if Batiments.nuit >= 0.0 else float(Weather.night)
		if n != _nuit or Batiments.ciel != _ciel:
			_nuit = n
			_ciel = Batiments.ciel
			for mi in _mi:
				(mi.material_override as ShaderMaterial).set_shader_parameter("nuit", n)
				(mi.material_override as ShaderMaterial).set_shader_parameter("ciel", _ciel)
		var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
		if cam == null:
			return
		var pres: Array[int] = []
		var la: Array[int] = []
		var plans := cam.get_frustum()
		var g := global_transform
		var cle := ""
		for i in _l.size():
			var c: Vector3 = g * (_l[i]["c"] as Vector3)
			var r: float = _l[i]["r"]
			if plans.any(func(p: Plane) -> bool: return p.distance_to(c) > r):
				continue
			var d := cam.global_position.distance_to(g * (_l[i]["t"] as Transform3D).origin)
			if d < loin + _bande and not _que_loin:
				pres.append(i)
				cle += "%da" % i
			if _que_loin or d > loin - _bande:
				la.append(i)
				cle += "%db" % i
		if cle == _cle:
			return
		_cle = cle
		for k in _mi.size():
			var l := la if k == _mi.size() - 1 else pres
			var mm := _mi[k].multimesh
			for j in l.size():
				mm.set_instance_transform(j, _l[l[j]]["t"])
				mm.set_instance_color(j, Color.WHITE)
				mm.set_instance_custom_data(j, Color(l[j], 0, 0, 0))
			mm.visible_instance_count = l.size()
			_mi[k].visible = not l.is_empty()
