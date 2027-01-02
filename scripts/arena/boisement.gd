class_name Boisement
extends Node3D
## Banque d'arbres et d'arbustes : dix modèles réutilisables (assets/boisement/, tools/blender/blend_boisement.py et
## post_boisement.py, catalogue guides/boisement.md) ; mêmes fichiers et même règle que boisement() dans docs/index.html.
## Rien n'est lu avant le premier appel. Exemple :
##   add_child(Boisement.poser(1, [[12.0, h, -8.0, 0.6, 1.0, 2, 1.0]], {"pied": 0.8}))
## Les .bin sont des .glb : sous ce nom, Godot ne les importe pas (il en ferait une copie par niveau et des versions réduites qui
## trouent les cartes). Arbustes : ils plient au passage des voitures (passer) et reviennent entiers par match_neuf().

const DIR := "res://assets/boisement/"

static var _geo: Dictionary = {}               # modèle -> {"e": extras, "v0n0"…: ArrayMesh}
static var _tex: Dictionary = {}
static var _fiches: Dictionary = {}

var portee := Vector2.ZERO                     # début et fin du passage à la carte de loin (m)
var lots: Array[Lot] = []
var plis: Array[Pli] = []
var _mats: Array[ShaderMaterial] = []
var _grille := {}                              # Vector2i (4 m) -> Array[Pli]
var _wind := -1.0
var _tick := 0


class Lot:
	var pres: MultiMeshInstance3D
	var loin: MultiMeshInstance3D
	var ombre: MultiMeshInstance3D
	var ombre_loin: MultiMeshInstance3D
	var c := Vector3.ZERO
	var r := 0.0


## Arbuste : pli courant a, pli visé b, sens (x, z), place dans son lot.
class Pli:
	var p := Vector3.ZERO
	var r := 0.0
	var a := 0.0
	var b := 0.0
	var d := Vector2.ZERO
	var t := 1.0
	var i := 0
	var mm: Array[MultiMesh] = []


static func telephone() -> bool:
	return Quality._phone() or Phone.app()


## Mesures de la banque (boisement.json) : r, h, dim, rc, rv et hv par variante.
static func fiche(n: int) -> Dictionary:
	if _fiches.is_empty():
		_fiches = (load(DIR + "boisement.json") as JSON).data
	return _fiches[str(n)]


## Troncs d'une liste de places, pour les collisions : [x, y, z, rayon, hauteur] (convention ROCKS des plans). Arbuste : aucun.
static func troncs(n: int, places: Array) -> Array:
	var f := fiche(n)
	var out := []
	if f["famille"] == "arbre":
		for p: Array in places:
			var v := _n(p, 5, 0.0) as int % (f["rv"] as Array).size()
			out.append([p[0], p[1], p[2], float(f["rv"][v]) * _n(p, 4, 1.0), float(f["hv"][v]) * _n(p, 4, 1.0)])
	return out


## Corps fixe des troncs d'une liste de places : seul le tronc arrête une voiture, les branches n'ont pas de collision.
static func collision(n: int, places: Array) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = "Troncs"
	for t: Array in troncs(n, places):
		var shp := CylinderShape3D.new()
		shp.radius = t[3]
		shp.height = float(t[4]) + 1.0
		var cs := CollisionShape3D.new()
		cs.shape = shp
		cs.position = Vector3(t[0], float(t[1]) + shp.height * 0.5 - 1.0, t[2])
		body.add_child(cs)
	return body


static func _n(p: Array, i: int, d: float) -> float:
	return float(p[i]) if p.size() > i else d


static func _lire(n: int) -> Dictionary:
	if _geo.has(n):
		return _geo[n]
	var b := FileAccess.get_file_as_bytes(DIR + "bois_%02d.bin" % n)
	var jl := b.decode_u32(12)
	var j: Dictionary = JSON.parse_string(b.slice(20, 20 + jl).get_string_from_utf8())
	var o := 28 + jl
	var e: Dictionary = j["scenes"][0]["extras"]
	var k := 1.0 / float(e["pas"])
	var out := {"e": e}
	var lus := {}                                # tampon de sommets (un par variante) -> [positions, normales, uv, couleurs]
	for nd: Dictionary in j["nodes"]:
		var pr: Dictionary = j["meshes"][nd["mesh"]]["primitives"][0]
		var at: Dictionary = pr["attributes"]
		var cle := int(at["POSITION"])
		if not lus.has(cle):
			var d := {}
			for a: String in at:
				var acc: Dictionary = j["accessors"][at[a]]
				d[a] = o + int(j["bufferViews"][acc["bufferView"]]["byteOffset"])
				d["n"] = int(acc["count"])
			var vp := PackedVector3Array()
			var vn := PackedVector3Array()
			var vt := PackedVector2Array()
			var vc := PackedColorArray()
			for i: int in d["n"]:
				var p: int = d["POSITION"] + i * 8
				vp.append(Vector3(b.decode_s16(p), b.decode_s16(p + 2), b.decode_s16(p + 4)) * k)
				p = d["NORMAL"] + i * 4
				vn.append(Vector3(b.decode_s8(p), b.decode_s8(p + 1), b.decode_s8(p + 2)).normalized())
				p = d["TEXCOORD_0"] + i * 4
				vt.append(Vector2(b.decode_u16(p), b.decode_u16(p + 2)) / 65535.0)
				p = d["COLOR_0"] + i * 4
				vc.append(Color8(b[p], b[p + 1], b[p + 2], b[p + 3]))
			lus[cle] = [vp, vn, vt, vc]
		# Chaque niveau ne garde que ses sommets ; triangles retournés (sens des faces de Godot).
		var l: Array = lus[cle]
		var acc2: Dictionary = j["accessors"][pr["indices"]]
		var i0 := o + int(j["bufferViews"][acc2["bufferView"]]["byteOffset"])
		var rang := {}
		var a2: Array = []
		a2.resize(Mesh.ARRAY_MAX)
		var P := PackedVector3Array()
		var N := PackedVector3Array()
		var U := PackedVector2Array()
		var C := PackedColorArray()
		var I := PackedInt32Array()
		for t: int in int(acc2["count"]) / 3:
			for s: int in [0, 2, 1]:
				var v := b.decode_u16(i0 + (t * 3 + s) * 2)
				if not rang.has(v):
					rang[v] = P.size()
					P.append(l[0][v])
					N.append(l[1][v])
					U.append(l[2][v])
					C.append(l[3][v])
				I.append(rang[v])
		a2[Mesh.ARRAY_VERTEX] = P
		a2[Mesh.ARRAY_NORMAL] = N
		a2[Mesh.ARRAY_TEX_UV] = U
		a2[Mesh.ARRAY_COLOR] = C
		a2[Mesh.ARRAY_INDEX] = I
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a2)
		out[String(nd["name"])] = m
	_geo[n] = out
	return out


static func _image(nom: String) -> Texture2D:
	if not _tex.has(nom):
		var im: Image = (load(DIR + nom + ".webp") as Texture2D).get_image()
		if im.is_compressed():
			im.decompress()
		if not im.has_mipmaps():
			im.generate_mipmaps()
		_tex[nom] = ImageTexture.create_from_image(im)
	return _tex[nom]


## Pose le modèle n. places : [x, y, z, cap, échelle (0,7 à 1,3), variante, teinte] par arbre, comme sur le web.
## o (facultatif) : depot (Vector3 linéaire : sable, neige), dq sa quantité sur les étages (0 à 1), pied au ras du sol,
## mousse sur l'écorce (0 à 1), teinte (Vector3). Téléphone : maillage Standard au plus, images fines dès High.
static func poser(n: int, places: Array, o: Dictionary = {}, q: int = -1) -> Boisement:
	var b := Boisement.new()
	b.name = "Boisement"
	var g := _lire(n)
	b._batir(g, _semis(g["e"], places, o) if (g["e"] as Dictionary).has("semis") else places, o, Quality.level() if q < 0 else q)
	return b


## Forêt des lointains (modèle 11) : chaque place devient un semis de pins, en carte de loin seule, sans ombre ni collision.
## o["sol"] (Callable (x, z) -> hauteur, facultatif) pose chaque pin sur le relief.
static func _semis(e: Dictionary, places: Array, o: Dictionary) -> Array:
	var out := []
	for p: Array in places:
		var l: Array = e["semis"][int(_n(p, 5, 0.0)) % (e["semis"] as Array).size()]
		var k := _n(p, 4, 1.0)
		for a: Array in l:
			var d := Vector2(a[0], a[1]).rotated(-_n(p, 3, 0.0)) * k
			var x := float(p[0]) + d.x
			var z := float(p[2]) + d.y
			out.append([x, float((o["sol"] as Callable).call(x, z)) if o.has("sol") else float(p[1]), z, a[2], float(a[3]) * k, a[4], float(a[5]) * _n(p, 6, 1.0)])
	return out


func _batir(g: Dictionary, places: Array, o: Dictionary, qi: int) -> void:
	var e: Dictionary = g["e"]
	var tel := telephone()
	var q := mini(qi, 1 if tel else 3)
	var arbre := int(e["arbre"]) == 1
	var h := float(e["h"])
	var d: float = clampf(h * 3.7, 17.0, 52.0) * [0.6, 0.75, 1.0, 1.25][q] * (0.8 if tel else 1.0)
	var foret := e.has("semis")
	portee = Vector2(0.01, 0.02) if foret else Vector2(d * 0.86, d * 1.08)
	var img := _image(("arbre" if arbre else "arbuste") + ("_512" if qi < 1 else "_1k" if qi < 2 else "_2k"))
	for k in 4:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/boisement.gdshader" if k < 2 else "res://shaders/boisement_ombre.gdshader")
		var pa := {"atlas": img, "haut": h, "vent": e["vent"], "arbre": arbre, "loin": k == 1 or k == 3}
		if k < 2:
			pa.merge({"ecorce": Vector4(e["ec"][0], e["ec"][1], e["ec"][2], e["ec"][3]), "fin": q > 1, "net": foret, "portee": portee, "revers": e["revers"],
				"creux": e["creux"], "gras": e["gras"], "trans": e["trans"], "luit": e["luit"], "clarte": Vector2(e["loin"][0], e["loin"][1]), "clarte_img": Vector4(e["cg"][0], e["cg"][1], e["cg"][2], e["cg"][3]),
				"quantite": Vector3(o.get("dq", 0.0), o.get("pied", 0.0), o.get("mousse", 0.0)), "depot": o.get("depot", Vector3(0.4, 0.3, 0.18)), "teinte": o.get("teinte", Vector3.ONE)})
		for c: String in pa:
			m.set_shader_parameter(c, pa[c])
		_mats.append(m)
	var nv: int = (e["hv"] as Array).size()
	var t := 256.0 if foret else 32.0 if arbre else 16.0
	var cases := {}
	for p: Array in places:
		var k := Vector3i(int(_n(p, 5, 0.0)) % nv, floori(float(p[0]) / t), floori(float(p[2]) / t))
		if not cases.has(k):
			cases[k] = []
		cases[k].append(p)
	for k: Vector3i in cases:
		_lot(g, k.x, cases[k], q, h, arbre, foret)


func _lot(g: Dictionary, v: int, l: Array, q: int, h: float, arbre: bool, foret: bool) -> void:
	var lo := Lot.new()
	var bb := AABB(Vector3(l[0][0], l[0][1], l[0][2]), Vector3.ZERO)
	var haut := 0.0
	var mms: Array[MultiMesh] = []
	for p: Array in l:
		bb = bb.expand(Vector3(p[0], p[1], p[2]))
		haut = maxf(haut, h * _n(p, 4, 1.0))
	lo.c = bb.get_center()
	lo.r = Vector2(bb.size.x, bb.size.z).length() * 0.5
	bb = bb.grow(haut * 0.62)
	bb.size.y += haut * 0.5
	for k: int in [1] if foret else [0, 1, 2, 3]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true                       # sans couleur par copie, Godot annule aussi celle des sommets
		mm.use_custom_data = true
		mm.mesh = g["v%dl" % v if k % 2 == 1 else "v%dn%d" % [v, q if k == 0 else 0]]
		mm.instance_count = l.size()
		mms.append(mm)
		var mi := MultiMeshInstance3D.new()
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		mi.multimesh = mm
		mi.material_override = _mats[k]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if k > 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.custom_aabb = bb
		add_child(mi)
		if k == 0:
			lo.pres = mi
		elif k == 1:
			lo.loin = mi
		elif k == 2:
			lo.ombre = mi
		else:
			lo.ombre_loin = mi
	for i in l.size():
		var p: Array = l[i]
		var s := _n(p, 4, 1.0)
		var x := Transform3D(Basis(Vector3.UP, _n(p, 3, 0.0)).scaled(Vector3.ONE * s), Vector3(p[0], p[1], p[2]))
		for mm in mms:
			mm.set_instance_transform(i, x)
			mm.set_instance_color(i, Color.WHITE)
			mm.set_instance_custom_data(i, Color(_n(p, 6, 1.0), 0.0, 0.0, 0.0))
		if not arbre:
			var b := Pli.new()
			b.p = x.origin
			b.r = h * s * 0.55
			b.t = _n(p, 6, 1.0)
			b.i = i
			b.mm = mms
			plis.append(b)
			var c := Vector2i(floori(b.p.x / 4.0), floori(b.p.z / 4.0))
			if not _grille.has(c):
				_grille[c] = []
			_grille[c].append(b)
	lots.append(lo)


# ---------------------------------------------------------------- arbustes

## Match suivant : les arbustes reviennent entiers.
func match_neuf() -> void:
	for b in plis:
		if b.b > 0.0:
			b.a = 0.0
			b.b = 0.0
			_ecrit(b)


func _ecrit(b: Pli) -> void:
	for mm in b.mm:
		mm.set_instance_custom_data(b.i, Color(b.t, b.d.x * b.a, b.d.y * b.a, 0.0))


## Plie les arbustes sous une caisse : centre p, avant f (à plat), vitesse v, demi-longueur hl, demi-largeur hw.
func passer(p: Vector3, f: Vector3, v: Vector3, hl: float, hw: float) -> void:
	var w := Vector2(v.x, v.z)
	if plis.is_empty() or w.length() < 0.3:
		return
	for gx in range(floori((p.x - 5.0) / 4.0), floori((p.x + 5.0) / 4.0) + 1):
		for gz in range(floori((p.z - 5.0) / 4.0), floori((p.z + 5.0) / 4.0) + 1):
			for b: Pli in _grille.get(Vector2i(gx, gz), []):
				var d := b.p - p
				if p.y - b.p.y > 1.5 or absf(d.x * f.z - d.z * f.x) > hw + b.r * 0.55 or absf(d.x * f.x + d.z * f.z) > hl + b.r * 0.55:
					continue
				if b.b <= 0.9:
					b.d = w.normalized()
				b.b = 1.25


func _physics_process(_dt: float) -> void:
	_tick += 1
	if plis.is_empty() or _tick % 3 != 0:
		return
	for c: Variant in _voitures():
		if is_instance_valid(c) and c is Car and (c as Car).sunk < 0:
			var v := c as Car
			var f := Vector3(v.global_basis.z.x, 0.0, v.global_basis.z.z).normalized()
			passer(v.global_position + f * (v.hf - v.hr) * 0.5, f, v.linear_velocity, (v.hf + v.hr) * 0.5, float(VehicleTypes.TYPES[v.type_id]["W"]) * 0.5)


## Partie en cours : le premier parent qui tient la liste des voitures.
func _partie(champ: String) -> Variant:
	var n := get_parent()
	while n:
		var v: Variant = n.get(champ)
		if v != null:
			return v
		n = n.get_parent()
	return null


func _voitures() -> Array:
	var l: Variant = _partie("cars")
	return l if l is Array else []


# ---------------------------------------------------------------- image

## Force du vent de la météo (les bancs d'essai la donnent eux-mêmes).
func souffle(v: float) -> void:
	_wind = v
	for m in _mats:
		m.set_shader_parameter("wind", v)


## Carrés de terrain : au-delà du passage la carte seule, en deçà le maillage seul, les deux pendant le fondu.
func trier(c: Vector3) -> void:
	for lo in lots:
		if lo.pres == null:
			continue                           # forêt des lointains
		var d := Vector2(lo.c.x - c.x, lo.c.z - c.z).length()
		var pres := d - lo.r < portee.y * 1.07
		lo.pres.visible = pres
		lo.ombre.visible = pres
		lo.ombre_loin.visible = not pres
		lo.loin.visible = not pres or Vector2(d + lo.r, absf(c.y - lo.c.y) + 12.0).length() > portee.x * 0.93


func _process(dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam:
		trier(cam.global_position)
	var k := minf(dt * 60.0, 3.0)
	for b in plis:
		if b.b > 0.9 or (b.b > 0.0 and absf(b.a - b.b) > 0.004):
			b.a = lerpf(b.a, b.b, 1.0 - pow(0.65 if b.b > 0.9 else 0.955, k))
			if b.b > 0.9 and b.a > 1.0:
				b.b = 0.62                         # se redresse à moitié
			_ecrit(b)
	var w: Variant = _partie("weather")
	if w is Weather:
		var v := 0.3 + float(w.get("c")) * 0.5 + float(w.get("r")) * 0.4
		if absf(v - _wind) > 0.01:
			souffle(v)
