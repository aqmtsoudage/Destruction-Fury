class_name CarPilot
extends RefCounted
## Pilote : un seul modèle pour tous les véhicules (cockpit/pilote.glb, tools/blender/blend_pilote.py), peint aux couleurs de
## chacun. Portage du jeu web (docs/index.html : pilFor, pilSan, pilFit, pilGeo).
##
## Tenue : {"h": casque, "m": motif du casque (MOTIFS), "s": combinaison, "a": détails, liserés et motif}, couleurs de
## Shop.HELMETS. Vitres opaques : aucune géométrie, car_glass.gdshaderinc le dessine d'après tints(). Habitacle modélisé
## (CarDamage.sees_in) : il remplace le pilote simplifié du véhicule (matières suit, helmet, visière), retiré au chargement, à
## la place relevée sur lui ; deux pièces, tissu et casque, couleurs dans les sommets : autant de pièces et de matières qu'avant.

const SRC := "res://assets/vehicles/cockpit/pilote.glb"
const MOTIFS := ["Uni", "Bande", "Double bande", "Damier", "Bicolore", "Rayons"]
const BLACK := 0x1d1d1f
## Les modèles sont agrandis de 1,38 ; le pilote et ses relevés sont en mètres réels.
const SC := 1.38
## Matière de la combinaison de l'ancien pilote, quand ce n'est pas suit.
const SUIT := {"u8": "u8rouge"}
## Gants, bottes et harnais, puis visière (linéaire).
const DARK := [Color(0.017, 0.017, 0.018), Color(0.008, 0.009, 0.012)]


## Place du pilote d'un modèle, relevée sur l'ancien.
class Fit:
	var head := Vector3.ZERO      # centre du casque
	var tz := 0.0                 # recul du buste
	var hand := Vector3.ZERO      # écart des mains et des pieds (y, z) avec le pilote commun
	var foot := Vector2.ZERO
	var cut := {}                 # nœud de l'habitacle -> son maillage sans l'ancien pilote (null : plus rien)
	var geo := []                 # [tissu, casque] : positions, normales, rôle et motif et occlusion, indices (et tôle qui couvre, mur)


static var _fits := {}            # modèle et niveau -> Fit (null : modèle sans pilote)
static var _src := {}             # morceau -> tableaux de pilote.glb
static var _m: Array[StandardMaterial3D] = []


# ---------------------------------------------------------------- tenue

## Tenue tirée du nom : la même à chaque partie et chez tous les joueurs en ligne, dans les deux versions du jeu.
static func look_for(n: String) -> Dictionary:
	var k := 11
	for i in n.length():
		k = ((k ^ n.unicode_at(i)) * 0x01000193) & 0xffffffff
	k ^= k >> 13
	var h := _draw(k, [])
	var s := _draw(k >> 5, [BLACK])
	return {"h": h, "m": (k >> 10) % MOTIFS.size(), "s": s, "a": _draw(k >> 14, [h, s])}


static func _draw(k: int, no: Array) -> int:
	var l := Shop.HELMETS.filter(func(c: int) -> bool: return not no.has(c))
	return l[k % l.size()]


## Tenue enregistrée ou reçue par le réseau : seulement des couleurs et des motifs du jeu.
static func sane(x: Variant, n: String) -> Dictionary:
	var d := look_for(n)
	if not x is Dictionary:
		return d
	for k: String in ["h", "s", "a"]:
		var v: Variant = (x as Dictionary).get(k)
		if (v is int or v is float) and Shop.HELMETS.has(int(v)):
			d[k] = int(v)
	var m: Variant = (x as Dictionary).get("m")
	d["m"] = int(m) if (m is int or m is float) and int(m) >= 0 and int(m) < MOTIFS.size() else 0
	return d


## Tenue du joueur (écran « Pilote »).
static func mine() -> Dictionary:
	var p := SaveGame.profile()
	return sane({"h": p.get("helmet"), "m": p.get("motif"), "s": p.get("suit"), "a": p.get("accent")}, str(p.get("name", "")))


## Couleurs du pilote calculé derrière les vitres (car_glass.gdshaderinc, crew) : combinaison, casque et motif, détails ;
## un peu assombries, comme le reste de l'habitacle.
static func tints(l: Dictionary) -> PackedVector4Array:
	var out := PackedVector4Array()
	for k: String in ["s", "h", "a"]:
		var c := Shop.color(l[k]).srgb_to_linear()
		out.append(Vector4(c.r * 0.86 + 0.012, c.g * 0.86 + 0.012, c.b * 0.86 + 0.012, float(l["m"]) if k == "h" else 0.0))
	return out


# ---------------------------------------------------------------- habitacle modélisé

## Retire l'ancien pilote des morceaux de l'habitacle (ints, mis à jour) et renvoie la place du nouveau, null sans pilote.
static func strip(car: Car, ints: Array[MeshInstance3D]) -> Fit:
	var key := car.type_id + ("_xq" if Quality.xq() else "")
	if not _fits.has(key):
		_fits[key] = _fit(car.type_id, ints)
	var f: Fit = _fits[key]
	if f == null:
		return null
	for i in range(ints.size() - 1, -1, -1):
		var mi := ints[i]
		if not f.cut.has(String(mi.name)):
			continue
		var m: Mesh = f.cut[String(mi.name)]
		if m:
			mi.mesh = m
		else:
			ints.remove_at(i)
			mi.get_parent().remove_child(mi)
			mi.queue_free()
	return f


## Ajoute au modèle les deux pièces du pilote. Leur nom les range avec l'habitacle (Car._build_model).
## mur : peau d'une coque modelée (CarDamage.wall_uv) ; le pilote plie alors avec son habitacle et reste sous la tôle enfoncée.
static func add(car: Car, f: Fit, to: Node3D, mur := {}) -> void:
	for i in 2:
		var mi := MeshInstance3D.new()
		mi.name = "int__pilote__" + ["tissu", "casque"][i]
		mi.mesh = _mesh(f, i, car.pilot, mur)
		mi.material_override = _mat(i) if mur.is_empty() else car.damage._part_mat(_mat(i), false, false, true)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		to.add_child(mi)


static func _mat(i: int) -> StandardMaterial3D:
	if _m.is_empty():
		for r: float in [0.86, 0.2]:
			var m := StandardMaterial3D.new()
			m.vertex_color_use_as_albedo = true
			m.roughness = r
			_m.append(m)
	return _m[i]


static func _mesh(f: Fit, i: int, look: Dictionary, mur := {}) -> ArrayMesh:
	# Le rendu Compatibilité lit les couleurs de sommets en sRGB, les autres en linéaire.
	var srgb := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var c: Array[Color] = [Shop.color(look["s"]), Shop.color(look["a"]), Shop.color(look["h"]),
		(DARK[0] as Color).linear_to_srgb(), (DARK[1] as Color).linear_to_srgb()]
	if not srgb:
		for q in 5:
			c[q] = c[q].srgb_to_linear()
	var g: Array = f.geo[i]
	var ro: PackedInt32Array = g[2]
	var ao: PackedFloat32Array = g[3]
	var bit := 1 << int(look["m"])
	var col := PackedColorArray()
	col.resize(ro.size())
	for v in ro.size():
		var r := ro[v] & 7
		var k := c[1 if r == 2 and (ro[v] >> 3) & bit else r]
		col[v] = Color(k.r * ao[v], k.g * ao[v], k.b * ao[v])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = g[0]
	arr[Mesh.ARRAY_NORMAL] = g[1]
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_INDEX] = g[4]
	if not mur.is_empty():
		if g.size() < 6:
			g.append(CarDamage.wall_uv(g[0], mur))
		arr[Mesh.ARRAY_TEX_UV2] = g[5]
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## Morceaux de pilote.glb : nom -> tableaux. UV.x : rôle (0 combinaison, 1 détails, 2 casque, 3 gants et harnais, 4 visière) ;
## UV.y × 64 : motifs où ce sommet du casque prend la couleur des détails ; COLOR : occlusion, part du déplacement.
static func _parts() -> Dictionary:
	if _src.is_empty() and ResourceLoader.exists(SRC):
		var root := (load(SRC) as PackedScene).instantiate()
		for n in root.find_children("*", "MeshInstance3D", true, false):
			_src[String(n.name)] = (n as MeshInstance3D).mesh.surface_get_arrays(0)
		root.free()
	return _src


## Relevé, en mètres réels, sur l'ancien pilote. Dans la matière de la combinaison, ses morceaux ont tous plus de 10 cm et une
## épaisseur : aiguilles de compteur, boucles et surpiqûres restent.
static func _fit(id: String, ints: Array[MeshInstance3D]) -> Fit:
	if _parts().is_empty():
		return null
	var src := []                 # [nœud, matière, sommets, indices, tableaux]
	var hb := AABB()
	var found := false
	for mi in ints:
		var mat := String(mi.name).split("__")[2]
		var a := mi.mesh.surface_get_arrays(0)
		var p := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).duplicate()
		for i in p.size():
			p[i] = (mi.transform * p[i]) / SC
		if mat == "helmet":
			for v in p:
				hb = hb.expand(v) if found else AABB(v, Vector3.ZERO)
				found = true
		src.append([mi, mat, p, a[Mesh.ARRAY_INDEX], a])
	if not found:
		return null
	var f := Fit.new()
	f.head = hb.get_center()
	var body := PackedVector3Array()      # sommets de l'ancienne combinaison, depuis le casque
	var vol := 0.0
	for s: Array in src:
		var nm := String((s[0] as Node).name)
		if s[1] == "helmet":
			f.cut[nm] = null
			continue
		var p: PackedVector3Array = s[2]
		var ix: PackedInt32Array = s[3]
		for i in p.size():
			p[i] -= f.head
		var keep := PackedInt32Array()
		if s[1] == SUIT.get(id, "suit"):
			var at := {}
			var par := PackedInt32Array()
			var ids := PackedInt32Array()
			ids.resize(p.size())
			for i in p.size():
				var k := Vector3i((p[i] * 4096.0).round())
				if not at.has(k):
					at[k] = par.size()
					par.append(par.size())
				ids[i] = at[k]
			for t in range(0, ix.size(), 3):
				var a := _root(par, ids[ix[t]])
				par[_root(par, ids[ix[t + 1]])] = a
				par[_root(par, ids[ix[t + 2]])] = a
			var bx := {}
			for i in p.size():
				var r := _root(par, ids[i])
				bx[r] = (bx[r] as AABB).expand(p[i]) if bx.has(r) else AABB(p[i], Vector3.ZERO)
			var on := {}
			for r: int in bx:
				var b: AABB = bx[r]
				on[r] = b.get_longest_axis_size() > 0.1 and b.get_shortest_axis_size() > 0.03
				if on[r] and b.size.x > 0.3 and b.get_volume() > vol:
					vol = b.get_volume()
					f.tz = b.get_center().z + 0.04
			for t in range(0, ix.size(), 3):
				if not on[_root(par, ids[ix[t]])]:
					keep.append_array([ix[t], ix[t + 1], ix[t + 2]])
			for i in p.size():
				if on[_root(par, ids[i])]:
					body.append(p[i])
		else:
			# Visière : seule chose à moins de 18 cm du centre de la tête, devant elle.
			for t in range(0, ix.size(), 3):
				if not (_visor(p[ix[t]]) and _visor(p[ix[t + 1]]) and _visor(p[ix[t + 2]])):
					keep.append_array([ix[t], ix[t + 1], ix[t + 2]])
			if keep.size() == ix.size():
				continue
		f.cut[nm] = _with(s[4], keep) if not keep.is_empty() else null
	_limbs(f, body)
	_pose(f)
	return f


static func _visor(v: Vector3) -> bool:
	return v.z > 0.045 and v.y > -0.055 and v.length_squared() < 0.0342


static func _root(par: PackedInt32Array, a: int) -> int:
	while par[a] != a:
		a = par[a]
	return a


## Le même maillage, avec ces triangles seulement.
static func _with(a: Array, keep: PackedInt32Array) -> ArrayMesh:
	var arr := a.duplicate()
	arr[Mesh.ARRAY_INDEX] = keep
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## Mains : bout des bras de l'ancien pilote ; pieds : bas de ses jambes. Bornés : le pilote commun s'étire peu.
static func _limbs(f: Fit, body: PackedVector3Array) -> void:
	var zm := -9.0
	var yf := 9.0
	for v in body:
		yf = minf(yf, v.y)
		if v.y > -0.53 and v.z > 0.25 and absf(v.x) > 0.05:
			zm = maxf(zm, v.z)
	if zm > -9.0:
		var n := 0
		var y := 0.0
		for v in body:
			if v.y > -0.53 and v.z > maxf(0.25, zm - 0.05) and absf(v.x) > 0.05:
				y += v.y
				n += 1
		f.hand = Vector3(0.0, clampf(y / n + 0.3, -0.2, 0.15), clampf(zm - 0.394, -0.12, 0.3))
	if yf < 0.0:
		var z := -9.0
		for v in body:
			if v.y < yf + 0.1:
				z = maxf(z, v.z)
		f.foot = Vector2(clampf(yf + 0.99, -0.3, 0.4), clampf(z - 0.6, -0.12, 0.2))


## Pilote commun mis à cette place : chaque morceau va de son premier déplacement (part 0) au second (part 1).
static func _pose(f: Fit) -> void:
	var b := Vector3(0.0, 0.0, f.tz)
	var mv := {"tete": [Vector3.ZERO, Vector3.ZERO], "buste": [Vector3.ZERO, b], "bras": [b, f.hand],
		"jambes": [b, Vector3(0.0, f.foot.x, f.foot.y)]}
	for i in 2:
		var pos := PackedVector3Array()
		var nrm := PackedVector3Array()
		var ro := PackedInt32Array()
		var ao := PackedFloat32Array()
		var idx := PackedInt32Array()
		for n: String in mv:
			var a: Array = _parts()[n]
			var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var nn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
			var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
			var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
			var at := {}
			for v: int in a[Mesh.ARRAY_INDEX]:
				var r := roundi(uv[v].x)
				if (n == "tete" or r == 2 or r == 4) != (i == 1):
					continue
				if not at.has(v):
					at[v] = pos.size()
					pos.append((f.head + p[v] + (mv[n][0] as Vector3).lerp(mv[n][1], c[v].g)) * SC)
					nrm.append(nn[v])
					ro.append(r | (roundi(uv[v].y * 64.0) << 3))
					ao.append(c[v].r)
				idx.append(at[v])
		f.geo.append([pos, nrm, ro, ao, idx])
