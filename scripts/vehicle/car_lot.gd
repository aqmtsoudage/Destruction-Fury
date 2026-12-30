class_name CarLot
extends Node3D
## Pièces d'une voiture réunies : portage des lots du jeu web (docs/index.html, class Lot). Garnitures, chromes, feux et
## pièces détachables rigides en un seul dessin (car_lot.gdshader), panneaux et pièces peintes en un autre (car_paint),
## roues en quatre (MultiMesh), au lieu d'un dessin par morceau, sur les voitures neuves comme sur les épaves. Les pièces nées
## d'un choc (fils, poutre de pare-chocs) et les logements vides des phares forment deux autres lots, faits au calme.
##
## Chaque pièce garde son nœud, que les dégâts, les débris et le garage continuent de manipuler ; seul son dessin est
## masqué (RenderingServer.instance_set_visible). Le maillage commun reprend ses sommets tels quels, avec le rang de la
## pièce dans UV2.y ; matrice, pli, bosses et matière sont lus par le shader dans un tableau, une case par pièce. Rien
## n'est donc refait en cours de partie : une pièce qui bouge, s'éteint, disparaît ou revient ne change que sa case.
##
## Ombre : une pièce qui bouge ou pend projette la sienne (CarDamage._shadow_on). Un second dessin du même maillage, réservé
## à la passe d'ombre, ne montre que ces pièces-là ; il n'est actif que s'il y en a une.
##
## Une pièce se redessine elle-même dès que le lot ne sait plus la rendre : partie en débris, verre fêlé, matière ou maillage
## remplacés, mouvement permanent. En vue cockpit, toute la voiture se redessine (vitres découpées). Ce qui n'entre jamais
## dans un lot : caisse et caisson (grands, avec ombre), vitres, transparents, maillages à plusieurs surfaces.
##
## Surveillance : à chaque image, les pièces en mouvement ou qui viennent de changer (_act) et quelques autres à tour de rôle ;
## toutes à l'image d'un choc (poke), puis une seconde fois dans les images qui suivent.

const SWEEP := 4           # pièces vérifiées par image, à tour de rôle
const PASS := 4            # images pour les revoir toutes après un choc
const HOLD := 30           # images de suivi d'une pièce qui vient de se décrocher, avant son premier mouvement
const BUSY := 150          # changements de position sans pause avant qu'une pièce ne sorte du lot (2,5 s)
const STILL := 12          # vérifications sans mouvement pour la dire au repos
const LATE := 1.2          # calme après un choc avant de réunir les pièces qui en sont nées (s)
## Taille au-delà de laquelle une pièce née d'un choc reste seule : relire ses sommets sur la carte graphique coûterait plus.
const LATE_MAX := 1500

enum {PART, PAINT, SOCKET}
## Par sorte de lot : nom du tableau du shader, vecteurs par pièce, pièces au plus (tailles des tableaux : car_part.gdshaderinc,
## car_paint.gdshader, car_socket.gdshaderinc).
const KINDS := [["lq", 8, 64], ["lp", 5, 32], ["ls", 5, 24]]

## Coupe tout (bancs de comparaison) : aucune voiture n'a de lot.
static var enabled := true
# Maillages communs, partagés par les voitures identiques tant qu'une d'elles existe : {clé : WeakRef}.
static var _geo := {}


## Un dessin commun et son tableau de réglages.
class Lot:
	var kind := PART
	var par: String            # nom du tableau dans le shader
	var w := 8                 # vecteurs par pièce
	var node: MeshInstance3D
	var shade: MeshInstance3D  # le même, pour la passe d'ombre
	var mat: ShaderMaterial
	var q := PackedVector4Array()
	var dirty := false
	var p: Array[Piece] = []


class Piece:
	var mi: MeshInstance3D
	var mesh: Mesh
	var mat: Material
	var kind := PART
	var lot: Lot
	var slot := 0
	var on := false            # dessinée par le lot
	var masked := false        # dessin d'origine coupé
	var cast := false          # projette son ombre
	var xf := Transform3D()
	var moves := 0             # positions différentes vues de suite
	var still := 0             # vérifications sans mouvement
	var busy := false          # bouge sans arrêt : se dessine elle-même
	var act := false           # dans _act
	var keep := 0              # images à y rester sans bouger
	var gone := false          # détruite, ou passée à un autre lot


var car: Car
## Bancs : chaque pièce se dessine elle-même, comme en vue cockpit.
var solo := false
var _p: Array[Piece] = []
var _lots: Array[Lot] = []
var _late: Lot                      # pièces nées des chocs
var _sock: Lot                      # logements de phares vides
var _lt := 0.0                      # avant de les réunir (0 : rien à faire)
var _ds := false                    # ombres à revoir
var _act: Array[Piece] = []         # pièces vérifiées à chaque image
var _full := false                  # toutes à cette image
var _todo := 0                      # pièces à revoir sans attendre leur tour
var _i := 0
var _off := false
var _lamps := {}                    # matière lumineuse d'une pièce réunie → éclat envoyé (stops, gyrophares)
var _wheels: Array[MultiMeshInstance3D] = []
var _wn: Array[Node3D] = []         # moyeux, tournants ou non
var _wm: Array[Array] = []          # par lot de roues : [rang du moyeu, maillage, dessiné par le lot]
var _wb: Array[PackedFloat32Array] = []
var _wx: Array[Transform3D] = []
var _wdirty := true


## Réunit les pièces d'une voiture entièrement montée (peinture, équipements), au chargement.
static func attach(c: Car) -> void:
	if not enabled or c == null or c.model == null or c.damage == null or c.lot != null:
		return
	var l := CarLot.new()
	l.name = "Lot"
	l.car = c
	c.model.add_child(l)
	if l._build():
		c.lot = l
	else:
		l.queue_free()
	if Quality.mobile():
		CarWreck.ready_car(c)


## Lot et pièces se tiennent l'un l'autre : sans cette coupure, leurs maillages resteraient en mémoire après la voiture.
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		for p in _p:
			p.lot = null


## Un choc : la tôle a bougé, et les pièces avec elle.
func poke(late := LATE) -> void:
	_full = true
	_todo = _p.size()
	_wdirty = true
	if not _p.is_empty():
		_lt = late


## Rien à revoir ni à réunir : l'épave éteinte peut s'endormir (Car._doze).
func settled() -> bool:
	return _lt <= 0.0 and not _full


## Une pièce bouge sans arrêt et se dessine elle-même.
func restless() -> bool:
	return _p.any(func(p: Piece) -> bool: return p.busy and not p.gone)


## Dernière mise à jour avant le sommeil de l'épave : chaque pièce à sa place exacte, panneau pendant compris ; celles qui
## bougeaient sans arrêt reviennent dans leur lot.
func rest() -> void:
	if _lt > 0.0:
		_lt = 0.0
		_gather()                          # endormie avant la fin de l'attente (Car.REST_MAX)
	for p in _p:
		p.busy = false
		p.moves = 0
	_full = true
	_process(0.0)
	for p in _p:
		if p.on and not p.gone:
			_write_xf(p, p.xf)
	_wdirty = true
	_send()


## Pièce dessinée par un lot.
func holds(mi: MeshInstance3D) -> bool:
	return _p.any(func(p: Piece) -> bool: return p.mi == mi and not p.gone)


## Une pièce (ou un groupe) se décroche : elle est suivie à chaque image.
func wake(n: Node) -> void:
	for p in _p:
		if not p.gone and is_instance_valid(p.mi) and (p.mi == n or n.is_ancestor_of(p.mi)):
			_follow(p, HOLD)


func _follow(p: Piece, keep: int) -> void:
	p.keep = maxi(p.keep, keep)
	if not p.act:
		p.act = true
		_act.append(p)


## Revoit tout de suite toutes les pièces et les roues.
func refresh() -> void:
	for p in _p:
		_check(p)
	_wdirty = true
	_send()


func _build() -> bool:
	process_priority = 100              # après les dégâts : une pièce partie à cette image n'est pas dessinée deux fois
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_INHERIT
	# Les pièces encore cachées (fond de porte, compartiments) à la fin, s'il reste de la place.
	var shown: Array[Piece] = []
	var hidden: Array[Piece] = []
	for n in car.model.find_children("*", "MeshInstance3D", true, false):
		var p := _piece(n)
		if p:
			(shown if p.mi.is_visible_in_tree() else hidden).append(p)
	for k in [PART, PAINT]:
		var l: Array[Piece] = []
		for p in shown + hidden:
			if p.kind == k and l.size() < int(KINDS[k][2]):
				l.append(p)
		if l.size() < 2:
			continue
		var mat := car.damage.paint
		if k == PART:
			mat = _lot_mat(preload("res://shaders/car_lot.gdshader"))
			for p in l:
				# Un phare cassé garde ce maillage pour son logement : ses sommets restent à portée, sans les relire en partie.
				if p.mat is StandardMaterial3D and (p.mat as StandardMaterial3D).emission_enabled:
					_arrays(p.mesh, true)
		var lot := _make(k, mat)
		_fill(lot, l, true)
	_build_wheels()
	refresh()
	return not _p.is_empty() or not _wheels.is_empty()


## Pièce qu'un lot sait dessiner, ou null.
func _piece(n: Node) -> Piece:
	var mi := n as MeshInstance3D
	if mi == null or mi.is_queued_for_deletion() or mi.get_parent() == self:
		return null
	# La caisse et le caisson restent à part : grands, partagés par les voitures du même modèle, seuls à projeter leur ombre
	# sur une voiture neuve.
	if (mi.mesh == null or mi.mesh.get_surface_count() != 1 or String(mi.name).begins_with("def__paint") or String(mi.name).begins_with("def__cargo")
			or mi.material_overlay != null or mi.skin != null or mi.transparency > 0.0
			or (mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).surface_get_primitive_type(0) != Mesh.PRIMITIVE_TRIANGLES)):
		return null
	var m := mi.material_override if mi.material_override else mi.mesh.surface_get_material(0)
	var k := _kind(m)
	if k < 0:
		return null
	if k == PAINT:
		var tint: Variant = mi.get_instance_shader_parameter("tint")
		if tint != null and (tint.a if tint is Color else tint.w) > 0.0:
			return null
	var p := Piece.new()
	p.mi = mi
	p.mesh = mi.mesh
	p.mat = m
	p.kind = k
	return p


## Sorte de lot d'une matière, -1 si aucun ne sait la rendre.
func _kind(m: Material) -> int:
	if m == null:
		return -1
	if m == car.damage.paint:
		return PAINT
	if m is ShaderMaterial and (m as ShaderMaterial).shader == preload("res://shaders/car_socket.gdshader"):
		return SOCKET
	return -1 if _look(m).is_empty() else PART


## Réglages d'une matière pour le shader : [couleur et métal, émission et rugosité, options], vide si le lot ne sait pas
## la rendre.
static func _look(m: Material) -> Array[Vector4]:
	var none: Array[Vector4] = []
	if m == null or m.next_pass != null:
		return none
	var c: Color
	var e := Color(0, 0, 0)
	var en := 0.0
	var met: float
	var rg: float
	var occ: bool
	var tex: Texture2D
	var adds := 0.0
	var burns := 0.0
	var env := -1.0
	if m is StandardMaterial3D:
		var s := m as StandardMaterial3D
		if (s.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or s.cull_mode != BaseMaterial3D.CULL_BACK or s.normal_enabled
				or s.shading_mode != BaseMaterial3D.SHADING_MODE_PER_PIXEL or s.rim_enabled or s.clearcoat_enabled or s.uv1_triplanar
				or s.roughness_texture != null or s.metallic_texture != null or s.metallic_specular != 0.5 or s.no_depth_test
				or s.vertex_color_is_srgb or s.billboard_mode != BaseMaterial3D.BILLBOARD_DISABLED or s.uv1_scale != Vector3.ONE):
			return none
		c = s.albedo_color
		met = s.metallic
		rg = s.roughness
		occ = s.vertex_color_use_as_albedo
		tex = s.albedo_texture
		env = -2.0
		if s.emission_enabled:
			if s.emission_texture != tex or s.emission_operator != BaseMaterial3D.EMISSION_OP_ADD:
				return none
			e = s.emission
			en = s.emission_energy_multiplier
			if tex != null:
				# Feu : l'image s'ajoute à la couleur d'émission (EMISSION_OP_ADD), à la même énergie.
				adds = 2.0
				burns = en
	elif m is ShaderMaterial:
		var s := m as ShaderMaterial
		var f := s.shader.resource_path.get_file()
		if f == "car_part.gdshader":
			tex = s.get_shader_parameter("tex") if s.get_shader_parameter("tex_on") else null
			burns = 1.0
			if s.get_shader_parameter("snowy"):
				env = -1.25                # garniture extérieure : la neige s'y pose (Alaska)
			elif _num(s, "env_k", -1.0) == 0.0:
				env = -2.0                 # habitacle (CarDamage._part_mat, cab) : sans faux reflet de ciel
			en = _num(s, "emission_energy", 0.0)
			if en > 0.0:
				e = s.get_shader_parameter("emission")
		elif f == "car_metal.gdshader":
			if s.get_shader_parameter("use_tex") or s.get_shader_parameter("use_nrm") or _num(s, "disc", 0.0) > 0.0 or _num(s, "rusty", 0.0) > 0.0 or _num(s, "shade", 1.0) != 1.0:
				return none
			env = _num(s, "rmet", 0.9)
		else:
			return none
		var a: Variant = s.get_shader_parameter("albedo")
		if a == null:
			return none
		c = a
		met = _num(s, "metallic", 0.0)
		rg = _num(s, "roughness", 0.6)
		var oc: Variant = s.get_shader_parameter("occ")
		occ = f == "car_part.gdshader" if oc == null else bool(oc)
	else:
		return none
	var ti := 0.0
	if tex != null:
		var tn := tex.resource_path.get_file()
		if tn == "lamp_head.jpg":
			ti = 1.0 + adds
		elif tn == "lamp_tail.jpg":
			ti = 2.0 + adds
		else:
			return none
	# Un tableau de réglages n'est jamais converti : faire ici ce que le moteur fait des couleurs d'une matière (linéaires en
	# Forward+ et Mobile, telles quelles en Compatibilité).
	if RenderingServer.get_current_rendering_method() != "gl_compatibility":
		c = c.srgb_to_linear()
		e = e.srgb_to_linear()
	return [Vector4(c.r, c.g, c.b, met), Vector4(e.r * en, e.g * en, e.b * en, rg), Vector4(float(occ), ti, burns, env)]


static func _num(s: ShaderMaterial, k: String, d: float) -> float:
	var v: Variant = s.get_shader_parameter(k)
	return d if v == null else float(v)


func _lot_mat(sh: Shader) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = sh
	if sh == preload("res://shaders/car_lot.gdshader"):
		m.set_shader_parameter("tex", load(CarMats.TEX + "lamp_head.jpg"))
		m.set_shader_parameter("tex2", load(CarMats.TEX + "lamp_tail.jpg"))
		Reflections.give_env(m)
		car.damage.lot_mat(m)
	return m


## Lot vide : le dessin commun, et le même réservé à la passe d'ombre.
func _make(k: int, mat: ShaderMaterial) -> Lot:
	var l := Lot.new()
	l.kind = k
	l.par = KINDS[k][0]
	l.w = KINDS[k][1]
	l.mat = mat
	l.q.resize(int(KINDS[k][2]) * l.w)
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var sz := Vector3(float(t["W"]) + 1.0, float(t["ride"]) + float(t["H"]) + float(t["cabH"]) + 1.0, float(t["L"]) + 1.0)
	for i in 1 if k == SOCKET else 2:
		var mi := MeshInstance3D.new()
		mi.name = ["lot_pieces", "lot_peint", "lot_logements"][k] + ("_ombre" if i else "")
		mi.material_override = mat
		mi.custom_aabb = AABB(Vector3(-sz.x * 0.5, -0.3, -sz.z * 0.5), sz)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if i else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if i:
			mi.set_instance_shader_parameter("ombre", 1.0)
			mi.lod_bias = 0.25             # une ombre se contente plus tôt de la version de loin
			mi.visible = false
			l.shade = mi
		else:
			mi.visible = not _off
			l.node = mi
		add_child(mi)
	_lots.append(l)
	return l


## Met ces pièces, et elles seules, dans le lot. shared : maillage partagé par les voitures identiques.
func _fill(l: Lot, ps: Array[Piece], shared: bool) -> void:
	for p in l.p:
		if not ps.has(p):
			p.gone = true
			_unmask(p)
	l.q.fill(Vector4.ZERO)
	l.dirty = true
	var key := ""
	for i in ps.size():
		ps[i].slot = i
		key += "%d," % ps[i].mesh.get_instance_id()
	var mesh: ArrayMesh = null
	if shared:
		var ref: WeakRef = _geo.get(key)
		mesh = ref.get_ref() if ref else null
	if mesh == null:
		mesh = _join(ps, shared)
		if shared:
			for k: String in _geo.keys():
				if (_geo[k] as WeakRef).get_ref() == null:
					_geo.erase(k)
			_geo[key] = weakref(mesh)
	for mi: MeshInstance3D in [l.node, l.shade]:
		if mi:
			mi.mesh = mesh
			mi.layers = ps[0].mi.layers
			mi.gi_mode = ps[0].mi.gi_mode
	for p in ps:
		if p.lot == null:
			p.lot = l
			_p.append(p)
			for sg: Signal in [p.mi.visibility_changed, p.mi.tree_entered]:
				if sg.is_connected(_woken):
					sg.disconnect(_woken)      # logement : le même nœud était une pièce ordinaire
				sg.connect(_woken.bind(p))
		p.on = false                    # sa case est à remplir
		_write_look(p)
	l.p = ps
	_ds = true


## Sommets d'un maillage ; keep : gardés avec lui, pour ne pas les relire sur la carte graphique en partie.
static func _arrays(m: Mesh, keep := false) -> Array:
	if m.has_meta("lot"):
		return m.get_meta("lot")
	var a: Array = (m as PrimitiveMesh).get_mesh_arrays() if m is PrimitiveMesh else m.surface_get_arrays(0)
	if keep:
		m.set_meta("lot", a)
	return a


## Un seul maillage pour plusieurs pièces, avec sa version de loin (far).
static func _join(ps: Array[Piece], far: bool) -> ArrayMesh:
	var pos := PackedVector3Array()
	var nrm := PackedVector3Array()
	var col := PackedColorArray()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var ids := PackedInt32Array()
	for p in ps:
		var a := _arrays(p.mesh)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n := v.size()
		var o := pos.size()
		pos.append_array(v)
		nrm.append_array(a[Mesh.ARRAY_NORMAL])
		if a[Mesh.ARRAY_COLOR] != null:
			col.append_array(a[Mesh.ARRAY_COLOR])
		else:
			var w := PackedColorArray()
			w.resize(n)
			w.fill(Color.WHITE)
			col.append_array(w)
		var u := PackedVector2Array()
		if a[Mesh.ARRAY_TEX_UV] != null:
			u = a[Mesh.ARRAY_TEX_UV]
		else:
			u.resize(n)
		uv.append_array(u)
		var u2 := PackedVector2Array()
		u2.resize(n)
		u2.fill(Vector2(0.0, p.slot + 1.0))
		if a[Mesh.ARRAY_TEX_UV2] != null and p.kind == PART:
			var s: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
			for i in n:
				u2[i].x = s[i].x
		uv2.append_array(u2)
		if a[Mesh.ARRAY_INDEX] != null:
			var j: PackedInt32Array = (a[Mesh.ARRAY_INDEX] as PackedInt32Array).duplicate()   # partagé avec le maillage gardé
			for i in j.size():
				j[i] += o
			ids.append_array(j)
		else:
			for i in n:
				ids.append(o + i)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = ids
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], CarLod.levels(arr, uv2) if far else {})
	if not far and Quality.mobile():
		m.set_meta("epave", [arr])         # lot fait en cours de partie : gardé tel quel pour l'épave
	return m


# ================================================================ suivi

func _woken(p: Piece) -> void:
	# Changer de parent ou de visibilité rend son dessin au nœud.
	p.masked = false
	_follow(p, HOLD)


func _process(dt: float) -> void:
	var ck := solo or car.cockpit != null and car.cockpit.visible
	if ck != _off:
		_off = ck
		_switch()
	if _off:
		return
	if _lt > 0.0:
		_lt -= dt
		if _lt <= 0.0:
			_gather()
	for i in range(_act.size() - 1, -1, -1):
		var p := _act[i]
		_check(p)
		if p.moves == 0 or p.busy:
			p.keep -= 1
			if p.keep <= 0 or p.busy:
				p.keep = 0
				p.act = false
				_act.remove_at(i)
	var n := _p.size()
	if _full:
		_full = false
		for p in _p:
			if not p.act:
				_check(p)
	elif n > 0:
		var k := SWEEP if _todo <= 0 else maxi(SWEEP, ceili(n / float(PASS)))
		_todo -= k
		for j in k:
			_i = (_i + 1) % n
			if not _p[_i].act:
				_check(_p[_i])
	_send()


## Envoie aux dessins communs ce qui a changé.
func _send() -> void:
	for m: StandardMaterial3D in _lamps:
		if m.emission_energy_multiplier != _lamps[m]:
			_lamps[m] = m.emission_energy_multiplier
			for p in _p:
				if p.mat == m and not p.gone:
					_write_look(p)
	for l in _lots:
		if l.dirty:
			l.dirty = false
			l.mat.set_shader_parameter(l.par, l.q)
	if _ds:
		_ds = false
		_shadows()
	_wheels_upd()


## Vue cockpit : les pièces se dessinent elles-mêmes ; retour aux lots en sortant.
func _switch() -> void:
	for l in _lots:
		l.node.visible = not _off
	_shadows()
	for m in _wheels:
		m.visible = not _off
	if _off:
		for p in _p:
			_unmask(p)
		for l: Array in _wm:
			for e: Array in l:
				if is_instance_valid(e[1]):
					RenderingServer.instance_set_visible((e[1] as MeshInstance3D).get_instance(), (e[1] as MeshInstance3D).is_visible_in_tree())
	else:
		refresh()
	_wdirty = true


## Passe d'ombre : seulement s'il y a une pièce à y montrer.
func _shadows() -> void:
	for l in _lots:
		if l.shade:
			l.shade.visible = not _off and l.p.any(func(p: Piece) -> bool: return p.on and p.cast)


## Réunit au calme les pièces nées des chocs et les logements vides des phares. Seuls ces deux petits lots sont refaits.
func _gather() -> void:
	var known := {}
	for p in _p:
		if not p.gone and is_instance_valid(p.mi):
			known[p.mi] = p
	var add := {PART: [] as Array[Piece], SOCKET: [] as Array[Piece]}
	for n in car.model.find_children("*", "MeshInstance3D", true, false):
		var o: Piece = known.get(n)
		if o != null and (o.on or o.kind == SOCKET or o.mat == (n as MeshInstance3D).material_override) or not (n as MeshInstance3D).is_visible_in_tree():
			continue
		var p := _piece(n)
		if p == null or not add.has(p.kind) or (o != null and p.kind != SOCKET):
			continue
		if not p.mesh.has_meta("lot") and not p.mesh is PrimitiveMesh and (not p.mesh is ArrayMesh or (p.mesh as ArrayMesh).surface_get_array_len(0) > LATE_MAX):
			continue
		(add[p.kind] as Array[Piece]).append(p)
	for k: int in add:
		var l := _late if k == PART else _sock
		var ps: Array[Piece] = []
		if l:
			for p in l.p:
				if not p.gone and is_instance_valid(p.mi) and p.mi.mesh == p.mesh and not (p.busy and k == PART):
					ps.append(p)
		if (add[k] as Array).is_empty() or ps.size() + (add[k] as Array).size() < 2:
			continue
		for p: Piece in add[k]:
			if ps.size() < int(KINDS[k][2]):
				ps.append(p)
				if known.has(p.mi):
					(known[p.mi] as Piece).gone = true
				_arrays(p.mesh, true)
		if l == null:
			l = _make(k, _lot_mat(preload("res://shaders/car_lot.gdshader") if k == PART else preload("res://shaders/car_socket_lot.gdshader")))
			if k == PART:
				_late = l
				l.node.name = "lot_chocs"
				l.shade.name = "lot_chocs_ombre"
			else:
				_sock = l
		_fill(l, ps, false)
		for p in ps:
			_check(p)


func _check(p: Piece) -> void:
	if p.gone:
		return
	if not is_instance_valid(p.mi):
		p.gone = true
		p.on = false
		_ds = true
		_write_xf(p, Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), Vector3.ZERO))
		return
	var mi := p.mi
	var ok := mi.mesh == p.mesh and mi.material_overlay == null
	if ok and mi.material_override != p.mat and mi.material_override != null:
		ok = p.kind == PART and _kind(mi.material_override) == PART
		if ok:
			p.mat = mi.material_override
			_write_look(p)
	# Position dans le repère de la caisse, en remontant les parents ; une pièce tombée n'y mène plus.
	var xf := mi.transform
	if ok:
		var q := mi.get_parent()
		while q != car.model:
			if q is Node3D:
				xf = (q as Node3D).transform * xf
			elif q == null:
				ok = false
				break
			q = q.get_parent()
	if ok and (p.on or p.busy):
		if xf != p.xf:
			p.moves += 1
			p.still = 0
			p.busy = p.moves > BUSY
			if not p.busy:
				_follow(p, 1)
		elif p.moves > 0:
			p.still += 1
			if p.still > STILL:
				p.moves = 0
				p.busy = false
				_write_xf(p, xf)
	p.xf = xf
	if ok and not p.busy and mi.is_visible_in_tree():
		var cast := mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if not p.on or cast != p.cast:
			p.on = true
			p.cast = cast
			_write_xf(p, xf)
			_ds = true
		if p.moves > 0:
			_write_xf(p, _smooth(mi))
		if p.kind == PAINT:
			_write_fold(p, mi.get_instance_shader_parameter("lpos_off"), mi.get_instance_shader_parameter("dent_k"), mi.get_instance_shader_parameter("pfold"))
		elif p.kind == PART:
			var s := p.mat as ShaderMaterial
			if s and s.shader == preload("res://shaders/car_part.gdshader"):
				_write_fold(p, s.get_shader_parameter("lpos_off"), s.get_shader_parameter("dent_k"), s.get_shader_parameter("pfold"))
			else:
				_write_fold(p, null, 0.0, null)
		if not p.masked:
			p.masked = true
			RenderingServer.instance_set_visible(mi.get_instance(), false)
	else:
		if not p.busy or not ok:
			p.moves = 0                    # sortie du lot : plus rien à suivre
			p.busy = false
		if p.on:
			_ds = true
			p.on = false
			_write_xf(p, Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), Vector3.ZERO))
		_unmask(p)


## Rend son dessin à la pièce.
func _unmask(p: Piece) -> void:
	if p.masked and is_instance_valid(p.mi):
		RenderingServer.instance_set_visible(p.mi.get_instance(), p.mi.is_visible_in_tree())
	p.masked = false


## Pièce en mouvement : position lissée entre deux pas de physique, comme son nœud.
func _smooth(mi: MeshInstance3D) -> Transform3D:
	return car.model.get_global_transform_interpolated().affine_inverse() * mi.get_global_transform_interpolated()


func _write_xf(p: Piece, t: Transform3D) -> void:
	var b := t.basis
	var o := t.origin
	var l := p.lot
	var i := p.slot * l.w
	l.q[i] = Vector4(b.x.x, b.y.x, b.z.x, o.x)
	l.q[i + 1] = Vector4(b.x.y, b.y.y, b.z.y, o.y)
	l.q[i + 2] = Vector4(b.x.z, b.y.z, b.z.z, o.z)
	l.dirty = true


func _write_fold(p: Piece, off: Variant, dk: Variant, pf: Variant) -> void:
	var o: Vector3 = off if off != null else Vector3.ZERO
	var a := Vector4(o.x, o.y, o.z, (1.0 if dk == null else float(dk)) + (2.0 if p.cast else 0.0))
	var f: Vector4 = pf if pf != null else Vector4.ZERO
	var l := p.lot
	var i := p.slot * l.w + 3
	if l.q[i] != a or l.q[i + 1] != f:
		l.q[i] = a
		l.q[i + 1] = f
		l.dirty = true


## Matière de la pièce.
func _write_look(p: Piece) -> void:
	var l := p.lot
	var i := p.slot * l.w
	if p.kind == PART:
		var v := _look(p.mat)
		for k in 3:
			l.q[i + 5 + k] = v[k]
		var m := p.mat as StandardMaterial3D
		if m and m.emission_enabled:
			_lamps[m] = m.emission_energy_multiplier
	elif p.kind == SOCKET:
		var s := p.mat as ShaderMaterial
		var hs: Vector3 = s.get_shader_parameter("hs")
		l.q[i + 3] = Vector4(hs.x, hs.y, hs.z, s.get_shader_parameter("fz"))
		l.q[i + 4] = Vector4(s.get_shader_parameter("depth"), s.get_shader_parameter("seed"), float(bool(s.get_shader_parameter("rnd"))),
			float(s.get_shader_parameter("refl") != null))
	l.dirty = true


# ================================================================ roues

## Un MultiMesh pour les pneus (ombre comprise), un par autre maillage tournant (jantes, moyeux, disques).
func _build_wheels() -> void:
	var by := {}
	for w: Dictionary in car.wheels:
		for pivot: Node3D in w["nodes"]:
			# Ce qui tourne avec la roue, puis ce qui suit seulement le braquage (étrier, pointe Fury).
			for hub: Node3D in [pivot.get_child(0), pivot]:
				_wn.append(hub)
				for c in hub.get_children():
					var mi := c as MeshInstance3D
					if mi == null or mi.mesh == null or not mi.visible or mi.material_overlay != null:
						continue
					var k := "%d/%d" % [mi.mesh.get_instance_id(), mi.material_override.get_instance_id() if mi.material_override else 0]
					if not by.has(k):
						by[k] = []
					(by[k] as Array).append([_wn.size() - 1, mi])
	for k: String in by:
		var l: Array = by[k]
		if l.size() < 2:
			continue
		var m0: MeshInstance3D = l[0][1]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = m0.mesh
		mm.instance_count = l.size()
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "lot_roues_%d" % _wheels.size()
		mmi.multimesh = mm
		mmi.material_override = m0.material_override
		mmi.cast_shadow = m0.cast_shadow
		mmi.layers = m0.layers
		mmi.visibility_range_end = m0.visibility_range_end
		var r := car.rad + 0.5
		mmi.custom_aabb = AABB(Vector3(-r, -1.0, -r), Vector3(r * 2.0, 3.0, r * 2.0))
		car.add_child(mmi)
		# Les positions envoyées sont déjà lissées entre deux pas de physique : le moteur ne doit pas le refaire.
		RenderingServer.multimesh_set_physics_interpolated(mm.get_rid(), false)
		_wheels.append(mmi)
		_wm.append(l)
		var buf := PackedFloat32Array()
		buf.resize(l.size() * 12)
		_wb.append(buf)
		for e: Array in l:
			var mi: MeshInstance3D = e[1]
			mi.visibility_changed.connect(_wheel_woken)
			mi.tree_entered.connect(_wheel_woken)
	_wx.resize(_wn.size())
	_wdirty = true


func _wheel_woken() -> void:
	_wdirty = true


## Roues : elles tournent à chaque image ; leurs positions, lissées entre deux pas de physique, partent en un tableau.
func _wheels_upd() -> void:
	if _wheels.is_empty():
		return
	if _wdirty:
		# Pneu arraché ou à plat (écrasé), roue perdue : le nœud d'origine reprend son dessin, sa place dans le lot reste vide.
		_wdirty = false
		for l: Array in _wm:
			for e: Array in l:
				var ok: bool = is_instance_valid(e[1])
				if ok:
					var mi: MeshInstance3D = e[1]
					ok = mi.get_parent() == _wn[e[0]] and mi.is_visible_in_tree() and mi.scale.is_equal_approx(Vector3.ONE)
					RenderingServer.instance_set_visible(mi.get_instance(), mi.is_visible_in_tree() and not ok)
				if e.size() < 3:
					e.append(ok)
				else:
					e[2] = ok
	var inv := car.get_global_transform_interpolated().affine_inverse()
	for i in _wn.size():
		if is_instance_valid(_wn[i]) and _wn[i].is_visible_in_tree():
			_wx[i] = inv * _wn[i].get_global_transform_interpolated()
	for k in _wheels.size():
		var buf := _wb[k]
		var o := 0
		for e: Array in _wm[k]:
			if e[2] and is_instance_valid(e[1]):
				var t := _wx[e[0]] * (e[1] as MeshInstance3D).transform
				var b := t.basis
				buf[o] = b.x.x
				buf[o + 1] = b.y.x
				buf[o + 2] = b.z.x
				buf[o + 3] = t.origin.x
				buf[o + 4] = b.x.y
				buf[o + 5] = b.y.y
				buf[o + 6] = b.z.y
				buf[o + 7] = t.origin.y
				buf[o + 8] = b.x.z
				buf[o + 9] = b.y.z
				buf[o + 10] = b.z.z
				buf[o + 11] = t.origin.z
			else:
				for j in 12:
					buf[o + j] = 0.0
			o += 12
		_wheels[k].multimesh.buffer = buf
