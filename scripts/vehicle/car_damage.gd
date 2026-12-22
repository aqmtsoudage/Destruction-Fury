class_name CarDamage
extends Node
## Dégâts visuels d'une voiture. Repris du jeu web (Car.buildV / deform / expose / hurt / glass /
## emit dans reference/web/index.html), puis rendus plus réalistes :
## - la tôle se déforme dans la carte graphique (shaders/car_dent.gdshaderinc) : chaque choc ajoute
##   ou creuse une bosse nette (24 au plus, fusionnées au-delà), l'avant et l'arrière se tassent sur
##   les gros chocs (zone de déformation : capot plié en toit, ailes qui gonflent), le toit
##   s'écrase en tonneau, la caisse se vrille ; le processeur ne recalcule aucun sommet ;
## - peinture rayée, écaillée jusqu'à l'apprêt puis au métal nu, rouille légère, plis fins, suie
##   autour du moteur en feu (shaders/car_paint.gdshader) ;
## - capot, coffre, portes et ailes sont découpés dans la carrosserie : leurs jeux s'ouvrent, puis
##   ils pendent et battent (le capot se soulève avec la vitesse jusqu'à masquer le pare-brise),
##   puis tombent en laissant la tôle nue et enfoncée ;
## - pare-chocs (pendent d'un côté et raclent le sol), rétroviseurs (rabattus), échappement (traîne),
##   calandre, galerie... se détachent au-delà d'un seuil ; les pièces suivent les bosses ;
##   chaque pièce encaisse les chocs proches de son point d'impact (plus ou moins fragile) : un choc
##   assez violent l'arrache d'un coup, projetée dans le sens du choc avec étincelles et claquement,
##   un choc moyen la desserre ou la fait pendre (portes, ailes, capot, coffre, pare-chocs) ;
## - phares et feux, gauche et droite indépendants (dégâts locaux autour du point d'impact) :
##   verre fêlé, puis bloc qui pend, clignote et s'éteint, puis arraché (débris, éclats, ampoule
##   qui claque) en laissant un logement vide (shaders/car_socket.gdshader) ;
## - vitres : toile d'araignée autour de l'impact, puis trou (pare-brise) ou éclatement (verre
##   trempé), voir car_glass.gdshaderinc ;
## - pneus qui éclatent puis se déchirent (lambeaux), châssis tordu : la caisse se tient de
##   travers, les roues prennent du carrossage et du pincement ;
## - fumée puis feu moteur quand le moteur faiblit, et l'épave brûle après l'élimination.
##
## Repère : celui du véhicule (origine au sol, avant vers +Z, gauche vers +X).

const BODY_HIT_GAP := 0.18     # délai minimal entre deux chocs de carrosserie au sol (s)
const MAX_DENTS := 24
const MAX_PNL := 12
## Modèles dont les détails affleurent la tôle : panneau découpé posé au ras de la caisse
## et tôle cachée reculée de 12 mm ; sinon le panneau est 12 mm au-dessus (web : FLUSH).
const FLUSH := ["rd", "rv", "sp", "rc", "ht", "ml", "jp"]
## Phares : dégâts locaux (même échelle que zd) pour fêler, décrocher, arracher.
const L_CRACK := 9.0
const L_LOOSE := 24.0
const L_TORN := 42.0
## Pièces : un seul choc qui leur inflige au moins ce quotient de leur seuil les arrache d'un coup.
const RIP_K := 0.8
## Portée d'un choc sur une pièce (m) : pleins dégâts au contact de sa boîte, plus rien au-delà.
const REACH := 0.95
## Capot et coffre : au-delà de cette gravité (choc + dégâts déjà reçus), un choc peut les déverrouiller (ils s'ouvrent
## en grand, puis le vent les arrache) ou les plier en deux (voir _panel_roll).
const PANEL_EV_S := 17.0

var car: Car
var paint: ShaderMaterial
var glass_mat: ShaderMaterial
var brk := Vector4.ZERO            # état des vitres : avant, arrière, gauche, droite

var _t: Dictionary                 # VehicleTypes.TYPES[id]
var _m: Dictionary                 # VehicleTypes.meta(id)
var _mats: Array[ShaderMaterial] = []   # matériaux qui portent les déformations
var _moving_trim: Array[ShaderMaterial] = []
var _pmats := {}                   # matériaux des pièces fixes, par matériau d'origine
var _parts: Array[Dictionary] = []
var _loose: Array[Dictionary] = []
var _lights: Array[Dictionary] = []
var _lamps: Array[Dictionary] = []     # verres et clignotants du modèle, coupés par côté (_split_lamp)
var _sup := {}                     # ce qui tient aux ouvrants et aux pièces (_support), commun aux voitures du modèle
var _sup_tg: Array[Dictionary] = []   # cibles : ouvrants puis pièces rigides (bit i + 1)
var _sup_root: Node3D
var _sup_on := false
var _flick: Array[Dictionary] = []
var _drag: Array[Dictionary] = []  # pièces qui pendent et peuvent racler le sol
var _lim := Vector3.ONE            # demi-dimensions de la carrosserie (limite des déformations)
var _eng := Vector3.ZERO           # position du moteur (fumée et flammes)
var _engine: MeshInstance3D        # moteur modélisé sous le capot (caché tant que le capot est en place, voir EngineBay)
var _hid := {}                     # structure cachée du modèle (groupes hid de blend_cars.py) : clé -> maillage
var _top := 1.5                    # hauteur du toit
var _burn_pts := PackedVector3Array()
var _glass_broke := false
var _glass_all_t := -1.0           # vitres qui éclatent un peu après l'élimination
var _ef_t := -99.0                 # feu moteur après un gros choc de face, jusqu'à cette date
var _dead_t := -1.0
var _bh_t := -99.0
var _tear_t := -99.0               # dernier claquement de pièce arrachée (son)
var _last_n := Vector3.ZERO        # direction du dernier choc (vers l'intérieur, repère du véhicule)
var _last_dv := 0.0                # variation de vitesse de la voiture au dernier choc (m/s)
var _s_acc := 0.0
var _f_acc := 0.0
var _fb_acc := 0.0
var _sb_acc := 0.0
var _seed := 0.0
var _burn_g := 0.0                 # l'épave brûle (0 à 1) : lumière FLP
var _fire_on := false              # petites flammes sous le capot : lumière FPL (HQ)
var _hq := false

# Déformations (uniformes de car_dent.gdshaderinc).
var _dc := PackedVector4Array()    # centre, rayon
var _dv := PackedVector4Array()    # poussée, graine
var _crush := Vector4.ZERO         # recul avant, recul arrière, toit, vrille
var _crush_g := Vector4.ZERO
var _roof_front := 100.0  # hors caisse si le raccord n’est pas calibré
var _crush_h := Vector4.ZERO
var _roof_x := 0.0
var _bend := Vector4.ZERO          # châssis fléchi : creux au milieu, banane, nez qui pique, queue qui pique (m)
var _roof_max := 0.12
var _crush_max := Vector2(0.4, 0.4)
var _zv := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])   # dégâts d'aspect par zone (comme car.zd, mais sans ménager celui qui fonce)
var _pnl := PackedVector4Array()
var _gi := PackedVector4Array()
var _soot := 0.0
var _soot_sent := 0.0
var _dirty := false
var _chassis := Vector2.ZERO       # caisse de travers (tangage, roulis) due aux gros chocs
var _last_lp := Vector3.ZERO

var _g_clean := Vector4.ZERO
var rt := -1.0                     # haut du coffre (m), -1 si inconnu
var tail_mat: StandardMaterial3D        # feux arrière propres à la voiture (HQ : feux stop)
## Couleur du caisson des camions (cargo du jeu web, l. 2108).
var cargo_color := Color.hex(0xd2cab6ff)
const DMG_M := preload("res://assets/textures/damage/car_dmg_m.png")
const DMG_N := preload("res://assets/textures/damage/car_dmg_n.png")

## Données préparées une fois par modèle : caisse avec la tôle sous les panneaux marquée, panneaux,
## vitres avec la distance au cadre, points de feu, haut du coffre.
static var _cache := {}
static var _lens_info := {}
static var _engine_cache := {}      # maillage du moteur par modèle
static var _hid_cache := {}         # structure cachée par modèle : clé -> maillage fusionné (couleurs dans les sommets)
static var _hid_src_m: StandardMaterial3D
static var _sup_cache := {}         # support par modèle et niveau (_support)


## Prépare le modèle 3D (model) de la voiture : matériaux, maillages déformables, pièces.
func setup(p_car: Car, model: Node3D) -> void:
	car = p_car
	name = "Degats"
	_t = VehicleTypes.TYPES[car.type_id]
	_m = VehicleTypes.meta(car.type_id)
	_seed = randf() * 10.0
	_hq = Quality.hq()
	cargo_color = Color.hex(([0x5e5246ff, 0x4a4a42ff, 0x6b4a30ff] if car.fury else [0xd2cab6ff, 0x7d8a6aff, 0xe8e2d4ff, 0x8c2f22ff]).pick_random())
	var eng: Array = _m.get("eng", [0.0, float(_t["ride"]) + float(_t["H"]) * 0.6, float(_t["L"]) * 0.35])
	_eng = Vector3(eng[0], eng[1], eng[2])
	_dc.resize(MAX_DENTS)
	_dv.resize(MAX_DENTS)
	_pnl.resize(MAX_PNL)
	_gi.resize(4)
	var ql := Quality.level()

	paint = ShaderMaterial.new()
	paint.shader = preload("res://shaders/car_paint.gdshader")
	paint.set_shader_parameter("paint_color", car.paint_color)
	# Usure et dégâts de la tôle : masques et plis, sauf en Textures « Simples ».
	paint.set_shader_parameter("dmg_m", DMG_M)
	paint.set_shader_parameter("dmg_n", DMG_N)
	paint.set_shader_parameter("wear_on", Quality.value("tx") >= 1)
	paint.set_shader_parameter("dmg_q", mini(ql, 2))
	paint.set_shader_parameter("arch", Vector4(car.wx, car.wr, car.a, car.b))
	paint.set_shader_parameter("hq", Quality.hq())
	paint.set_shader_parameter("eng", _eng)
	if car.fury:
		paint.set_shader_parameter("primer", Color(0.42, 0.16, 0.1))
	if ql == 0:
		paint.set_shader_parameter("clearcoat_amount", 0.0)   # pas de vernis en Low (LQ)
	Reflections.give_env(paint)
	# Exposition de la peinture : la lumière du jeu (soleil 2,3) et le tonemap font virer les teintes
	# claires au crème sur le capot et le toit ; un peu moins de lumière rend la couleur de la voiture.
	paint.set_shader_parameter("expo", 0.95 if Weather.night else 0.86)
	_mats.append(paint)
	# Vitres : opaques, sauf en xHigh (jeu web : XQ). Teinte propre et rugosité (gClean).
	glass_mat = ShaderMaterial.new()
	glass_mat.shader = load("res://shaders/car_glass_xq.gdshader" if Quality.xq() else "res://shaders/car_glass.gdshader")
	_g_clean = Vector4(0.03, 0.032, 0.03, 0.36) if car.fury else Vector4(0.015, 0.02, 0.028, 0.24)
	glass_mat.set_shader_parameter("g", _g_clean)
	var zwr = _m.get("zWR")
	glass_mat.set_shader_parameter("win", Vector3(float(_m.get("zWF", float(_t["L"]) * 0.2)), float(zwr) if zwr != null else -99.0, 1.0 if zwr != null else 0.0))
	var l2: Array = _m.get("L2", [0.0, float(_t["ride"]), float(_t["ride"]) + float(_t["H"])])
	glass_mat.set_shader_parameter("l2", Vector2(l2[1], l2[2]))
	glass_mat.set_shader_parameter("hq", Quality.hq())
	Reflections.give_env(glass_mat)
	_mats.append(glass_mat)
	# Plis des bosses : fréquence et niveaux selon la finesse du maillage (BodyMesh.EDGE).
	var wr := Vector3(3.6 + 1.1 * ql, 1.0, 1.0 if ql >= 2 else 0.0)
	paint.set_shader_parameter("dent_wr", wr)
	glass_mat.set_shader_parameter("dent_wr", wr)

	var part_info: Dictionary = _m.get("parts", {})
	var groups := {}
	var body_mi: MeshInstance3D = null
	var glass_mi: MeshInstance3D = null
	var aabb := AABB()
	var first := true
	var lamp_mis: Array[MeshInstance3D] = []
	var stat_mis: Array[MeshInstance3D] = []
	var def_mis := {}
	for n in model.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var bits := String(mi.name).split("__")
		if bits.size() < 3:
			continue
		var k := bits[0]
		var key := bits[1]
		var mat := bits[2]
		# Matériaux du jeu web (vMat, l. 858 et buildV, l. 1655) à la place de ceux du modèle.
		if mat == "paint" or mat == "cargo":
			mi.material_override = paint
			if mat == "cargo":
				mi.set_instance_shader_parameter("tint", Color(cargo_color.srgb_to_linear(), 1.0))
		elif k == "def":
			mi.material_override = glass_mat if key == "glass" else _part_mat(CarMats.vtrim())
		elif k == "static":
			mi.material_override = _part_mat(CarMats.v_mat(mat, car.type_id))
			if mat == "glass":
				mi.material_override.set_meta("cockpit_fixed_glass", true)
		elif k != "light":
			mi.material_override = CarMats.shiny(CarMats.v_mat(mat, car.type_id))
		if k == "int":
			continue
		if k == "hid":
			if not _hid.has(key):
				_hid[key] = []
			(_hid[key] as Array).append(mi)
			continue
		if k == "def":
			mi.extra_cull_margin = 0.6
			def_mis[key] = mi
			if key == "paint":
				body_mi = mi
			elif key == "glass":
				glass_mi = mi
			var bb := mi.mesh.get_aabb()
			aabb = bb if first else aabb.merge(bb)
			first = false
		elif k == "static":
			mi.extra_cull_margin = 0.6
			if mat == "amber" or mat == "lgl":
				lamp_mis.append(mi)
			else:
				stat_mis.append(mi)
		elif k == "part":
			# Les morceaux d'une même pièce sont réunis sous un pivot placé au point d'accroche.
			if not groups.has(key):
				var piv := Node3D.new()
				piv.name = "piece_" + key
				piv.position = mi.position
				mi.get_parent().add_child(piv)
				groups[key] = piv
				var info: Dictionary = part_info.get(key, {})
				var p := {"m": piv, "z": int(info.get("z", 0)), "th": float(info.get("th", 40.0)),
					"r": float(info.get("r", 0.15)), "done": false, "key": key, "p0": piv.position, "bb": AABB()}
				if info.get("bump", 0):
					p["lo"] = {"th": 22.0, "k": "bump", "s": 1.0 if randf() < 0.5 else -1.0, "b": 0.22, "a": 0.08, "f": 9.0}
				_parts.append(p)
			var g: Node3D = groups[key]
			if mat == "paint":
				mi.set_instance_shader_parameter("lpos_off", g.position)
				mi.set_instance_shader_parameter("dent_k", 0.0)
			for p in _parts:
				if p["m"] == g:
					var mb := mi.mesh.get_aabb()
					p["bb"] = mb if (p["bb"] as AABB).size == Vector3.ZERO else (p["bb"] as AABB).merge(mb)
			mi.owner = null
			mi.reparent(g, false)
			mi.position = Vector3.ZERO
		elif k == "light":
			var front := mi.position.z > 0.0
			# Feux arrière : en qualité HQ, une copie par voiture pour les feux stop.
			if mat == "tail" and tail_mat == null and Quality.hq():
				tail_mat = CarMats.tail(true)
			mi.material_override = tail_mat if (mat == "tail" and tail_mat) else CarMats.v_mat(mat, car.type_id)
			_new_light(mi, front, false, mat == "tail")
	for lm in lamp_mis:
		_split_lamp(lm)
	_lim = aabb.size * 0.5
	_top = aabb.end.y
	if body_mi:
		var td := _type_data(body_mi, glass_mi)
		body_mi.mesh = td["body"]
		if glass_mi and td.has("glass"):
			glass_mi.mesh = td["glass"]
		rt = td["rt"]
		_burn_pts = td["burn"]
		for pd: Dictionary in td["panels"]:
			_add_panel(body_mi, pd)
		_setup_engine(body_mi, def_mis, stat_mis)
	_setup_hid()
	if body_mi:
		_support(body_mi, def_mis, stat_mis)
	if _burn_pts.is_empty():
		_burn_pts.append(Vector3(0.0, _top, 0.0))
	for p in _parts:
		_fit_part(p)
	_setup_crush()
	_push()


## Ajoute une pièce détachable (accessoires Fury et Nawak) : elle tombe quand les dégâts
## de la zone dépassent th. off est appelé au moment où elle se détache.
func add_part(node: Node3D, zone: int, th: float, r: float, off := Callable()) -> void:
	var p := {"m": node, "z": zone, "th": th, "r": r, "done": false, "key": "kit", "p0": node.position}
	if off.is_valid():
		p["off"] = off
	_fit_part(p)
	_parts.append(p)
	_sup_late(p)


## Boîte de la pièce au repos (repère du véhicule) et fragilité g : un choc n'atteint que les pièces
## proches de son point d'impact, et les rétroviseurs ou l'échappement cassent plus vite qu'une aile.
func _fit_part(p: Dictionary) -> void:
	if not p.has("box"):
		var p0: Vector3 = p["p0"]
		var bb: AABB = p.get("bb", AABB())
		if bb.size == Vector3.ZERO:
			var r := maxf(float(p["r"]), 0.1)
			p["box"] = AABB(p0 - Vector3.ONE * r, Vector3.ONE * r * 2.0)
		else:
			p["box"] = AABB(p0 + bb.position, bb.size)
	var g := 1.2
	if p.has("lo"):
		g = float({"bump": 1.0, "hood": 1.25, "trunk": 1.25, "door": 1.3, "fender": 1.3}.get(p["lo"]["k"], 1.2))
	else:
		var key: String = p["key"]
		if key.begins_with("mir"):
			g = 1.8
		elif key == "exh" or key == "ant":
			g = 1.5
	p["g"] = g


## Ajoute un phare (rampe de phares du garage) : il s'éteint avec ceux de son côté.
func add_light(mi: MeshInstance3D, front: bool) -> void:
	_new_light(mi, front, true, false)


## Phares et feux : [{mi, front, off, ...}]. mi reste valide (logement vide quand le bloc est arraché).
func lights() -> Array[Dictionary]:
	return _lights


## Décalage latéral (m) du faisceau des phares avant : vers le phare qui marche encore quand
## l'autre est éteint ou arraché (0 si tous marchent, ou tous sont éteints).
func head_x() -> float:
	var x := 0.0
	var n := 0
	var all := 0
	for l in _lights:
		if not l["front"] or l["bar"]:
			continue
		all += 1
		if not l["off"]:
			x += float((l["p0"] as Vector3).x)
			n += 1
	return x / n if (n > 0 and n < all) else 0.0


# ================================================================ préparation du modèle

## Matériau d'une pièce fixe qui suit les déformations (un par voiture et par matériau d'origine).
func _part_mat(src: Material) -> Material:
	var sm := src as StandardMaterial3D
	if sm == null or sm.albedo_texture != null:
		return src
	if _pmats.has(sm):
		return _pmats[sm]
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/car_part.gdshader")
	m.set_shader_parameter("albedo", Color(sm.albedo_color.r, sm.albedo_color.g, sm.albedo_color.b))
	m.set_shader_parameter("metallic", sm.metallic)
	m.set_shader_parameter("roughness", sm.roughness)
	m.set_shader_parameter("occ", sm.vertex_color_use_as_albedo)
	if sm.emission_enabled:
		m.set_shader_parameter("emission", sm.emission)
		m.set_shader_parameter("emission_energy", sm.emission_energy_multiplier)
	Reflections.give_env(m)
	_pmats[sm] = m
	_mats.append(m)
	return m


## Caisse et vitres du modèle, préparées une fois pour toutes les voitures du même modèle.
func _type_data(body_mi: MeshInstance3D, glass_mi: MeshInstance3D) -> Dictionary:
	var id: String = car.type_id
	# Un maillage par modèle et par niveau de matériaux : plus la qualité est haute, plus il est fin.
	var level := Quality.level()
	var ckey := "%s#%d" % [id, level]
	if _cache.has(ckey):
		return _cache[ckey]
	var td := {}
	var src := body_mi.mesh
	var arr := src.surface_get_arrays(0)
	var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var n := pos.size()
	var col: PackedColorArray = arr[Mesh.ARRAY_COLOR] if arr[Mesh.ARRAY_COLOR] != null else PackedColorArray()
	if col.size() != n:
		col.resize(n)
		col.fill(Color.WHITE)
	for i in n:
		var c := col[i]
		c.a = 1.0
		col[i] = c
	arr[Mesh.ARRAY_COLOR] = col
	# Haut du coffre mesuré (_rt du jeu web) : hauteur de l'aileron du garage.
	var r_t := -1.0
	var hl := float(_t["L"]) * 0.5
	for v in pos:
		if v.z < -hl + 0.75 and absf(v.x) < 0.45 and v.y > r_t:
			r_t = v.y
	td["rt"] = r_t
	# Points de la carrosserie d'où sortent les flammes de l'épave.
	var bp := PackedVector3Array()
	var ride: float = _t["ride"]
	for i in 40:
		var p := pos[(i * 7919 + 13) % n]
		if p.y > ride + 0.1:
			bp.append(p)
	td["burn"] = bp
	# Maillage plus fin : les bosses et les plis ne sont plus limités par la taille des triangles.
	arr = BodyMesh.refine(arr, BodyMesh.edge_for(level))
	pos = arr[Mesh.ARRAY_VERTEX]
	var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	col = arr[Mesh.ARRAY_COLOR]
	n = pos.size()
	# Panneaux découpés ; la tôle qu'ils couvrent est marquée dans l'alpha des sommets.
	var panels: Array[Dictionary] = []
	var tri_n := PackedInt32Array()
	tri_n.resize(n)
	for t in idx:
		tri_n[t] += 1
	var bd := {"pos": pos, "nrm": nrm, "idx": idx, "col": col, "tri_n": tri_n}
	_cut_panels(bd, panels)
	col = bd["col"]
	td["panels"] = panels
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_TANGENT] = null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	if src.surface_get_material(0):
		mesh.surface_set_material(0, src.surface_get_material(0))
	td["body"] = mesh
	# Vitres : distance au cadre (bords libres du maillage des vitres) dans le vert des sommets.
	if glass_mi:
		var ga := glass_mi.mesh.surface_get_arrays(0)
		var gp: PackedVector3Array = ga[Mesh.ARRAY_VERTEX]
		var gi: PackedInt32Array = ga[Mesh.ARRAY_INDEX]
		var gn := gp.size()
		var gc: PackedColorArray = ga[Mesh.ARRAY_COLOR] if ga[Mesh.ARRAY_COLOR] != null else PackedColorArray()
		if gc.size() != gn:
			gc.resize(gn)
			gc.fill(Color.WHITE)
		var ec := {}
		for t in range(0, gi.size(), 3):
			for e in 3:
				var a := gi[t + e]
				var b := gi[t + (e + 1) % 3]
				var key := Vector2i(mini(a, b), maxi(a, b))
				ec[key] = int(ec.get(key, 0)) + 1
		var bnd := PackedVector3Array()
		for key: Vector2i in ec:
			if ec[key] == 1:
				bnd.append(gp[key.x])
				bnd.append(gp[key.y])
				bnd.append((gp[key.x] + gp[key.y]) * 0.5)
		for i in gn:
			var dmin := 9.0
			var q := gp[i]
			for b in bnd:
				dmin = minf(dmin, q.distance_squared_to(b))
			var cg := gc[i]
			cg.g = clampf(sqrt(dmin) * 4.0, 0.0, 1.0)
			gc[i] = cg
		ga[Mesh.ARRAY_COLOR] = gc
		ga[Mesh.ARRAY_TANGENT] = null
		# Les vitres suivent les bosses de la caisse : même finesse (la distance au cadre est
		# interpolée dans les nouveaux sommets).
		ga = BodyMesh.refine(ga, maxf(0.08, BodyMesh.edge_for(level) * 1.4))
		var gm := ArrayMesh.new()
		gm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ga)
		if glass_mi.mesh.surface_get_material(0):
			gm.surface_set_material(0, glass_mi.mesh.surface_get_material(0))
		td["glass"] = gm
	_cache[ckey] = td
	return td


func _cut_panels(body: Dictionary, out: Array[Dictionary]) -> void:
	var W: float = _m["W"]
	var L: float = _m["L"]
	var belt: Array = _m.get("belt", [float(_t["ride"]) + float(_t["H"]), float(_t["ride"]) + float(_t["H"])])
	var bot: float = _m.get("bot", _t["ride"])
	var hz = _m.get("hz")
	var tz = _m.get("tz")
	if _m.get("hood") != null and hz != null:
		var z0: float = float(hz[0]) + 0.08
		var z1 := L * 0.5 - 0.16
		var yb: float = float(belt[1]) - 0.12
		var hy: Array = _m.get("hy", [W * 0.39, W * 0.39])      # demi-largeurs du capot (pare-brise, nez) : données du modèle si son arête est en biais
		_panel(body, out, func(c: Vector3, nm: Vector3) -> bool: return nm.y > 0.45 and c.z > z0 and c.z < z1 and absf(c.x) < lerpf(float(hy[0]), float(hy[1]), (c.z - z0) / (z1 - z0)) and c.y > yb,
			-1.0, 0.0, true,
			{"z": 0, "th": 96.0, "r": 0.5, "cover": true, "lo": {"th": 30.0, "k": "hood", "b": 0.3, "a": 0.2, "f": 8.0}},
			Vector3(0.0, -0.2, 0.0))
	# Moteur arrière sans coffre (l'autocar) : trappe moteur sur la face arrière, articulée en haut.
	var eng_a = _m.get("eng")
	if tz == null and _m.get("hood") == null and eng_a != null and float(eng_a[2]) < -1.0:
		var yb2: float = bot + 0.1
		var yt2: float = float(belt[0]) - 0.05
		_panel(body, out, func(c: Vector3, nm: Vector3) -> bool: return nm.z < -0.55 and c.z < -L * 0.5 + 0.3 and absf(c.x) < W * 0.39 and c.y > yb2 and c.y < yt2,
			-1.0, 0.0, true,
			{"z": 1, "th": 90.0, "r": 0.5, "cover": true, "lo": {"th": 30.0, "k": "trunk", "b": 0.36, "a": 0.24, "f": 7.0}},
			Vector3(0.0, 0.0, 0.2))
	if tz != null:
		var z0 := -L * 0.5 + 0.16
		var z1: float = float(tz[0]) - 0.06
		var yb: float = float(belt[0]) - 0.12
		_panel(body, out, func(c: Vector3, nm: Vector3) -> bool: return nm.y > 0.45 and c.z > z0 and c.z < z1 and absf(c.x) < W * 0.39 and c.y > yb,
			1.0, 0.0, true,
			{"z": 1, "th": 90.0, "r": 0.4, "lo": {"th": 30.0, "k": "trunk", "b": 0.36, "a": 0.24, "f": 7.0}},
			Vector3(0.0, -0.18, 0.0))
	# Portes : entre deux coutures de carrosserie (seams).
	var sm: Array = (_m.get("seams", []) as Array).duplicate()
	sm.sort()
	var sw: Array = _m.get("side", [])
	var doors: Array = []
	for i in sm.size() - 1:
		doors.append([float(sm[i]), float(sm[i + 1])])
	if sm.size() == 1:
		var s: float = sm[0]
		var found = null
		for r in sw:
			if float(r[0]) >= s - 0.08:
				found = r
				break
		if found != null:
			doors = [[s, minf(L * 0.5 - 0.3, float(found[1]) + 0.05)]]
		elif sw.size() > 0:
			doors = [[float(sw[sw.size() - 1][0]) - 0.05, s]]
	var b0: float = belt[0]
	var b1: float = belt[1]
	for dr in doors:
		var z0: float = dr[0]
		var z1: float = dr[1]
		for sd in [1.0, -1.0]:
			_panel(body, out, func(c: Vector3, nm: Vector3) -> bool: return nm.x * sd > 0.55 and c.z > z0 + 0.04 and c.z < z1 - 0.04 and c.y > bot + 0.12 and c.y < b0 - 0.02,
				1.0, sd, false,
				{"z": 2 if sd > 0.0 else 3, "th": 88.0, "r": 0.45, "lo": {"th": 38.0, "k": "door", "s": sd, "b": 0.45, "a": 0.35, "f": 6.0}},
				Vector3(-sd * 0.08, 0.0, 0.0))
	# Ailes avant : entre les portes et l'avant.
	if _m.get("hood") != null and doors.size() > 0:
		var zr := -INF
		for dr in doors:
			zr = maxf(zr, float(dr[1]))
		zr += 0.05
		var zf := L * 0.5 - 0.3
		if zf - zr > 0.4:
			for sd in [1.0, -1.0]:
				_panel(body, out, func(c: Vector3, nm: Vector3) -> bool: return nm.x * sd > 0.55 and c.z > zr and c.z < zf and c.y > bot + 0.12 and c.y < b1 - 0.02,
					-1.0, sd, false,
					{"z": 0, "z2": 2 if sd > 0.0 else 3, "th": 80.0, "r": 0.35, "lo": {"th": 34.0, "k": "fender", "s": sd, "b": 0.1, "a": 0.08, "f": 11.0}},
					Vector3(-sd * 0.05, 0.0, 0.0))


## Bords d'un panneau : z du bord (le plus en avant si f > 0), |x| maxi, y moyen, y maxi au bord.
func _ext(pa: PackedVector3Array, f: float) -> Dictionary:
	var zb := -1e9 if f > 0.0 else 1e9
	var x := 0.0
	var ys := 0.0
	for p in pa:
		if (f > 0.0 and p.z > zb) or (f < 0.0 and p.z < zb):
			zb = p.z
		x = maxf(x, absf(p.x))
		ys += p.y
	var yt := -9.0
	for p in pa:
		if absf(p.z - zb) < 0.06:
			yt = maxf(yt, p.y)
	return {"zb": zb, "x": x, "ym": ys / maxf(1.0, pa.size()), "yt": yt}


## Découpe les triangles de la caisse qui passent test(centre, normale) en un panneau à part,
## posé 12 mm au-dessus, qui tourne autour de sa charnière : sur le bord avant (hf > 0) ou arrière
## (hf < 0) du panneau, côté hx (0 = au milieu), en haut (top) ou à mi-hauteur. Les sommets de la
## caisse entièrement couverts par le panneau reçoivent son numéro (alpha) ; push = recul de
## cette tôle quand le panneau tombe.
func _panel(body: Dictionary, out: Array[Dictionary], test: Callable, hf: float, hx: float, top: bool, part: Dictionary, push: Vector3) -> void:
	if out.size() >= MAX_PNL:
		return
	var P: PackedVector3Array = body["pos"]
	var N: PackedVector3Array = body["nrm"]
	var I: PackedInt32Array = body["idx"]
	var C: PackedColorArray = body["col"]
	var tri_n: PackedInt32Array = body["tri_n"]
	var gap := 0.0 if car.type_id in FLUSH else 0.012
	var map := {}
	var cnt := {}
	var pos := PackedVector3Array()
	var nrm := PackedVector3Array()
	var col := PackedColorArray()
	var idx := PackedInt32Array()
	var tl := PackedInt32Array()       # triangles de la caisse sous le panneau (_support)
	for t in range(0, I.size(), 3):
		var a := I[t]
		var b := I[t + 1]
		var c := I[t + 2]
		if not test.call((P[a] + P[b] + P[c]) / 3.0, (N[a] + N[b] + N[c]) / 3.0):
			continue
		tl.append(t / 3)
		for v in [a, b, c]:
			cnt[v] = int(cnt.get(v, 0)) + 1
			var j: int = map.get(v, -1)
			if j < 0:
				j = pos.size()
				map[v] = j
				pos.append(P[v] + N[v] * gap)
				nrm.append(N[v])
				var cc := C[v]
				col.append(Color(cc.r, cc.g, cc.b, 1.0))
			idx.append(j)
	if idx.size() < 90:
		return
	var pid := out.size() + 1
	for v: int in cnt:
		if int(cnt[v]) >= tri_n[v]:
			var cv := C[v]
			cv.a = 1.0 - float(pid) / 16.0
			C[v] = cv
	body["col"] = C
	var e := _ext(pos, hf)
	var hg := Vector3(hx * float(e["x"]), e["yt"] if top else e["ym"], e["zb"])
	for i in pos.size():
		pos[i] -= hg
	var parr := []
	parr.resize(Mesh.ARRAY_MAX)
	parr[Mesh.ARRAY_VERTEX] = pos
	parr[Mesh.ARRAY_NORMAL] = nrm
	parr[Mesh.ARRAY_COLOR] = col
	parr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parr)
	out.append({"mesh": mesh, "hg": hg, "id": pid, "part": part, "push": push, "pt": tl})


## Moteur modélisé sous le capot (voitures et camions à capot : voir EngineBay), posé caché ; le capot qui s'ouvre,
## se plie ou part le dévoile (_reveal_engine). Les camions à cabine avancée n'ont pas de capot.
func _setup_engine(body_mi: MeshInstance3D, defs: Dictionary, stats: Array[MeshInstance3D]) -> void:
	var hood := {}
	for p in _parts:
		if p.get("cover", false):
			hood = p
	if hood.is_empty():
		return
	var id: String = car.type_id
	if not _engine_cache.has(id):
		var rear: bool = hood["lo"]["k"] == "trunk"
		_engine_cache[id] = EngineBay.build(hood["box"], _m, _t, rear, null if rear else _engine_shell(body_mi.get_parent(), hood["box"], defs, stats))
	var d: Dictionary = _engine_cache[id]
	_engine = MeshInstance3D.new()
	_engine.name = "moteur"
	_engine.mesh = d["mesh"]
	var ks: Array = d["mats"]
	for i in ks.size():
		_engine.set_surface_override_material(i, _part_mat(EngineBay.src_mat(ks[i])))
	_engine.extra_cull_margin = 0.6
	_engine.visible = false
	body_mi.get_parent().add_child(_engine)


## Enveloppe de l'avant pour le compartiment moteur : tôles, garnitures, verres, feux et pièces rigides, sans les ouvrants.
func _engine_shell(root: Node, hb: AABB, defs: Dictionary, stats: Array[MeshInstance3D]) -> EngineBay.Shell:
	var sh := EngineBay.Shell.new(hb.position.z, EngineBay.floor_y(_m), hb.end.y)
	var mis: Array = defs.values()
	mis.append_array(stats)
	for lm in _lamps:
		mis.append(lm["mi"])
	for l in _lights:
		mis.append(l["mi"])
	for p in _parts:
		if not p.has("pid"):
			mis.append_array((p["m"] as Node).find_children("*", "MeshInstance3D", true, false))
	for mi: MeshInstance3D in mis:
		var xf := _rel_xf(mi, root)
		if mi.mesh == null or (xf * mi.mesh.get_aabb()).end.z < hb.position.z - 0.12:
			continue      # pièce de l'arrière
		var mt := _mesh_tris(mi.mesh, xf)
		sh.add(mt[0], mt[1])
	sh.close()
	return sh


## Structure cachée exportée par blend_cars.py (groupes hid) : intérieurs de portes (dinL0, dinR1...), coffre vide (trunkin),
## passages de roue avant (archL, archR). Les morceaux d'une clé (un par matériau) sont fusionnés en un seul maillage,
## couleur dans les sommets : un appel de dessin par pièce, et seulement quand elle se voit.
## - intérieur de porte : suit sa porte, visible dès que le jeu s'ouvre ;
## - coffre vide : apparaît quand le couvercle s'ouvre ou part (la tôle dessous disparaît) ;
## - passage de roue : apparaît quand l'aile est arrachée (la tôle dessous disparaît).
func _setup_hid() -> void:
	if _hid.is_empty():
		return
	var id := car.type_id + ("_xq" if Quality.xq() else "")
	if not _hid_cache.has(id):
		_hid_cache[id] = _merge_hid()
	var merged: Dictionary = _hid_cache[id]
	var parent: Node = (_hid.values()[0] as Array)[0].get_parent()
	for key: String in _hid:
		for mi: MeshInstance3D in _hid[key]:
			mi.get_parent().remove_child(mi)
			mi.queue_free()
	_hid.clear()
	for key: String in merged:
		var mesh: ArrayMesh = merged[key]
		var bb := mesh.get_aabb()
		var c := bb.get_center()
		var mi := MeshInstance3D.new()
		mi.name = "cache_" + key
		mi.mesh = mesh
		mi.visible = false
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.extra_cull_margin = 0.3
		if key.begins_with("din"):
			# La porte du même côté dont la découpe contient le centre de l'intérieur.
			var door := {}
			for p in _parts:
				if p.has("pid") and p["lo"]["k"] == "door" and float(p["lo"]["s"]) * c.x > 0.0:
					var box: AABB = p["box"]
					if c.z > box.position.z - 0.1 and c.z < box.end.z + 0.1:
						door = p
			if door.is_empty():
				mi.free()
				continue
			# Même shader que les pièces fixes : sa position locale est celle du véhicule, il suit donc les bosses de la porte.
			mi.material_override = _part_mat(_hid_src())
			var g: Node3D = door["m"]
			g.add_child(mi)
			mi.position = -g.position
			door["din"] = mi
		else:
			mi.material_override = _part_mat(_hid_src())
			parent.add_child(mi)
			for p in _parts:
				if not p.has("pid"):
					continue
				var k: String = p["lo"]["k"]
				if (key == "trunkin" and k == "trunk" and not p.get("cover", false)) \
						or (key.begins_with("arch") and k == "fender" and float(p["lo"]["s"]) * c.x > 0.0):
					p["rev"] = mi


## Matériau source des structures cachées fixes (couleur des sommets = couleur et occlusion), commun à toutes les voitures.
static func _hid_src() -> StandardMaterial3D:
	if _hid_src_m == null:
		_hid_src_m = StandardMaterial3D.new()
		_hid_src_m.albedo_color = Color.WHITE
		_hid_src_m.vertex_color_use_as_albedo = true
		_hid_src_m.roughness = 0.75
		_hid_src_m.metallic = 0.25
	return _hid_src_m


func _merge_hid() -> Dictionary:
	var mats: Dictionary = _m.get("mats", {})
	var out := {}
	for key: String in _hid:
		var pos := PackedVector3Array()
		var nrm := PackedVector3Array()
		var col := PackedColorArray()
		var idx := PackedInt32Array()
		for mi: MeshInstance3D in _hid[key]:
			var mat := String(mi.name).split("__")[2]
			var ca: Array = (mats.get(mat, {}) as Dictionary).get("c", [0.04, 0.04, 0.04])
			if mat == "dark":
				ca = [0.02, 0.02, 0.022]
			var a := mi.mesh.surface_get_arrays(0)
			var P: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var N: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
			var C = a[Mesh.ARRAY_COLOR]
			var I = a[Mesh.ARRAY_INDEX]
			var o := pos.size()
			var xf := mi.transform
			for i in P.size():
				pos.append(xf * P[i])
				nrm.append(xf.basis * N[i])
				var occ: float = (C as PackedColorArray)[i].r if C != null else 1.0
				col.append(Color(float(ca[0]) * occ, float(ca[1]) * occ, float(ca[2]) * occ))
			if I == null:
				for i in P.size():
					idx.append(o + i)
			else:
				for i: int in I:
					idx.append(o + i)
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = pos
		arr[Mesh.ARRAY_NORMAL] = nrm
		arr[Mesh.ARRAY_COLOR] = col
		arr[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out[key] = mesh
	return out


## Coffre qui s'ouvre (rev : coffre vide dessous) : il apparaît et la tôle du couvercle disparaît.
func _reveal_hid(p: Dictionary, hole: bool) -> void:
	if p.has("din"):
		(p["din"] as Node3D).visible = true
	if not hole or not p.has("rev"):
		return
	var r: Node3D = p["rev"]
	if r.visible:
		return
	r.visible = true
	if p.has("pid"):
		_pnl[int(p["pid"]) - 1] = Vector4(0.0, 0.0, 0.0, 2.0)
		_dirty = true


## Le capot s'ouvre, se plie ou part : le moteur apparaît et la tôle qu'il couvrait disparaît.
func _reveal_engine(p: Dictionary) -> void:
	if p.has("rev") and p["lo"]["k"] == "trunk":
		_reveal_hid(p, true)
	if _engine == null or _engine.visible or not p.get("cover", false):
		return
	_engine.visible = true
	if p.has("pid"):
		_pnl[int(p["pid"]) - 1] = Vector4(0.0, 0.0, 0.0, 2.0)
		_dirty = true


func _add_panel(body_mi: MeshInstance3D, pd: Dictionary) -> void:
	var part: Dictionary = (pd["part"] as Dictionary).duplicate(true)
	var hg: Vector3 = pd["hg"]
	var mi := MeshInstance3D.new()
	mi.name = "panneau"
	mi.mesh = pd["mesh"]
	mi.material_override = paint
	mi.extra_cull_margin = 0.6
	mi.set_instance_shader_parameter("lpos_off", hg)   # position d'origine (déformations, décoration)
	var grp := Node3D.new()
	grp.name = "panneau_" + String(part["lo"]["k"])
	grp.position = hg
	grp.add_child(mi)
	body_mi.get_parent().add_child(grp)
	part["m"] = grp
	part["pid"] = pd["id"]
	part["push"] = pd["push"]
	if car.type_id in FLUSH:
		var back: Vector3 = (pd["push"] as Vector3).normalized() * 0.012
		_pnl[int(pd["id"]) - 1] = Vector4(back.x, back.y, back.z, 1.0)
		_dirty = true
	part["done"] = false
	part["key"] = "panel"
	part["panel"] = true
	var pb: AABB = (pd["mesh"] as Mesh).get_aabb()
	part["box"] = AABB(hg + pb.position, pb.size)
	part["mi"] = mi                    # pour plier le panneau (instance uniform pfold)
	part["len"] = pb.size.z            # longueur du panneau, de la charnière au bout libre
	part["pt"] = pd["pt"]
	if part["lo"]["k"] == "hood":
		part["lo"]["s"] = 1.0 if randf() < 0.5 else -1.0
	_parts.append(part)


## Zones de déformation et limites, d'après les dimensions du modèle.
func _setup_crush() -> void:
	var L: float = _t["L"]
	var hl := L * 0.5
	var belt: Array = _m.get("belt", [float(_t["ride"]) + float(_t["H"]), float(_t["ride"]) + float(_t["H"])])
	var by := (float(belt[0]) + float(belt[1])) * 0.5
	var hz = _m.get("hz")
	var tz = _m.get("tz")
	var cab := bool(_m.get("cabover", false))
	var zf := float(hz[0]) + 0.05 if hz != null else hl - (0.6 if cab else 1.0)
	var zr := float(tz[0]) - 0.05 if tz != null else -hl + 1.0
	_crush_g = Vector4(zf, zr, by, hl)
	var boxes: Dictionary = _m.get("boxes", {})
	var gb: Array = boxes.get("glass", [0.0, 0.0, -hl * 0.4, 0.0, 0.0, hl * 0.4])
	_roof_front = float(_m["zWF"]) if car.type_id in ["cy", "jp"] and _m.get("zWF") != null else hl + 1.0
	_crush_h = Vector4(_top, float(_m.get("W", _t["W"])) * 0.5, float(gb[2]), float(gb[5]))
	var truck: bool = _t["cat"] == "truck"
	_crush_max = Vector2(minf(0.15 if cab else 0.72, (hl - zf) * 0.6), minf(0.68, (zr + hl) * 0.6)) * (0.7 if truck else 1.0)
	# Toit : il s'arrête à 6 cm au-dessus des yeux du pilote (vue cockpit) ; le panneau s'affaisse
	# encore de 45 % au milieu (car_dent.gdshaderinc), d'où le facteur 1,45.
	var eye := CarCockpit.eye(car.type_id, false) # limite historique de déformation, indépendante du cadrage
	_roof_max = clampf((_top - eye.y - 0.06) / 1.45, 0.05, 0.28)


# ================================================================ déformations

## Flancs découpés en 4 sections (jeu web : fN, fR) : nombre de sections marquées par un choc d'ampleur
## d'affichage dg. Petit choc : une seule ; très gros : tout le flanc.
static func _flank_n(dg: float) -> int:
	return 1 if dg <= 8.0 else (2 if dg < 16.0 else (3 if dg < 26.0 else 4))


## Rayon de bosse (m) qui couvre n sections du flanc (sans limite pour le flanc entier).
func _flank_r(n: int) -> float:
	return 9.0 if n > 3 else 0.575 * pow(n * float(_t["L"]) / 8.0, 0.6)


## Section du flanc (0 à 3, de l'arrière vers l'avant) du point z.
func _flank_sec(z: float) -> int:
	return clampi(floori((z / float(_t["L"]) + 0.5) * 4.0), 0, 3)


## Ajoute ou creuse une bosse en l (repère du véhicule) : poussée n × depth (m), rayon R (m).
## ding : petit creux autour d'un choc, jamais fusionné (abandonné s'il n'y a plus de place).
## Flanc : une seule bosse par section, les chocs suivants la creusent (elle ne s'étend que si elle devient profonde).
## Renvoie true si une nouvelle bosse a été ajoutée.
func dent(l: Vector3, n: Vector3, depth: float, R: float, ding := false) -> bool:
	Diag.car(car, "bosse")
	if depth < 0.004 or n.length_squared() < 1e-6:
		return false
	var v := n.normalized() * depth
	var cnt := 0
	var best := -1
	var bd := 1e9
	var side := not ding and absf(v.x) > 0.7 * depth
	var sb := -1
	var sr := 0.2
	for i in MAX_DENTS:
		if _dc[i].w <= 0.0:
			continue
		cnt += 1
		var c := Vector3(_dc[i].x, _dc[i].y, _dc[i].z)
		if side and _dc[i].w > sr and _dv[i].x * v.x > 0.0 and _flank_sec(c.z) == _flank_sec(l.z) \
				and absf(_dv[i].x) > 0.7 * Vector3(_dv[i].x, _dv[i].y, _dv[i].z).length():
			sb = i
			sr = _dc[i].w
		var dd := c.distance_to(l)
		if dd < bd:
			bd = dd
			best = i
	if ding and cnt >= MAX_DENTS:
		return false
	if sb >= 0:
		best = sb
	var merge := not ding and best >= 0 and (sb >= 0 or bd < R * (0.2 if side else 0.45) or cnt >= MAX_DENTS)
	if merge:
		var c := Vector3(_dc[best].x, _dc[best].y, _dc[best].z)
		var ov := Vector3(_dv[best].x, _dv[best].y, _dv[best].z)
		var k := depth / maxf(0.001, depth + ov.length())
		var nc := c.lerp(l, k * 0.6)
		var nv := ov + v * 0.8
		if nv.length() > 0.6:
			nv = nv.normalized() * 0.6
		var nr := maxf(_dc[best].w, R) + minf(0.08, bd * 0.15)
		if side:
			nr = maxf(maxf(_dc[best].w, R), _flank_r(2) if nv.length() > 0.5 else 0.0)
		_dc[best] = Vector4(nc.x, nc.y, nc.z, minf(nr, 2.2))
		_dv[best] = Vector4(nv.x, nv.y, nv.z, _dv[best].w)
		_dirty = true
		return false
	else:
		for i in MAX_DENTS:
			if _dc[i].w <= 0.0:
				_dc[i] = Vector4(l.x, l.y, l.z, R)
				_dv[i] = Vector4(v.x, v.y, v.z, randf() * 50.0)
				break
	_dirty = true
	return true


## Même calcul que dent_disp (car_dent.gdshaderinc), sans les plis ni les irrégularités du bout :
## sert à déplacer les pièces, phares et accessoires avec la tôle.
func disp_at(p: Vector3) -> Vector3:
	# Même transition entre la baie et le pavillon que dans dent_disp.
	var pane := smoothstep(_roof_front - 0.32, _roof_front, p.z) if _crush.z > 0.0 else 0.0
	var panel := smoothstep(0.76, 1.0, (p.y - _crush_g.z) / maxf(0.1, _crush_h.x - _crush_g.z)) * (1.0 - pane) if _crush.z > 0.0 else 1.0
	var d := Vector3.ZERO
	for i in MAX_DENTS:
		var c := _dc[i]
		if c.w <= 0.0:
			continue
		var v := Vector3(_dv[i].x, _dv[i].y, _dv[i].z)
		var a := v.length()
		var an := (v / maxf(a, 1e-4)).abs()
		var q := p - Vector3(c.x, c.y, c.z)
		var sw := smoothstep(0.2, 0.7, an.x)
		var sz := smoothstep(0.5, 0.85, an.z)
		q.y *= lerpf(1.35, 0.9, sw)
		q.x *= lerpf(1.0, lerpf(0.72, 0.5, smoothstep(0.6, 1.2, c.w)), an.z)
		q.z *= lerpf(1.0, lerpf(0.72, 0.36, smoothstep(0.5, 1.1, c.w)), sw)
		var r := q.length()
		if r > c.w * 1.4:
			continue
		var u := q / maxf(r, 1e-4)
		var w := _dv[i].w
		var lob := 1.0 + 0.17 * sin(u.dot(Vector3(2.9, 1.7, 3.3)) * 2.2 + w) + 0.1 * sin(u.dot(Vector3(-1.3, 3.1, 2.1)) * 2.9 + w * 1.7)
		var s := r / (c.w * lob)
		var f := 1.0 - smoothstep(0.58, 0.95, s)
		f = lerpf(f, pow(1.0 - minf(s, 1.0), 1.5), maxf(sw, sz) * smoothstep(0.45, 1.0, c.w) * 0.4)
		d += v * f * (panel if v.y < -0.9 * a else 1.0)
	var hl := _crush_g.w
	if _crush.x > 0.0 and p.z > _crush_g.x:
		var t := clampf((p.z - _crush_g.x) / (hl - _crush_g.x), 0.0, 1.0)
		var top := smoothstep(_crush_g.z - 0.2, _crush_g.z + 0.02, p.y)
		var fold := (1.0 - absf(2.0 * t - 0.9) / 1.1) * smoothstep(0.0, 0.12, t)
		d.z -= _crush.x * t
		d.y += _crush.x * 0.45 * fold * top * 0.8
		d.x += signf(p.x) * _crush.x * 0.28 * sin(PI * t) * smoothstep(_crush_h.y * 0.55, _crush_h.y * 0.92, absf(p.x)) * 1.05
	if _crush.y > 0.0 and p.z < _crush_g.y:
		var t := clampf((_crush_g.y - p.z) / (hl + _crush_g.y), 0.0, 1.0)
		var top := smoothstep(_crush_g.z - 0.2, _crush_g.z + 0.02, p.y)
		var fold := (1.0 - absf(2.0 * t - 0.9) / 1.1) * smoothstep(0.0, 0.12, t)
		d.z += _crush.y * t
		d.y += _crush.y * 0.4 * fold * top * 0.8
		d.x += signf(p.x) * _crush.y * 0.26 * sin(PI * t) * smoothstep(_crush_h.y * 0.55, _crush_h.y * 0.92, absf(p.x)) * 1.05
	if _crush.z > 0.0 and p.y > _crush_g.z:
		var k := clampf((p.y - _crush_g.z) / maxf(0.1, _crush_h.x - _crush_g.z), 0.0, 1.0)
		k *= smoothstep(_crush_h.z - 0.5, _crush_h.z + 0.1, p.z) * (1.0 - smoothstep(_crush_h.w - 0.1, _crush_h.w + 0.5, p.z))
		var mid := 1.0 - smoothstep(0.0, _crush_h.y * 0.9, absf(p.x))
		d.y -= _crush.z * lerpf(pow(k, 1.3) + 0.45 * mid * k * k, k, pane)
		d.x += _roof_x * k + (1.0 - pane) * signf(p.x) * (1.0 - mid) * _crush.z * 0.3 * sin(PI * k)
	if _crush.w != 0.0:
		var th := _crush.w * p.z / hl
		d.x -= (p.y - _crush_g.z) * th
		d.y += p.x * th
	if _bend != Vector4.ZERO:
		var zn := clampf(p.z / hl, -1.0, 1.0)
		var zp := maxf(zn, 0.0)
		var zm := maxf(-zn, 0.0)
		d.y += _bend.x * (1.0 - zn * zn) - _bend.z * zp * zp - _bend.w * zm * zm
		d.x += _bend.y * (1.0 - zn * zn)
	var lim := Vector3(_lim.x * 0.5, _lim.y * 0.5, _lim.z * 0.42)
	return d.clamp(-lim, lim)


## Part du châssis dans disp_at (vrille et flexion seulement, sans les bosses) : les roues la suivent
## pour rester dans leurs passages quand la caisse se plie.
func chassis_at(p: Vector3) -> Vector3:
	var d := Vector3.ZERO
	var hl := _crush_g.w
	if _crush.w != 0.0:
		var th := _crush.w * p.z / hl
		d.x -= (p.y - _crush_g.z) * th
		d.y += p.x * th
	if _bend != Vector4.ZERO:
		var zn := clampf(p.z / hl, -1.0, 1.0)
		var zp := maxf(zn, 0.0)
		var zm := maxf(-zn, 0.0)
		d.y += _bend.x * (1.0 - zn * zn) - _bend.z * zp * zp - _bend.w * zm * zm
		d.x += _bend.y * (1.0 - zn * zn)
	return d


## Envoie l'état des déformations aux matériaux (une fois par image au plus).
func _push() -> void:
	_dirty = false
	var n := 0
	for i in MAX_DENTS:
		if _dc[i].w > 0.0:
			n = i + 1
	var lim := Vector3(_lim.x * 0.5, _lim.y * 0.5, _lim.z * 0.42)
	for m in _mats:
		m.set_shader_parameter("dent_c", _dc)
		m.set_shader_parameter("dent_v", _dv)
		m.set_shader_parameter("dent_n", n)
		m.set_shader_parameter("crush", _crush)
		m.set_shader_parameter("crush_g", _crush_g)
		m.set_shader_parameter("crush_h", _crush_h)
		m.set_shader_parameter("roof_front", _roof_front)
		m.set_shader_parameter("roof_x", _roof_x)
		m.set_shader_parameter("dent_lim", lim)
		m.set_shader_parameter("bend", _bend)
	paint.set_shader_parameter("pnl", _pnl)
	glass_mat.set_shader_parameter("gi", _gi)
	# Pièces, phares et accessoires suivent la tôle.
	for p in _parts:
		if p["done"] or not p.has("p0") or p.get("hosted", false):
			continue
		var nd: Node3D = p.get("hinge", p["m"])
		if is_instance_valid(nd):
			nd.position = (p["h0"] if p.has("hinge") else p["p0"]) + disp_at(p["p0"]) + (p["dp"] if p.has("dp") else Vector3.ZERO)
	for l in _lights:
		if l["bar"]:
			continue
		# Feu parti avec sa pièce (_light_carry) : la pièce, devenue débris, peut déjà être libérée (plafond de Fx).
		var ok := is_instance_valid(l["mi"])
		if l.has("host"):
			# Porté par un ouvrant ou une pièce (_carry) : il bouge avec lui.
			var hp: Vector3 = l["hp"]
			if ok:
				(l["mi"] as Node3D).position = hp
			if l.has("lens") and is_instance_valid(l["lens"]):
				(l["lens"] as Node3D).position = hp + (l["lo"] as Vector3)
			_wires_upd(l)
			continue
		var p0: Vector3 = l["p0"]
		var dd := disp_at(p0)
		if ok:
			(l["mi"] as Node3D).position = p0 + dd
		if l.has("lens") and is_instance_valid(l["lens"]):
			(l["lens"] as Node3D).position = p0 + dd + (l["lo"] as Vector3)
		_wires_upd(l)


# ================================================================ chocs

## Gain d'affichage des petits chocs : ×2,6 à d = 0, ×1,6 à d = 8, ×1,13 à d = 20, 1 au-delà de 40.
## Il ne change que l'aspect de la tôle : points de vie, zones touchées, roues et pièces arrachées
## gardent les dégâts réels (d).
static func vis_gain(d: float) -> float:
	return 1.0 + 1.6 * exp(-d / 8.0)


## Creux minimal de tout vrai contact : la tôle garde la marque d'un choc même quand les dégâts calculés
## sont minuscules (celui qui fonce, choc léger). Proportionnel à la vitesse d'impact vi (m/s) : 5 cm à 4,3 km/h,
## 9 cm à 7 km/h, 13 cm à 11 km/h, 22 cm à 20 km/h, puis plafonné là où les dégâts calculés prennent le relais
## (vis_gain). En dessous de 4,3 km/h c'est un frottement, pas un choc.
const TAP_V0 := 1.2
static func tap_floor(vi: float) -> float:
	return minf(8.0, 1.45 * vi) if vi >= TAP_V0 else 0.0


var _fl_t := -9.0      # instant du dernier plancher de creux
var _fl_v := 0.0       # et sa valeur

## Plancher de creux d'un contact, sans compter deux fois un même choc : le rebond des voitures refait un contact
## à quelques centièmes de seconde, et dans les 0,4 s qui suivent, seul le surplus d'un contact plus fort compte.
func _floor_for(vi: float) -> float:
	var f := tap_floor(vi)
	if f <= 0.0:
		return 0.0
	if Car.sim_t - _fl_t > 0.4:
		_fl_t = Car.sim_t
		_fl_v = f
		return f
	var inc := maxf(0.0, f - _fl_v)
	_fl_v = maxf(_fl_v, f)
	return inc


## Appelé par Car.hurt après le calcul des dégâts. lp = point d'impact et n = direction du choc
## vers l'intérieur, dans le repère du véhicule ; d = dégâts ; o = adversaire (ou null) ; dvis = dégâts
## pour l'aspect de la tôle (au moins d : celui qui fonce est ménagé par les dégâts, pas par la tôle).
func on_hurt(lp: Vector3, n: Vector3, d: float, zone: int, zf: float, o: Car, dv: float, dvis := -1.0, vi := 0.0) -> void:
	_last_lp = lp
	_last_n = n
	_last_dv = dv
	# Feu moteur après un gros choc de face (ou d'arrière pour un moteur arrière).
	if car.alive and zone == (0 if _eng.z >= 0.0 else 1) and d * zf >= 13.0 and dv > 5.5 and Car.sim_t >= _ef_t:
		_ef_t = Car.sim_t + randf_range(8.0, 12.0)
		if car.is_player:
			car.notice.emit("Moteur en feu !")
	glass(zone, clampf((car.zd[zone] - 20.0) / 48.0, 0.0, 1.0))
	# Les vitres grisaillent avec les dégâts (jeu web : uG vers (0,42, 0,46, 0,5, 0,65)).
	glass_mat.set_shader_parameter("g", _g_clean.lerp(Vector4(0.42, 0.46, 0.5, 0.65), clampf((car.dmg_tot - 15.0) / 60.0, 0.0, 1.0)))
	# Les petits chocs sont amplifiés à l'affichage (vis_gain) et ont au moins le creux minimal de leur
	# vitesse d'impact (tap_floor) : bosse, dégâts d'aspect de la zone et tassement en profitent, seul l'aspect change.
	var dvs := maxf(d, dvis)
	var dg := maxf(dvs * vis_gain(dvs), _floor_for(vi))
	_zv[zone] = minf(100.0, _zv[zone] + dg * 1.5)
	_dent_hit(lp, n, o, dg)
	_crush_step()
	# Châssis : un gros choc dans un coin vrille la caisse et la fait pencher.
	if d > 14.0:
		var k := (d - 14.0) / 40.0
		var corner := clampf(absf(lp.z) / (float(_t["L"]) * 0.5), 0.0, 1.0) * clampf(absf(lp.x) / (float(_t["W"]) * 0.5), 0.2, 1.0)
		_crush.w = clampf(_crush.w + signf(lp.x * lp.z + 1e-4) * k * corner * 0.02, -0.05, 0.05)
		var dc := Vector2(-signf(lp.z) * k * 0.015 if zone < 2 else 0.0, signf(lp.x) * k * 0.02 if zone >= 2 else signf(lp.x) * k * 0.0075)
		var nc := (_chassis + dc).clamp(Vector2(-0.045, -0.05), Vector2(0.045, 0.05))
		car._sag += nc - _chassis
		_chassis = nc
	# Châssis fléchi par les gros chocs : le nez ou la queue pique, la caisse se courbe vers le choc.
	if d > 12.0:
		var kb := clampf((d - 12.0) / 36.0, 0.0, 1.0)
		var b := _bend
		if zone == 0:
			b.z += kb * 0.03
		elif zone == 1:
			b.w += kb * 0.03
		else:
			b.y += n.x * kb * 0.03
		b.x -= kb * 0.01
		_bend = Vector4(clampf(b.x, -0.05, 0.03), clampf(b.y, -0.07, 0.07), clampf(b.z, 0.0, 0.09), clampf(b.w, 0.0, 0.09))
	# Roues proches : carrossage et pincement d'un train tordu (Car._wheels_vis).
	for k in car.wheels.size():
		var w: Dictionary = car.wheels[k]
		var dd := Vector2(lp.x - float(w["x"]), lp.z - float(w["z"])).length()
		if dd < 1.3 and d > 8.0:
			var inc := d * (1.3 - dd) * 0.0025
			# Choc de face, d'arrière ou de coin : la roue s'ouvre (l'avant de la roue part vers l'extérieur,
			# photos de chocs de coin) ; choc de côté : le bras se tord dans un sens ou dans l'autre.
			var sg := float(w["side"]) if absf(n.z) > 0.3 else (1.0 if randf() < 0.5 else -1.0)
			w["toe"] = clampf(float(w.get("toe", 0.0)) + sg * inc, -0.16, 0.16)
			w["camb"] = clampf(float(w.get("camb", 0.0)) - float(w["side"]) * inc * 0.8, -0.14, 0.14)
		# Gros choc près d'une roue : le train recule (empattement plus court de ce côté) et rentre un peu
		# (voie plus étroite), comme une roue repoussée contre la portière après un choc de coin.
		if dd < 1.3 and d > 12.0:
			var sb := (d - 12.0) * (1.3 - dd) * 0.003
			w["dz"] = clampf(float(w.get("dz", 0.0)) + n.z * sb, -0.14, 0.14)
			w["dx"] = clampf(float(w.get("dx", 0.0)) + n.x * sb * 0.5, -0.06, 0.06)
	_hurt_lights(lp, d)
	_hurt_parts(lp, n, d, dv)
	_check_parts()
	_dirty = true
	if not _glass_broke and car.dmg_tot > 65.0:
		_glass_broke = true
		Sound.glass(car.global_position)
		var c := car.global_transform * Vector3(0.0, float(_t["ride"]) + float(_t["H"]) + float(_t["cabH"]) * 0.5, 0.0)
		for i in 26:
			Fx.inst.spark.emit(c + Vector3(randf_range(-0.6, 0.6), 0.0, randf_range(-0.6, 0.6)),
				Vector3(randf_range(-3.0, 3.0), randf_range(1.0, 3.5), randf_range(-3.0, 3.0)),
				randf_range(0.5, 0.9), randf_range(0.05, 0.09), 0.0, Color(0.65, 0.8, 1.0, 1.0), 9.8)


## Choc sans dégâts (d < 0,15) : la tôle porte quand même le creux minimal de la vitesse d'impact vi.
func tap(lp: Vector3, n: Vector3, o: Car, zone: int, vi: float) -> void:
	var dg := _floor_for(vi)
	if dg < 0.8:
		return
	_zv[zone] = minf(100.0, _zv[zone] + dg * 1.5)
	_dent_hit(lp, n, o, dg)
	_crush_step()


## Zones de déformation : l'avant ou l'arrière se tasse dès les chocs légers, de plus en plus (la moitié du
## maximum à 28 de dégâts d'aspect, presque tout à 80).
func _crush_step() -> void:
	var cf := pow(clampf((maxf(float(car.zd[0]), _zv[0]) * 1.35 - 3.0) / 90.0, 0.0, 1.0), 0.75) * _crush_max.x
	var cr := pow(clampf((maxf(float(car.zd[1]), _zv[1]) * 1.35 - 3.0) / 90.0, 0.0, 1.0), 0.75) * _crush_max.y
	_crush.x = maxf(_crush.x, cf)
	_crush.y = maxf(_crush.y, cr)
	car.fit_crush(_crush.x, _crush.y)     # la zone de contact recule avec la tôle


## Bosse d'un choc d'ampleur d'affichage dg : à la hauteur du pare-chocs de l'adversaire, nette,
## plus profonde que large.
func _dent_hit(lp: Vector3, n: Vector3, o: Car, dg: float) -> void:
	var ride: float = _t["ride"]
	var py := ride + 0.5
	if o:
		var ot: Dictionary = VehicleTypes.TYPES[o.type_id]
		py = clampf(float(ot["ride"]) + float(ot["H"]) * 0.55, ride, ride + float(_t["H"]) + float(_t["cabH"]))
	var truck: bool = _t["cat"] == "truck"
	var hl := float(_t["L"]) * 0.5
	var hw := float(_t["W"]) * 0.5
	var nn := Vector3(n.x, 0.0, n.z)
	if nn.length() < 0.01:
		nn = -Vector3(lp.x, 0.0, lp.z)
	nn = nn.normalized()
	# Profondeur qui sature : un choc courant (dg = 5 à 15) enfonce la tôle de 15 à 32 cm, lisible même
	# de la caméra de poursuite à 10 m ; les très gros en sont à 45 cm. Le flanc reste raide pour se lire.
	var depth := 0.5 * (1.0 - exp(-dg / 14.0)) * (0.7 if truck else 1.0)
	var R := 0.24 + minf(0.85, dg * 0.017)
	var cen := Vector3(lp.x, py, lp.z)
	if dg < 0.8:                        # en dessous : un effleurement, pas de creux (il prendrait une place pour rien)
		return
	# Coin (poussée en diagonale près d'un angle de la caisse) : deux creux, de côté (aile) et de face (pare-chocs,
	# capot ou coffre), décalés l'un de l'autre pour ne pas fusionner : l'angle s'écrase des deux côtés à la fois.
	if absf(lp.z) > hl * 0.62 and absf(lp.x) > hw * 0.45 and absf(nn.x) > 0.28 and absf(nn.z) > 0.28:
		var k := 1.0 - exp(-dg / 18.0)
		var sgx := signf(nn.x)
		var sgz := signf(nn.z)
		var rl := minf(lerpf(0.3, 1.1, k), _flank_r(_flank_n(dg)))
		var rf := lerpf(0.32, 1.4, k)
		dent(cen - Vector3(0.0, 0.0, signf(lp.z) * 0.7 * k), Vector3(sgx, 0.0, 0.0), depth * clampf(absf(nn.x) * 1.25, 0.0, 1.0), rl)
		dent(cen - Vector3(signf(lp.x) * 0.5 * k, 0.0, 0.0), Vector3(0.0, 0.0, sgz), depth * 1.2 * clampf(absf(nn.z) * 1.25, 0.0, 1.0), rf)
		_dings(cen, nn, depth, minf(rf, 1.2), dg)
		return
	# Choc de côté : comme dans le jeu HTML (rayon 0,9 + 2,6 × creux), c'est tout le flanc qui s'enfonce, pas une
	# petite morsure : portière, aile avant et custode arrière. La bosse s'élargit jusqu'à 2 m de rayon et le shader
	# l'allonge dans le sens de la caisse (jusqu'à 5 m de long). Sur le flanc, la tôle s'enfonce de côté même quand
	# le choc arrive en biais (le reste glisse dessus et se retrouve dans le tassement de l'avant ou de l'arrière).
	if absf(lp.x) > hw * 0.6 and absf(nn.x) > 0.25:
		nn = Vector3(nn.x, 0.0, nn.z * 0.4).normalized()
	var sx := smoothstep(0.2, 0.7, absf(nn.x))
	# Un petit choc ne marque qu'une section du flanc sur quatre, un moyen deux, un gros trois (_flank_n).
	R = lerpf(R, minf(lerpf(0.32, 2.0, 1.0 - exp(-dg / 18.0)), _flank_r(_flank_n(dg))), sx)
	# Choc de face ou d'arrière : toute la face avant (ou arrière) s'enfonce, plus profond et sur toute la largeur
	# (le shader étire la bosse en travers) ; le capot ou le coffre se plisse derrière.
	var sz := smoothstep(0.5, 0.85, absf(nn.z))
	depth *= lerpf(1.0, 1.3, sz)
	R = lerpf(R, lerpf(0.3, 1.5, 1.0 - exp(-dg / 22.0)), sz)
	if dent(cen, nn, depth, R) or sx < 1.0 or dg > 8.0:
		_dings(cen, nn, depth, minf(R, 1.2), dg)


## Petits creux autour du choc (centre cen, poussée nn, profondeur et rayon de la bosse principale) :
## les points de contact ne sont jamais parfaits, la tôle garde des coups de toutes tailles.
func _dings(cen: Vector3, nn: Vector3, depth: float, R: float, d: float) -> void:
	if d < 3.0:
		return
	var nd := 1 + int(d >= 16.0) + int(d >= 30.0) + int(d >= 48.0)
	var tu := nn.cross(Vector3.UP)
	tu = tu.normalized() if tu.length_squared() > 1e-4 else Vector3.RIGHT
	for i in nd:
		var off := tu * randf_range(-1.0, 1.0) * R * 0.95 + Vector3.UP * randf_range(-1.0, 1.0) * R * 0.5
		var dn_ := nn.rotated(Vector3.UP, randf_range(-0.5, 0.5))
		dent(cen + off, dn_, minf(0.07, depth * randf_range(0.18, 0.45)), randf_range(0.07, 0.17), true)


## La carrosserie tape le sol (tonneau, chute sur le toit) : lp dans le repère du véhicule, v en m/s.
func on_body_hit(lp: Vector3, v: float) -> void:
	if Car.sim_t - _bh_t < BODY_HIT_GAP:
		return
	_bh_t = Car.sim_t
	_last_lp = lp
	var n := Vector3.ZERO
	if lp.y > float(_t["ride"]) + float(_t["H"]) + 0.1:
		n.y = -1.0                          # toit écrasé
		_crush.z = minf(_roof_max, _crush.z + v * 0.016)
		_roof_x = clampf(_roof_x + signf(lp.x + randf_range(-0.05, 0.05)) * v * 0.004, -0.1, 0.1)
	elif absf(lp.z) > float(_t["L"]) * 0.45:
		n.z = -signf(lp.z)
	else:
		n.x = -signf(lp.x)
	var bd := minf(0.16, 0.02 + v * 0.014)
	var br := 0.3 + minf(0.45, v * 0.04)
	dent(lp, n, bd, br)
	_dings(lp, n, bd, br, v * 3.0)
	if n.y < 0.0:
		_bend.x = maxf(_bend.x - v * 0.002, -0.05)
	if n.y < 0.0 or v > 6.0:
		var add := 0.28 if n.y < 0.0 else 0.1
		for z in 4:
			glass(z, minf(1.0, brk[z] + add))
	_last_n = n
	_last_dv = v
	_hurt_parts(lp, n, v * 0.9, v)      # antenne, rétroviseurs, galerie... raclent le sol en tonneau
	_check_parts()
	_dirty = true


## Vitres d'un côté : nb = nouvel état (0 à 1). Au-delà de 0,85 la vitre éclate.
func glass(zone: int, nb: float) -> void:
	Diag.car(car, "vitre")
	if nb <= brk[zone]:
		return
	var was := brk[zone]
	brk[zone] = nb
	if was <= 0.0:
		_gi[zone] = _impact_on_pane(zone)
		_dirty = true
	glass_mat.set_shader_parameter("brk", brk)
	if was < 0.85 and nb >= 0.85:
		Sound.glass(car.global_position)
		var L: float = _t["L"]
		var W: float = _t["W"]
		var P := [Vector2(0.0, L * 0.25), Vector2(0.0, -L * 0.35), Vector2(W * 0.5, 0.0), Vector2(-W * 0.5, 0.0)][zone] as Vector2
		var g := car.global_transform * Vector3(P.x, float(_t["ride"]) + float(_t["H"]) + 0.3, P.y)
		var cv := car.linear_velocity * 0.5
		for i in 22:
			var a := randf() * TAU
			var s := randf_range(1.0, 4.0)
			Fx.inst.spark.emit(g, Vector3(cos(a) * s + cv.x, randf_range(0.5, 3.0), sin(a) * s + cv.z),
				randf_range(0.4, 0.8), randf_range(0.04, 0.08), 0.0, Color(0.85, 0.92, 1.0, 1.0), 9.8)
		# Verre trempé : il tombe en petits cubes ; le pare-brise lâche de plus gros morceaux.
		Fx.inst.shards(g, cv, 18 if zone == 0 else 30, Color(0.72, 0.8, 0.82, 0.9), 0.06 if zone == 0 else 0.035)


## Point d'impact sur une vitre (repère de la vitre : x, y ou z, y), près du choc.
func _impact_on_pane(zone: int) -> Vector4:
	var belt: Array = _m.get("belt", [float(_t["ride"]) + float(_t["H"]), float(_t["ride"]) + float(_t["H"])])
	var by: float = float(belt[1]) if zone == 0 else float(belt[0])
	var top := _top - 0.06
	var y := lerpf(by + 0.06, top, randf_range(0.2, 0.6))
	var W: float = _t["W"]
	if zone < 2:
		return Vector4(clampf(_last_lp.x * 0.7 + randf_range(-0.15, 0.15), -W * 0.3, W * 0.3), y, randf() * 50.0, 0.0)
	var sw: Array = _m.get("side", [])
	var z := _last_lp.z
	var best := 1e9
	var zz := z
	for r in sw:
		var a: float = float(r[0]) + 0.08
		var b: float = float(r[1]) - 0.08
		var c := clampf(z, minf(a, b), maxf(a, b))
		if absf(c - z) < best:
			best = absf(c - z)
			zz = c
	return Vector4(zz + randf_range(-0.1, 0.1), y, randf() * 50.0, 0.0)


## Un choc de dégâts d en lp (repère du véhicule), poussant vers n, fait varier la vitesse de la
## voiture de dv : chaque pièce proche de son point d'impact encaisse sa part (ld), d'autant plus
## qu'elle est près et fragile. Un seul choc qui en inflige presque son seuil l'arrache d'un coup
## (rip), sans phase où elle pend ; sinon elle se desserre, pend, puis part aux chocs suivants.
func _hurt_parts(lp: Vector3, n: Vector3, d: float, dv: float) -> void:
	for p in _parts:
		if p["done"]:
			continue
		var w := _reach(p["box"], lp)
		if w <= 0.0:
			continue
		var s := d * 1.5 * w * float(p["g"])
		p["ld"] = float(p.get("ld", 0.0)) + s
		p["kn"] = n
		p["kv"] = dv
		p["kt"] = Car.sim_t
		p["ks"] = s
		if s >= float(p["th"]) * RIP_K:
			p["rip"] = true
		elif p.has("lo"):
			_panel_roll(p, s + 0.25 * float(p["ld"]))


## Part (0 à 1) des dégâts d'un choc en lp que reçoit une pièce dont la boîte est b.
static func _reach(b: AABB, lp: Vector3) -> float:
	var q := lp - lp.clamp(b.position, b.end)
	q.y *= 0.6
	return clampf(1.25 - q.length() / REACH, 0.0, 1.0)


## Vitesse (monde) d'une pièce arrachée par un choc de direction n (vers l'intérieur) et de
## variation de vitesse dv : elle garde l'élan de la voiture avant le choc, part de côté et vers le
## haut, d'autant plus fort que k (0,5 à 1,5) est grand.
func _kick(n: Vector3, dv: float, k: float) -> Vector3:
	var nw := car.global_basis * n
	var out := Vector3(-nw.x, 0.0, -nw.z)
	out = out.normalized() if out.length_squared() > 0.01 else Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
	var sp := clampf(dv * 0.55, 1.2, 8.0) * k
	return car.hit_lv * 0.45 + out * sp * randf_range(0.35, 0.8) + out.cross(Vector3.UP) * sp * randf_range(-0.7, 0.7) \
		+ Vector3.UP * (1.5 + sp * 0.4 + randf() * 1.5)


## Pièces qui prennent du jeu, pendent, puis tombent : elles lisent les dégâts de leur zone, ou ceux
## que les chocs leur ont infligés directement (ld) s'ils sont plus grands.
func _check_parts() -> void:
	var zd: Array = car.zd
	for p in _parts:
		if p["done"] or not is_instance_valid(p["m"]):
			continue
		if p.get("rip", false):
			_drop_part(p)
			continue
		var lv: float = zd[p["z"]]
		if p.has("z2"):
			lv = maxf(lv, zd[p["z2"]])
		lv = maxf(lv, float(p.get("ld", 0.0)))
		var th: float = p["th"]
		var key: String = p["key"]
		if p.has("lo"):
			var lo: Dictionary = p["lo"]
			# Jeux qui s'ouvrent avant que le panneau ne se mette à pendre.
			if not lo.get("gap", false) and lv >= float(lo["th"]) * 0.55:
				lo["gap"] = true
				_carry(p)
				_reveal_hid(p, false)
				if not lo.get("on", false):
					_loose.append(p)
					lo["t"] = randf() * 6.0
			if not lo.get("on", false) and lv >= float(lo["th"]):
				lo["on"] = true
				_carry(p)
				p["t_lo"] = Car.sim_t
				lo["t"] = randf() * 6.0
				if not _loose.has(p):
					_loose.append(p)
				_reveal_engine(p)
				if lo["k"] == "bump":
					_hang_bumper(p)
		elif key != "kit" and not p.get("bent", false) and lv >= th * 0.55:
			# Rétroviseur rabattu, échappement qui traîne, antenne tordue, calandre enfoncée...
			p["bent"] = true
			p["t_lo"] = Car.sim_t
			_bend_part(p)
		# Une pièce qui vient de prendre du jeu ne part qu'au choc suivant : on la voit pendre.
		if lv >= th and Car.sim_t - float(p.get("t_lo", -9.0)) > 0.3:
			_drop_part(p)


## Une pièce qui bouge (pliée, pendante, panneau ouvert) reprend son ombre : tant qu'elle est fixée, elle tient
## dans celle de la caisse (Car._trim_shadows).
func _shadow_on(n: Node3D) -> void:
	if n is MeshInstance3D:
		(n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON


## Pièce arrachée : elle part en débris ; un panneau laisse la tôle d'en dessous nue et enfoncée.
## Arrachée par un choc (il y a moins d'une demi-seconde), elle part dans sa direction, d'autant plus
## vite que le choc est violent ; en perdant de l'élan (vent, jeu qui s'use), elle tombe simplement.
func _drop_part(p: Dictionary, forced := Vector3.ZERO) -> void:
	Diag.car(car, "pièce tombée")
	p["done"] = true
	if p.has("lo") and p["lo"]["k"] == "bump":
		_bumper_core(p)
	if p.has("pid"):
		var push: Vector3 = p["push"]
		var hole: bool = _engine != null and p.get("cover", false)   # capot ou trappe partis : trou sur le moteur
		# Coffre ou aile partis : coffre vide, passage de roue ; porte partie en xHigh (habitacle modélisé) : on voit dedans.
		var rev: bool = p.has("rev") or (p["lo"]["k"] == "door" and Quality.xq())
		_pnl[int(p["pid"]) - 1] = Vector4(push.x, push.y, push.z, 2.0 if (hole or rev) else 1.0)
		_dirty = true
		if hole:
			_engine.visible = true
		if p.has("rev"):
			(p["rev"] as Node3D).visible = true
	if p.has("off"):
		(p["off"] as Callable).call()
	_drag.erase(p)
	var m: Node3D = p["m"]
	var kick := forced
	if forced != Vector3.ZERO or Car.sim_t - float(p.get("kt", -9.0)) < 0.5:
		var k := clampf(float(p["ks"]) / maxf(float(p["th"]), 1.0), 0.5, 1.5) if forced == Vector3.ZERO else 1.0
		var pos := m.global_position
		var nw := car.global_basis * (p["kn"] as Vector3) if p.has("kn") else Vector3.ZERO
		var out := Vector3(-nw.x, 0.0, -nw.z).normalized() if Vector2(nw.x, nw.z).length() > 0.1 else Vector3.UP
		if forced == Vector3.ZERO:
			kick = _kick(p["kn"], float(p["kv"]), k)
		var col := car.paint_color if (p.has("lo") or p.has("pid")) else Color(0.12, 0.12, 0.13)
		Fx.inst.tear(pos, out, k, col)
		if Car.sim_t - _tear_t > 0.15:
			_tear_t = Car.sim_t
			Sound.tear(pos, k)
	_carry_off(p, m)
	if String(p["key"]).begins_with("mir"):
		_split_mirror(m, kick)
	Fx.inst.add_debris(m, p["r"], car.linear_velocity, false, kick)
	if p.has("hinge") and is_instance_valid(p["hinge"]):
		(p["hinge"] as Node3D).queue_free()


## Verres et clignotants du modèle (maillages fixes, d'un seul tenant) : coupés par côté et par bout pour qu'ils puissent partir
## avec la pièce qui les porte (pare-chocs, capot, coffre, aile).
func _split_lamp(mi: MeshInstance3D) -> void:
	var msh := mi.mesh as ArrayMesh
	if msh == null or msh.get_surface_count() != 1:
		return
	var arr := msh.surface_get_arrays(0)
	var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
	if idx.is_empty():
		for i in vs.size():
			idx.append(i)
	var groups := {}
	for t in range(0, idx.size() - 2, 3):
		var c := (vs[idx[t]] + vs[idx[t + 1]] + vs[idx[t + 2]]) / 3.0
		var key := Vector2i(1 if c.x >= 0.0 else -1, 1 if c.z >= 0.0 else -1)
		var gi: PackedInt32Array = groups.get(key, PackedInt32Array())
		gi.append(idx[t])
		gi.append(idx[t + 1])
		gi.append(idx[t + 2])
		groups[key] = gi
	for key: Vector2i in groups:
		var a2 := arr.duplicate()
		a2[Mesh.ARRAY_INDEX] = groups[key]
		var nm := ArrayMesh.new()
		nm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a2)
		var c := MeshInstance3D.new()
		c.name = "lampe"
		c.set_meta("sk", "%s#%d,%d" % [mi.name, key.x, key.y])
		c.mesh = nm
		c.material_override = mi.material_override
		c.extra_cull_margin = mi.extra_cull_margin
		c.cast_shadow = mi.cast_shadow
		mi.get_parent().add_child(c)
		c.transform = mi.transform
		_lamps.append({"mi": c, "sx": key.x, "sz": key.y})
	mi.queue_free()


# ================================================================ rien dans le vide

## Ce qui tient à un ouvrant ou à une pièce rigide (comme supBuild du jeu web) : garnitures, joints, baguettes,
## élargisseurs, verres, plaque, feux, antenne, rétroviseurs. Contacts avec la tôle dans une grille de 5 cm :
## bit 0 = caisse fixe (et vitres, benne), bit i = cible i (ouvrants, puis pièces rigides). Un morceau d'un seul
## tenant suit la cible qu'il touche le plus si elle l'emporte nettement sur la caisse fixe ; il passe dans son nœud
## (sous-maillage) et bouge, plie et part avec elle. Calcul fait une fois par modèle et par niveau (_sup_cache).
func _support(body_mi: MeshInstance3D, defs: Dictionary, stats: Array[MeshInstance3D]) -> void:
	var root := body_mi.get_parent()
	_sup_root = root as Node3D
	var pan: Array[Dictionary] = []
	var rig: Array[Dictionary] = []
	for p in _parts:
		if p.has("pid"):
			pan.append(p)
		else:
			rig.append(p)
	var tg: Array[Dictionary] = pan.duplicate()
	tg.append_array(rig)
	if tg.size() > 30:
		tg.resize(30)
	_sup_tg = tg
	var items: Array[MeshInstance3D] = []
	for mi in stats:
		if is_instance_valid(mi) and not mi.is_queued_for_deletion():
			items.append(mi)
	for lm in _lamps:
		items.append(lm["mi"])
	if defs.has("btrim"):
		var bt: MeshInstance3D = defs["btrim"]
		bt.set_meta("sk", "def:btrim")
		items.append(bt)
	var ckey := "%s%s#%d" % [car.type_id, "_xq" if Quality.xq() else "", Quality.level()]
	if not _sup_cache.has(ckey):
		_sup_cache[ckey] = _sup_build(root, body_mi, defs, items, tg, pan.size())
	var S: Dictionary = _sup_cache[ckey]
	_sup = S
	var M: Dictionary = S["m"]
	for q in rig:
		if int((S["p"] as Dictionary).get(q["key"], 0)) == 0:
			for mi in (q["m"] as Node).find_children("*", "MeshInstance3D", true, false):
				var k := "p:%s/%s" % [q["key"], mi.name]
				if M.has(k):
					_sup_apply(mi as MeshInstance3D, k, S, tg, root)
	for mi in items:
		_sup_apply(mi, _sup_key(mi), S, tg, root)
	var ls: Array = S["l"]
	for i in mini(ls.size(), _lights.size()):
		var L: int = ls[i]
		_lights[i]["sup"] = (tg[L - 1]["m"] if L > 0 else null)
	for q in rig:
		var key: String = q["key"]
		if key.begins_with("mir"):
			# Rétroviseur : la porte avant de son côté.
			var px: Vector3 = q["p0"]
			var best := {}
			for p in pan:
				var b: AABB = p["box"]
				if p["lo"]["k"] == "door" and float(p["lo"]["s"]) == signf(px.x + 1e-4) and px.z > b.position.z - 0.3 and px.z < b.end.z + 0.45 \
						and (best.is_empty() or b.end.z > (best["box"] as AABB).end.z):
					best = p
			if not best.is_empty():
				q["sup"] = best["m"]
		else:
			var L: int = (S["p"] as Dictionary).get(key, 0)
			if L > 0:
				q["sup"] = tg[L - 1]["m"]
	_sup_on = true


static func _sup_rigid(q: Dictionary) -> bool:
	return not (q.has("lo") and q["lo"]["k"] == "bump") and not String(q["key"]).begins_with("mir")


func _sup_key(mi: MeshInstance3D) -> String:
	return String(mi.get_meta("sk", String(mi.name)))


func _sup_build(root: Node, body_mi: MeshInstance3D, defs: Dictionary, items: Array[MeshInstance3D], tg: Array[Dictionary], np: int) -> Dictionary:
	var nt := tg.size()
	var bt := _mesh_tris(body_mi.mesh, _rel_xf(body_mi, root))
	var BP: PackedVector3Array = bt[0]
	var BI: PackedInt32Array = bt[1]
	var lo := Vector3(1e9, 1e9, 1e9)
	var hi := -lo
	for v in BP:
		lo = lo.min(v)
		hi = hi.max(v)
	var boxes: Array = [AABB()]
	var pm := []
	for i in nt:
		var p := tg[i]
		if p.has("pid"):
			boxes.append(p["box"])
			continue
		var b := AABB()
		var first := true
		for mi in (p["m"] as Node).find_children("*", "MeshInstance3D", true, false):
			var mt := _mesh_tris((mi as MeshInstance3D).mesh, _rel_xf(mi as Node3D, root))
			pm.append([mt[0], mt[1], 1 << (i + 1)])
			for v: Vector3 in mt[0]:
				lo = lo.min(v)
				hi = hi.max(v)
				if first:
					b = AABB(v, Vector3.ZERO)
					first = false
				else:
					b = b.expand(v)
		boxes.append(b)
	var o := lo - Vector3.ONE * 0.3
	var lab := PackedInt32Array()
	lab.resize(BI.size() / 3)
	lab.fill(1)
	for i in nt:
		if tg[i].has("pt"):
			for t: int in tg[i]["pt"]:
				lab[t] = 1 << (i + 1)
	var R := {}
	# Caisse affinée (BodyMesh.refine) : à partir du niveau 2, ses arêtes font environ une case ; ses sommets suffisent.
	_sg_mark(R, o, BP, BI, 0, lab, BodyMesh.edge_for(Quality.level()) <= 0.06)
	for k in ["glass", "cargo"]:
		if defs.has(k) and is_instance_valid(defs[k]):
			var gt := _mesh_tris((defs[k] as MeshInstance3D).mesh, _rel_xf(defs[k], root))
			_sg_mark(R, o, gt[0], gt[1], 1)
	for e in pm:
		_sg_mark(R, o, e[0], e[1], e[2])
	var D := _sg_dilate(R)
	var all := 0x7ffffffe if nt >= 30 else (1 << (nt + 1)) - 2
	var pnl := (1 << (np + 1)) - 2
	var S := {"m": {}, "l": [], "p": {}, "g": {}, "np": np, "o": o}
	var M: Dictionary = S["m"]
	var smt := {}
	for mi in items:
		var k := _sup_key(mi)
		if M.has(k) or mi.mesh == null or mi.mesh.get_surface_count() != 1:
			continue
		var mt := _mesh_tris(mi.mesh, _rel_xf(mi, root))
		smt[k] = mt
		# Une vitre reste entière : coupée triangle par triangle, elle laissait des dents en bas quand la porte bouge.
		var gl := k.begins_with("static__") and k.contains("__glass__")
		M[k] = _sup_mesh(D, o, mt[0], mt[1], nt, all, boxes, gl, 0.5 if gl else 0.25)
	var lfl := []
	for l in _lights:
		var lm: MeshInstance3D = l["mi"]
		var mt := _mesh_tris(lm.mesh, _rel_xf(lm, root))
		var c := PackedInt32Array()
		c.resize(nt + 1)
		c = _sup_cnt(D, o, mt[0], c)
		var L := _sup_pick(c, all, (mt[0] as PackedVector3Array).size(), 0.25)
		if L == 0 and c.count(0) == c.size():
			lfl.append([(S["l"] as Array).size(), mt[0]])
		(S["l"] as Array).append(L)
	for q in tg:
		if q.has("pid"):
			continue
		var c := PackedInt32Array()
		c.resize(nt + 1)
		var n := 0
		var mts := []
		for mi in (q["m"] as Node).find_children("*", "MeshInstance3D", true, false):
			var mt := _mesh_tris((mi as MeshInstance3D).mesh, _rel_xf(mi as Node3D, root))
			mts.append([mi, mt])
			n += (mt[0] as PackedVector3Array).size()
			c = _sup_cnt(D, o, mt[0], c)
		var L := _sup_pick(c, pnl, n, 0.25) if _sup_rigid(q) else 0
		(S["p"] as Dictionary)[q["key"]] = L
		if L == 0:
			# Pièce qui reste : ses morceaux posés sur un ouvrant (ouïes du capot d'une calandre) le suivent.
			for e in mts:
				var mi: MeshInstance3D = e[0]
				if mi.mesh.get_surface_count() == 1:
					M["p:%s/%s" % [q["key"], mi.name]] = _sup_mesh(D, o, e[1][0], e[1][1], nt, pnl, boxes, true, 0.25)
	_sup_chain(S, D, o, smt, lfl, nt, all)
	# Grille des ouvrants seuls, gardée pour les pièces ajoutées après (kits, Fury) : _sup_late.
	var gp := {}
	for k: int in D:
		var m: int = int(D[k]) & (pnl | 1)
		if m != 0:
			gp[k] = m
	S["gp"] = gp
	return S


## Chaîne : un morceau fixe ou un feu qui ne touche ni la caisse ni une pièce (feu posé sur un élargisseur) suit ce qui le porte.
static func _sup_chain(S: Dictionary, D: Dictionary, o: Vector3, smt: Dictionary, lfl: Array, nt: int, all: int) -> void:
	var M: Dictionary = S["m"]
	var R2 := {}
	var fl := []
	for k: String in smt:
		var P: PackedVector3Array = smt[k][0]
		var I: PackedInt32Array = smt[k][1]
		var tl: PackedByteArray = M[k]
		var lab := PackedInt32Array()
		lab.resize(I.size() / 3)
		for t in lab.size():
			lab[t] = (1 << tl[t]) if (not tl.is_empty() and tl[t] > 0) else 1
		for ts: PackedInt32Array in _sup_float(D, o, P, I):
			fl.append([k, ts])
			for t in ts:
				lab[t] = 0
		_sg_mark(R2, o, P, I, 0, lab)
	if fl.is_empty() and lfl.is_empty():
		return
	var D2 := _sg_dilate(R2)
	for it in 4:
		var ch := false
		for j in range(fl.size() - 1, -1, -1):
			var k: String = fl[j][0]
			var ts: PackedInt32Array = fl[j][1]
			var P: PackedVector3Array = smt[k][0]
			var I: PackedInt32Array = smt[k][1]
			var vs := {}
			for t in ts:
				for q in 3:
					vs[I[t * 3 + q]] = true
			var pv := PackedVector3Array()
			for v: int in vs:
				pv.append(P[v])
			var c := PackedInt32Array()
			c.resize(nt + 1)
			c = _sup_cnt(D2, o, pv, c)
			if c.count(0) == c.size():
				continue
			var L := _sup_pick(c, all, pv.size(), 0.0)
			var lab := PackedInt32Array()
			lab.resize(I.size() / 3)
			if L > 0:
				var tl: PackedByteArray = M[k]
				if tl.is_empty():
					tl.resize(I.size() / 3)
				for t in ts:
					tl[t] = L
				M[k] = tl
			for t in ts:
				lab[t] = (1 << L) if L > 0 else 1
			_sg_mark(R2, o, P, I, 0, lab)
			fl.remove_at(j)
			ch = true
		if not ch:
			break
		D2 = _sg_dilate(R2)
	var SL: Array = S["l"]
	for e in lfl:
		var c := PackedInt32Array()
		c.resize(nt + 1)
		c = _sup_cnt(D2, o, e[1], c)
		SL[e[0]] = _sup_pick(c, all, (e[1] as PackedVector3Array).size(), 0.0)


## Morceaux d'un seul tenant (sommets soudés au mm) qui ne touchent rien dans D : listes de triangles.
static func _sup_float(D: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array) -> Array:
	var nv := P.size()
	var par := PackedInt32Array()
	par.resize(nv)
	var hitv := PackedByteArray()
	hitv.resize(nv)
	var pk := {}
	for i in nv:
		var q := P[i]
		var kk := _sg_key(o, q)
		if kk >= 0 and int(D.get(kk, 0)) != 0:
			hitv[i] = 1
		var key := Vector3i(roundi(q.x * 1000.0), roundi(q.y * 1000.0), roundi(q.z * 1000.0))
		var j: int = pk.get(key, -1)
		if j < 0:
			pk[key] = i
			par[i] = i
		else:
			par[i] = j
	for t in I.size() / 3:
		for e in 2:
			var a := I[t * 3]
			var b := I[t * 3 + 1 + e]
			while par[a] != a:
				par[a] = par[par[a]]
				a = par[a]
			while par[b] != b:
				par[b] = par[par[b]]
				b = par[b]
			if a != b:
				par[b] = a
	var comp := {}
	for t in I.size() / 3:
		var r := I[t * 3]
		while par[r] != r:
			r = par[r]
		if not comp.has(r):
			comp[r] = [PackedInt32Array(), false]
		var e: Array = comp[r]
		var ts: PackedInt32Array = e[0]
		ts.append(t)
		e[0] = ts
		if hitv[I[t * 3]] or hitv[I[t * 3 + 1]] or hitv[I[t * 3 + 2]]:
			e[1] = true
	var out := []
	for r: int in comp:
		if not comp[r][1]:
			out.append(comp[r][0])
	return out


## Pièce ajoutée après le modèle (kits, Fury) posée sur un ouvrant (aileron sur le coffre, compresseur sur le capot) : elle le suit.
func _sup_late(p: Dictionary) -> void:
	if not _sup_on or _sup.is_empty():
		return
	var gp: Dictionary = _sup["gp"]
	var o: Vector3 = _sup["o"]
	var np: int = _sup["np"]
	var c := PackedInt32Array()
	c.resize(np + 1)
	var n := 0
	var nd: Node3D = p["m"]
	var mis: Array = nd.find_children("*", "MeshInstance3D", true, false)
	if nd is MeshInstance3D:
		mis.append(nd)
	for mi in mis:
		if (mi as MeshInstance3D).mesh == null:
			continue
		var mt := _mesh_tris((mi as MeshInstance3D).mesh, _rel_xf(mi as Node3D, _sup_root))
		n += (mt[0] as PackedVector3Array).size()
		c = _sup_cnt(gp, o, mt[0], c)
	var L := _sup_pick(c, (1 << (np + 1)) - 2, n, 0.25)
	if L > 0:
		p["sup"] = _sup_tg[L - 1]["m"]


## Morceaux de mi qui tiennent à une cible : sous-maillages dans le nœud de la cible ; ce qui reste garde mi.
func _sup_apply(mi: MeshInstance3D, k: String, S: Dictionary, tg: Array[Dictionary], root: Node) -> void:
	var tl: PackedByteArray = (S["m"] as Dictionary).get(k, PackedByteArray())
	if tl.is_empty() or not is_instance_valid(mi):
		return
	var G: Dictionary = S["g"]
	if not G.has(k):
		var arr := mi.mesh.surface_get_arrays(0)
		var by := {}
		for t in tl.size():
			var L: int = tl[t]
			if not by.has(L):
				by[L] = PackedInt32Array()
			var a: PackedInt32Array = by[L]
			a.append(t)
			by[L] = a
		var xf := _rel_xf(mi, root)
		var outs := []
		for L: int in by:
			if L > 0:
				var t: Dictionary = tg[L - 1]
				var h: Vector3 = t["hg"] if t.has("hg") else (t["m"] as Node3D).position
				outs.append([L, _sup_cut(arr, by[L], xf, h), h])
		G[k] = {"keep": _sup_keep(arr, by[0]) if by.has(0) else null, "outs": outs}
	var R: Dictionary = G[k]
	var i := 0
	for e in R["outs"]:
		var t: Dictionary = tg[int(e[0]) - 1]
		var pan := t.has("pid")
		var s := MeshInstance3D.new()
		s.name = "porte_%d" % i
		i += 1
		s.mesh = e[1]
		s.cast_shadow = mi.cast_shadow
		s.extra_cull_margin = mi.extra_cull_margin
		var mat := mi.material_override
		if pan and mat is StandardMaterial3D:
			mat = _part_mat(mat)          # pièce rigide qui passe sur un ouvrant : elle en suit les bosses
		# Sur OpenGL, réserver les paramètres par instance aux panneaux peints.
		# Chaque garniture mobile conserve son pivot et son pli sans affecter les pièces fixes.
		if mat is ShaderMaterial and mat.shader == preload("res://shaders/car_part.gdshader"):
			var trim := mat.duplicate() as ShaderMaterial
			trim.set_shader_parameter("lpos_off", e[2])
			trim.set_shader_parameter("dent_k", 1.0 if pan else 0.0)
			_mats.append(trim)
			_moving_trim.append(trim)
			mat = trim
		s.material_override = mat
		(t["m"] as Node3D).add_child(s)
		if mat == paint:
			s.set_instance_shader_parameter("lpos_off", e[2])
			s.set_instance_shader_parameter("dent_k", 1.0 if pan else 0.0)
		if pan:
			if not t.has("subs"):
				t["subs"] = []
			(t["subs"] as Array).append(s)
	if R["keep"] != null:
		mi.mesh = R["keep"]
	else:
		for j in range(_lamps.size() - 1, -1, -1):
			if _lamps[j]["mi"] == mi:
				_lamps.remove_at(j)
		mi.get_parent().remove_child(mi)
		mi.queue_free()


## L'ouvrant ou la pièce p se met à bouger (jeu, ouverture, pliage, chute) : ce qui y tient passe dans son nœud.
func _carry(p: Dictionary) -> void:
	if not _sup_on or p.get("cy", false):
		return
	p["cy"] = true
	var h: Node3D = p["m"]
	if not is_instance_valid(h):
		return
	for q in _parts:
		if q.get("sup") == h and not q["done"] and is_instance_valid(q["m"]):
			var nd: Node3D = q.get("hinge", q["m"])
			if nd.get_parent() != h:
				nd.reparent(h, true)
			q["hosted"] = true
	for l in _lights:
		if l.get("sup") == h and not l.has("host") and int(l["st"]) < 3:
			var mi: MeshInstance3D = l["mi"]
			mi.reparent(h, true)
			l["host"] = h
			l["hp"] = mi.position
			l["hp0"] = mi.position
			var lens = l.get("lens")
			if lens != null and is_instance_valid(lens):
				(lens as Node3D).reparent(h, true)
			if l.has("wires"):
				for w in l["wires"]:
					if is_instance_valid(w):
						(w as Node3D).reparent(h, true)


## Capot ou coffre plié (pfold) : les sous-maillages plient avec lui (shader), les pièces et feux portés suivent le pli.
func _fold_kids(p: Dictionary, f: Vector4) -> void:
	var m: Node3D = p["m"]
	var subs: Array = p.get("subs", [])
	for s in subs:
		if is_instance_valid(s):
			var mi := s as MeshInstance3D
			var mat := mi.material_override as ShaderMaterial
			if mat == paint:
				mi.set_instance_shader_parameter("pfold", f)
			elif mat and mat.shader == preload("res://shaders/car_part.gdshader"):
				mat.set_shader_parameter("pfold", f)
	for c in m.get_children():
		if c == p["mi"] or subs.has(c) or c == p.get("din") or not (c is Node3D):
			continue
		var n3 := c as Node3D
		if not n3.has_meta("fp"):
			n3.set_meta("fp", Vector4(n3.position.x, n3.position.y, n3.position.z, n3.rotation.x))
		var fp: Vector4 = n3.get_meta("fp")
		var r := _fold_pt(Vector3(fp.x, fp.y, fp.z), fp.z, f)
		n3.position = Vector3(r.x, r.y, r.z)
		n3.rotation.x = fp.w + r.w
	for l in _lights:
		if l.get("host") == m:
			var h0: Vector3 = l["hp0"]
			var r := _fold_pt(h0, h0.z, f)
			l["hp"] = Vector3(r.x, r.y, r.z)
	_dirty = true


## Pli de car_paint (fold_rot) appliqué au point v (repère du panneau, z d'origine z0) : position pliée (xyz) et rotation autour de x (w).
static func _fold_pt(v: Vector3, z0: float, f: Vector4) -> Vector4:
	var sg := -1.0 if f.x < 0.0 else 1.0
	var a := 0.0
	for e in [Vector2(f.x + sg * f.z, f.w), Vector2(f.x, f.y)]:
		var zc: float = e.x
		var an: float = e.y * smoothstep(-0.05, 0.1, (z0 - zc) * sg)
		var c := cos(an)
		var s := sin(an)
		var dz := (v.z - zc) * sg
		var y := v.y * c + dz * s
		var z := dz * c - v.y * s
		v.y = y
		v.z = zc + sg * z
		a += an
	return Vector4(v.x, v.y, v.z, -sg * a)


## Transformation de n dans le repère de root (le véhicule).
static func _rel_xf(n: Node3D, root: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var q: Node = n
	while q != null and q != root:
		if q is Node3D:
			xf = (q as Node3D).transform * xf
		q = q.get_parent()
	if q == null and n.is_inside_tree() and root is Node3D and (root as Node3D).is_inside_tree():
		return (root as Node3D).global_transform.affine_inverse() * n.global_transform
	return xf


## Sommets (transformés par xf) et triangles de toutes les surfaces d'un maillage.
static func _mesh_tris(mesh: Mesh, xf: Transform3D) -> Array:
	var P := PackedVector3Array()
	var I := PackedInt32Array()
	if mesh == null:
		return [P, I]
	for s in mesh.get_surface_count():
		var a := mesh.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var o := P.size()
		P.append_array(xf * v)
		if a[Mesh.ARRAY_INDEX] == null:
			for i in v.size():
				I.append(o + i)
		else:
			for i: int in a[Mesh.ARRAY_INDEX]:
				I.append(o + i)
	return [P, I]


const SUP_H := 0.05
const SUP_Y := 4096
const SUP_Z := 16777216

static func _sg_key(o: Vector3, q: Vector3) -> int:
	var x := floori((q.x - o.x) / SUP_H)
	var y := floori((q.y - o.y) / SUP_H)
	var z := floori((q.z - o.z) / SUP_H)
	if x < 1 or y < 1 or z < 1 or x > 4094 or y > 4094 or z > 4094:
		return -1
	return x + y * SUP_Y + z * SUP_Z


## Marque dans R (case -> bits) les triangles (P, I) avec bit, ou lab[t] par triangle : des points tous les 5 cm
## (les sommets seuls pour un petit triangle).
static func _sg_mark(R: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, bit: int, lab := PackedInt32Array(), small := false) -> void:
	var vb := PackedInt32Array()
	vb.resize(P.size())
	var h2 := SUP_H * SUP_H
	if small:
		for t in I.size() / 3:
			var bt := bit if lab.is_empty() else lab[t]
			vb[I[t * 3]] |= bt
			vb[I[t * 3 + 1]] |= bt
			vb[I[t * 3 + 2]] |= bt
	for t in (0 if small else I.size() / 3):
		var ia := I[t * 3]
		var ib := I[t * 3 + 1]
		var ic := I[t * 3 + 2]
		var bt := bit if lab.is_empty() else lab[t]
		var a := P[ia]
		var u := P[ib] - a
		var v := P[ic] - a
		var e := maxf(maxf(u.length_squared(), v.length_squared()), (v - u).length_squared())
		if e <= h2:
			vb[ia] |= bt
			vb[ib] |= bt
			vb[ic] |= bt
			continue
		var n := mini(200, ceili(sqrt(e) / SUP_H))
		for i in n + 1:
			for j in n + 1 - i:
				var k := _sg_key(o, a + u * (float(i) / n) + v * (float(j) / n))
				if k >= 0:
					R[k] = int(R.get(k, 0)) | bt
	for i in P.size():
		if vb[i] != 0:
			var k := _sg_key(o, P[i])
			if k >= 0:
				R[k] = int(R.get(k, 0)) | vb[i]


## Contact = une des 27 cases autour : chaque case reçoit les bits de ses voisines.
static func _sg_dilate(R: Dictionary) -> Dictionary:
	var off := PackedInt64Array()
	for dz in [-SUP_Z, 0, SUP_Z]:
		for dy in [-SUP_Y, 0, SUP_Y]:
			for dx in [-1, 0, 1]:
				off.append(dx + dy + dz)
	var D := {}
	for k: int in R:
		var b: int = R[k]
		for d in off:
			var q: int = k + d
			D[q] = int(D.get(q, 0)) | b
	return D


static func _sup_cnt(D: Dictionary, o: Vector3, P: PackedVector3Array, c: PackedInt32Array) -> PackedInt32Array:
	var nb := c.size()
	for q in P:
		var k := _sg_key(o, q)
		if k < 0:
			continue
		var m: int = D.get(k, 0)
		if m == 0:
			continue
		for b in nb:
			if (m >> b) & 1:
				c[b] += 1
	return c


## Cible d'un ensemble de n sommets (c : contacts, c[0] avec la caisse fixe) : la plus touchée, si elle a au moins 1,5 fois
## plus de contacts que la caisse fixe et touche au moins la part minf des sommets ; 0 (reste sur la caisse) sinon.
static func _sup_pick(c: PackedInt32Array, allow: int, n: int, minf: float) -> int:
	var b := 0
	var bc := 0
	for i in range(1, c.size()):
		if (allow >> i) & 1 and c[i] > bc:
			bc = c[i]
			b = i
	return b if (b > 0 and bc >= 1.5 * c[0] and bc >= minf * n) else 0


## Cible de chaque triangle d'un maillage fixe (sommets P dans le repère du véhicule) : un morceau d'un seul tenant (sommets
## soudés au mm) part entier s'il tient dans la boîte de sa cible (ou si whole) ; une longue baguette qui court sur plusieurs
## ouvrants est coupée triangle par triangle. Vide si rien ne part.
static func _sup_mesh(D: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, nt: int, allow: int, boxes: Array, whole: bool, minf: float) -> PackedByteArray:
	var nv := P.size()
	var ntri := I.size() / 3
	var vm := PackedInt32Array()
	vm.resize(nv)
	var any := false
	for i in nv:
		var k := _sg_key(o, P[i])
		var m: int = int(D.get(k, 0)) if k >= 0 else 0
		vm[i] = m
		if m & allow:
			any = true
	if not any:
		return PackedByteArray()
	var par := PackedInt32Array()
	par.resize(nv)
	var pk := {}
	for i in nv:
		var q := P[i]
		var key := Vector3i(roundi(q.x * 1000.0), roundi(q.y * 1000.0), roundi(q.z * 1000.0))
		var j: int = pk.get(key, -1)
		if j < 0:
			pk[key] = i
			par[i] = i
		else:
			par[i] = j
	var wd := par.duplicate()
	for t in ntri:
		for e in 2:
			var a := I[t * 3]
			var b := I[t * 3 + 1 + e]
			while par[a] != a:
				par[a] = par[par[a]]
				a = par[a]
			while par[b] != b:
				par[b] = par[par[b]]
				b = par[b]
			if a != b:
				par[b] = a
	for i in nv:
		var r := i
		while par[r] != r:
			r = par[r]
		par[i] = r
	# Morceaux : sommets, contacts, boîte, triangles.
	var ci := {}
	var cn := PackedInt32Array()
	var cc: Array[PackedInt32Array] = []
	var cb: Array[AABB] = []
	var ct: Array[PackedInt32Array] = []
	var used := PackedByteArray()
	used.resize(nv)
	for t in ntri:
		for q in 3:
			used[I[t * 3 + q]] = 1
	for i in nv:
		if used[i] == 0:
			continue
		var r := par[i]
		var c: int = ci.get(r, -1)
		if c < 0:
			c = cn.size()
			ci[r] = c
			cn.append(0)
			var z := PackedInt32Array()
			z.resize(nt + 1)
			cc.append(z)
			cb.append(AABB(P[i], Vector3.ZERO))
			ct.append(PackedInt32Array())
		cn[c] += 1
		var m := vm[i]
		if m != 0:
			var a := cc[c]
			for b in nt + 1:
				if (m >> b) & 1:
					a[b] += 1
			cc[c] = a
		cb[c] = cb[c].expand(P[i])
	for t in ntri:
		var c: int = ci[par[I[t * 3]]]
		ct[c].append(t)
	var out := PackedByteArray()
	out.resize(ntri)
	var hit := false
	for c in cn.size():
		var a := cc[c]
		var bi := 0
		var bc := 0
		for i in range(1, nt + 1):
			if (allow >> i) & 1 and a[i] > bc:
				bc = a[i]
				bi = i
		if bi == 0:
			continue
		if whole or (boxes[bi] as AABB).grow(0.15).encloses(cb[c]):
			var L := _sup_pick(a, allow, cn[c], minf)
			if L > 0:
				hit = true
				for t in ct[c]:
					out[t] = L
			continue
		for t in ct[c]:
			var la := _sup_vl(vm[I[t * 3]], allow)
			var lb := _sup_vl(vm[I[t * 3 + 1]], allow)
			var lc := _sup_vl(vm[I[t * 3 + 2]], allow)
			var L := la if (la > 0 and (la == lb or la == lc)) else (lb if (lb > 0 and lb == lc) else 0)
			if L > 0:
				hit = true
				out[t] = L
		out = _sup_isle(ct[c], out, I, wd, vm)
	return out if hit else PackedByteArray()


## Îlot d'une baguette coupée resté sur la caisse au milieu de la part d'un seul ouvrant, qu'il touche partout : il part avec lui
## (ts : triangles du morceau, wd : sommet soudé de chaque sommet, vm : bits de contact).
static func _sup_isle(ts: PackedInt32Array, out: PackedByteArray, I: PackedInt32Array, wd: PackedInt32Array, vm: PackedInt32Array) -> PackedByteArray:
	var vt := {}
	for t in ts:
		for q in 3:
			var r := wd[I[t * 3 + q]]
			var a: PackedInt32Array = vt.get(r, PackedInt32Array())
			a.append(t)
			vt[r] = a
	var seen := {}
	for t0 in ts:
		if out[t0] != 0 or seen.has(t0):
			continue
		var isl := PackedInt32Array([t0])
		seen[t0] = true
		var nb := {}
		var vs := {}
		var i := 0
		while i < isl.size():
			var t := isl[i]
			i += 1
			for q in 3:
				var r := wd[I[t * 3 + q]]
				vs[r] = true
				for u: int in vt[r]:
					if out[u] != 0:
						nb[out[u]] = true
					elif not seen.has(u):
						seen[u] = true
						isl.append(u)
		if nb.size() != 1:
			continue
		var L: int = nb.keys()[0]
		var ok := true
		for r: int in vs:
			if not ((vm[r] >> L) & 1):
				ok = false
				break
		if ok:
			for t in isl:
				out[t] = L
	return out


## Cible d'un sommet : 0 s'il touche la caisse fixe, sinon la cible permise de plus petit numéro qu'il touche (-1 : aucune).
static func _sup_vl(m: int, allow: int) -> int:
	if m & 1:
		return 0
	var r := m & allow
	if r == 0:
		return -1
	var i := 1
	while not ((r >> i) & 1):
		i += 1
	return i


## Triangles tris d'une surface : maillage à part, sommets dans le repère du véhicule (xf) moins h (origine du nœud de la cible).
static func _sup_cut(arr: Array, tris: PackedInt32Array, xf: Transform3D, h: Vector3) -> ArrayMesh:
	var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
	var remap := PackedInt32Array()
	remap.resize(V.size())
	remap.fill(-1)
	var order := PackedInt32Array()
	var ix := PackedInt32Array()
	for t in tris:
		for q in 3:
			var v := I[t * 3 + q]
			if remap[v] < 0:
				remap[v] = order.size()
				order.append(v)
			ix.append(remap[v])
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	var pv := PackedVector3Array()
	for v in order:
		pv.append(xf * V[v] - h)
	out[Mesh.ARRAY_VERTEX] = pv
	if arr[Mesh.ARRAY_NORMAL] != null:
		var N: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var pn := PackedVector3Array()
		for v in order:
			pn.append((xf.basis * N[v]).normalized())
		out[Mesh.ARRAY_NORMAL] = pn
	if arr[Mesh.ARRAY_COLOR] != null:
		var C: PackedColorArray = arr[Mesh.ARRAY_COLOR]
		var pc := PackedColorArray()
		for v in order:
			pc.append(C[v])
		out[Mesh.ARRAY_COLOR] = pc
	for ch in [Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2]:
		if arr[ch] != null:
			var U: PackedVector2Array = arr[ch]
			var pu := PackedVector2Array()
			for v in order:
				pu.append(U[v])
			out[ch] = pu
	out[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
	return mesh


## Ce qui reste du maillage (mêmes sommets, triangles tris).
static func _sup_keep(arr: Array, tris: PackedInt32Array) -> ArrayMesh:
	var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
	var ix := PackedInt32Array()
	for t in tris:
		ix.append(I[t * 3])
		ix.append(I[t * 3 + 1])
		ix.append(I[t * 3 + 2])
	var a2 := arr.duplicate()
	a2[Mesh.ARRAY_INDEX] = ix
	a2[Mesh.ARRAY_TANGENT] = null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a2)
	return mesh


## Une pièce de carrosserie arrachée emporte ce qui y tient : phare ou feu avec pare-chocs, capot, coffre ou aile du même côté,
## rétroviseur avec sa porte. Rien ne reste accroché dans le vide (logement de phare ou rétroviseur sans tôle derrière).
func _carry_off(p: Dictionary, m: Node3D) -> void:
	if _sup_on:
		# Ce qui tient à la pièce (_support) part avec elle : pièces et feux portés, éteints, fils coupés.
		_carry(p)
		for q in _parts:
			if q.get("sup") == m and not q["done"]:
				q["done"] = true
				_drag.erase(q)
		for l in _lights:
			if l.get("host") == m and int(l["st"]) < 3:
				_light_carry(l, m)
	if not p.has("lo"):
		return
	var k: String = p["lo"]["k"]
	var c: Vector3 = (p["box"] as AABB).get_center()
	if k == "door":
		for q in _parts:
			if q["done"] or q.has("sup") or not String(q["key"]).begins_with("mir") or not is_instance_valid(q["m"]):
				continue
			if signf((q["p0"] as Vector3).x) != signf(c.x):
				continue
			q["done"] = true
			_drag.erase(q)
			(q["m"] as Node3D).reparent(m, true)
		return
	if k != "bump" and k != "hood" and k != "trunk" and k != "fender":
		return
	for lm in _lamps:
		var lmi: MeshInstance3D = lm["mi"]
		if _sup_on or lm.get("gone", false) or not is_instance_valid(lmi):
			continue
		var lf: bool = int(lm["sz"]) > 0
		var lx: float = float(lm["sx"])
		var lgo := false
		match k:
			"bump":
				lgo = (c.z > 0.0) == lf
			"hood":
				lgo = lf
			"trunk":
				lgo = not lf
			"fender":
				lgo = lf and lx == signf(c.x)
		if lgo:
			lm["gone"] = true
			lmi.reparent(m, true)
	for l in _lights:
		if l["bar"] or l.has("sup"):
			continue
		var p0: Vector3 = l["p0"]
		var front: bool = l["front"]
		var carried := false
		match k:
			"bump":
				carried = (c.z > 0.0) == front
			"hood":
				carried = front
			"trunk":
				carried = not front
			"fender":
				carried = front and signf(p0.x) == signf(c.x)
		if carried:
			_light_carry(l, m)


## Le bloc optique (ou son logement vide) part avec la pièce m ; ses fils sont coupés.
func _light_carry(l: Dictionary, m: Node3D) -> void:
	var mi: MeshInstance3D = l["mi"]
	var was_on: bool = not l["off"]
	var lens: MeshInstance3D = l.get("lens")
	if (lens == null or not is_instance_valid(lens)) and int(l["st"]) < 3:
		lens = _lens_copy(l, l["mat"] if was_on else CarMats.lens_dead(not l["tail"]))
		lens.global_transform = mi.global_transform
		lens.material_overlay = l.get("crk")
	if lens != null and is_instance_valid(lens):
		lens.reparent(m, true)
		lens.material_override = CarMats.lens_dead(not l["tail"])
	l.erase("lens")
	if l.has("wires"):
		for w in l["wires"]:
			if is_instance_valid(w):
				(w as Node).queue_free()
		l.erase("wires")
	l["st"] = 3
	l["off"] = true
	_flick.erase(l)
	mi.visible = false
	if was_on and lens != null:
		Fx.inst.bulb_pop(lens.global_position)
	Fx.inst.shards(mi.global_position, car.linear_velocity * 0.6, 6, _lens_col(l), 0.03)
	_dirty = true


## Rétroviseur arraché : la coque et le miroir (glace et bras sombres) tombent séparément, avec une vitesse un peu différente.
func _split_mirror(m: Node3D, kick: Vector3) -> void:
	var face: Node3D = null
	for c in m.get_children():
		if String(c.name).contains("__dark__"):
			face = c
	if face == null or m.get_child_count() < 2 or Fx.inst == null:
		return
	var g := Node3D.new()
	g.name = "miroir"
	m.get_parent().add_child(g)
	g.global_transform = m.global_transform
	face.reparent(g, true)
	var k := kick * 0.7 if kick != Vector3.ZERO else Vector3(car.linear_velocity.x * 0.5, 2.0, car.linear_velocity.z * 0.5)
	Fx.inst.add_debris(g, 0.05, car.linear_velocity, false, k + Vector3(randf_range(-1.8, 1.8), randf_range(0.0, 1.5), randf_range(-1.8, 1.8)))
	Fx.inst.shards(g.global_position, car.linear_velocity * 0.5, 5, Color(0.55, 0.68, 0.75, 0.9), 0.03)


## Premier stade d'une pièce fixée : elle se tord ou se rabat.
func _bend_part(p: Dictionary) -> void:
	Diag.car(car, "pièce pliée")
	var m: Node3D = p["m"]
	_shadow_on(m)
	var key: String = p["key"]
	var sx := signf((p["p0"] as Vector3).x + 1e-4)
	if key.begins_with("mir"):
		m.rotation = Vector3(randf_range(-0.15, 0.15), sx * randf_range(0.7, 1.1), -sx * randf_range(0.1, 0.35))
	elif key == "exh":
		m.rotation.x = randf_range(0.25, 0.45)
		p["dp"] = Vector3(0.0, -0.05, 0.0)
		p["drag"] = Vector3(0.0, 0.0, -0.12)
		_drag.append(p)
	elif key == "ant":
		m.rotation = Vector3(randf_range(-0.7, 0.7), 0.0, randf_range(-0.6, 0.6))
	elif key == "grille":
		m.rotation = Vector3(randf_range(0.08, 0.2), 0.0, randf_range(-0.08, 0.08))
		p["dp"] = Vector3(0.0, -0.02, -0.03)
	else:
		m.rotation = Vector3(randf_range(-0.12, 0.12), randf_range(-0.12, 0.12), randf_range(-0.12, 0.12))
	_dirty = true


## Pare-chocs qui se décroche d'un côté : il pivote autour de l'autre bout et racle le sol.
func _hang_bumper(p: Dictionary) -> void:
	Diag.car(car, "pare-chocs pendant")
	_bumper_core(p)
	var m: Node3D = p["m"]
	_shadow_on(m)
	var bb: AABB = p.get("bb", AABB())
	var hw := maxf(0.3, bb.size.x * 0.5)
	var s: float = p["lo"]["s"]
	var hinge := Node3D.new()
	hinge.name = "charniere"
	m.get_parent().add_child(hinge)
	hinge.position = m.position + Vector3(-s * hw, 0.0, 0.0)
	p["h0"] = (p["p0"] as Vector3) + Vector3(-s * hw, 0.0, 0.0)
	m.reparent(hinge, true)
	p["hinge"] = hinge
	p["hw"] = hw
	# Angle maximal : le bout libre touche le sol.
	var y := (p["p0"] as Vector3).y + bb.position.y
	p["amax"] = asin(clampf((y - 0.03) / (2.0 * hw), 0.02, 0.9))
	p["drag"] = Vector3(s * 2.0 * hw, bb.position.y, 0.0)
	_drag.append(p)


## Ce qu'on voit derrière un pare-chocs qui se décroche (photos de chocs de coin) : l'absorbeur en mousse claire, déchiré
## aux bouts, puis la poutre de renfort en acier sombre, plus en retrait. Deux boîtes dans le repère du véhicule, avec le matériau
## des pièces fixes (elles suivent les bosses de la tôle) ; la poutre prend une flexion.
func _bumper_core(p: Dictionary) -> void:
	if p.has("core"):
		return
	var bb: AABB = p.get("bb", AABB())
	if bb.size == Vector3.ZERO:
		return
	var m: Node3D = p["m"]
	var par: Node = (p["hinge"] as Node).get_parent() if p.has("hinge") else m.get_parent()
	var c: Vector3 = (p["p0"] as Vector3) + bb.get_center()
	var sg := signf((p["p0"] as Vector3).z + 1e-4)
	var sz := bb.size
	var core := Node3D.new()
	core.name = "noyau"
	par.add_child(core)
	var fs := Vector3(sz.x * 0.86, maxf(0.06, sz.y * 0.5), minf(0.16, maxf(0.06, sz.z * 0.3)))
	var mf := MeshInstance3D.new()
	mf.mesh = _box_at(c + Vector3(0.0, sz.y * 0.04, -sg * sz.z * 0.12), fs)
	mf.material_override = _part_mat(_core_mat(true))
	core.add_child(mf)
	var mb := MeshInstance3D.new()
	mb.mesh = _box_at(c + Vector3(0.0, 0.0, -sg * (sz.z * 0.12 + fs.z * 0.5 + 0.03)), Vector3(sz.x * 0.94, maxf(0.05, sz.y * 0.22), 0.06))
	mb.material_override = _part_mat(_core_mat(false))
	core.add_child(mb)
	p["core"] = core


## Boîte de taille size centrée en c, avec les sommets déjà dans le repère du véhicule (le shader des pièces déforme
## d'après la position du sommet : le maillage ne doit pas être déplacé par son nœud).
static func _box_at(c: Vector3, size: Vector3) -> ArrayMesh:
	var bm := BoxMesh.new()
	bm.size = size
	var arr := bm.get_mesh_arrays()
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	for i in v.size():
		v[i] += c
	arr[Mesh.ARRAY_VERTEX] = v
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return am


static var _core_m := {}
static func _core_mat(foam: bool) -> StandardMaterial3D:
	if not _core_m.has(foam):
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.5, 0.48, 0.43) if foam else Color(0.07, 0.07, 0.075)
		m.roughness = 0.95 if foam else 0.5
		m.metallic = 0.0 if foam else 0.7
		_core_m[foam] = m
	return _core_m[foam]


## Gros choc sur le capot ou le coffre (gravité sev) : parfois il se déverrouille et s'ouvre en grand (le vent l'arrache
## dès que la voiture roule), parfois il se plie en deux ; sinon il prend seulement du jeu, puis pend (voir _check_parts).
func _panel_roll(p: Dictionary, sev: float) -> void:
	var k: String = p["lo"]["k"]
	if (k != "hood" and k != "trunk") or p.get("ev", "") != "" or sev < PANEL_EV_S:
		return
	if randf() > clampf((sev - 8.0) / 32.0, 0.3, 0.95):
		return
	_panel_event(p, "pop" if (randf() < 0.5 or float(p["len"]) < 0.4) else "fold")   # une trappe verticale ne se plie pas


## mode "pop" : le panneau saute en grand sur sa charnière, rebondit, vibre, puis est arraché par le vent ;
## mode "fold" : il se plie en travers (un pli net au milieu, un second en sens inverse, la tôle en accordéon).
func _panel_event(p: Dictionary, mode: String) -> void:
	Diag.car(car, "panneau " + mode)
	var lo: Dictionary = p["lo"]
	var sg := 1.0 if lo["k"] == "hood" else -1.0       # le capot est devant la charnière (+z), le coffre derrière (-z)
	p["ev"] = mode
	_carry(p)
	_shadow_on(p["m"])
	lo["gap"] = true
	lo["on"] = true
	_reveal_hid(p, false)
	_reveal_engine(p)
	lo["t"] = randf() * 6.0
	if not _loose.has(p):
		_loose.append(p)
	p["t_lo"] = Car.sim_t                               # il reste en place jusqu'au choc suivant : on le voit
	if mode == "pop":
		lo["ang"] = float(lo.get("cur", lo["b"]))
		lo["angv"] = randf_range(7.0, 10.0)
		lo["open"] = randf_range(0.95, 1.3)
		lo["tear_t"] = Car.sim_t + randf_range(0.4, 1.4)
		lo["tear"] = randf() < 0.8
	else:
		var ln := float(p["len"])
		lo["fz"] = sg * ln * randf_range(0.42, 0.58)
		lo["fa"] = randf_range(0.75, 1.25)
		lo["fz2"] = sg * ln * randf_range(0.2, 0.3)
		lo["fa2"] = -randf_range(0.4, 0.7) * float(lo["fa"])
		lo["fc"] = 0.0
	if Fx.inst:
		var m: Node3D = p["m"]
		var nw := car.global_basis.z * sg
		Fx.inst.tear(m.global_position + nw * 0.4 + Vector3.UP * 0.3, Vector3(nw.x, 0.0, nw.z).normalized(), 0.8, car.paint_color)
		if Car.sim_t - _tear_t > 0.15:
			_tear_t = Car.sim_t
			Sound.tear(m.global_position, 1.0)
	_dirty = true


## Capot ou coffre arraché par le vent : il part en l'air, un peu vers l'avant (capot) ou l'arrière (coffre).
func _launch_panel(p: Dictionary) -> void:
	var sg := 1.0 if p["lo"]["k"] == "hood" else -1.0
	var b := car.global_basis
	_drop_part(p, car.linear_velocity * 0.6 + b.z * sg * randf_range(0.5, 4.0) + b.x * randf_range(-2.5, 2.5) + Vector3.UP * randf_range(4.5, 7.0))


## Roue arrachée : elle part en roulant, dans la direction du choc (n vers l'intérieur, repère du
## véhicule) et d'autant plus vite que la variation de vitesse dv (m/s) de la voiture est grande.
func on_lose_wheel(k: int, n := Vector3.ZERO, dv := 0.0) -> void:
	Diag.car(car, "roue perdue")
	var w: Dictionary = car.wheels[k]
	var nodes: Array = w["nodes"]
	if nodes.is_empty():
		return
	var piv: Node3D = nodes.pop_front()
	_hub_stub(piv, float(w["side"]))
	var kick := Vector3.ZERO
	if dv > 0.0:
		var pos := piv.global_position
		var nw := car.global_basis * n
		var out := Vector3(-nw.x, 0.0, -nw.z).normalized() if Vector2(nw.x, nw.z).length() > 0.1 else Vector3.UP
		kick = _kick(n, dv, 1.1)
		Fx.inst.tear(pos, out, 1.1, Color(0.1, 0.1, 0.1))
	Fx.inst.add_debris(piv, car.wr, car.linear_velocity, true, kick)


## Pneu qui éclate (lv 1) ou se déchire et quitte la jante (lv 2) : lambeaux de caoutchouc ;
## il reste des bouts de pneu accrochés à la jante, qui tournent avec elle.
func on_tire(k: int, lv: int) -> void:
	Diag.car(car, "pneu")
	if Fx.inst == null:
		return
	var w: Dictionary = car.wheels[k]
	var wp := car.global_transform * Vector3(float(w["x"]), car.wr, float(w["z"]))
	Fx.inst.rubber(wp, car.linear_velocity, lv >= 2)
	if lv < 2 or Quality.level() == 0:
		return
	var nodes: Array = w["nodes"]
	if nodes.is_empty():
		return
	var spn := (nodes[0] as Node3D).get_child(0) as Node3D
	if spn == null:
		return
	for i in 3:
		var strip := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(car.ww * randf_range(0.5, 0.9), 0.025, car.wr * randf_range(0.35, 0.7))
		strip.mesh = bm
		strip.material_override = CarMats.vrub()
		var a := randf() * TAU
		strip.position = Vector3(0.0, sin(a), cos(a)) * car.wr * 0.72
		strip.rotation = Vector3(-a + randf_range(-0.5, 0.5), 0.0, randf_range(-0.3, 0.3))
		spn.add_child(strip)


func on_die() -> void:
	Diag.car(car, "détruite")
	_dead_t = Car.sim_t
	_glass_all_t = Car.sim_t + randf_range(1.2, 2.6)


# ================================================================ phares et feux

func _new_light(mi: MeshInstance3D, front: bool, bar: bool, tail: bool) -> void:
	var l := {"mi": mi, "front": front, "off": false, "p0": mi.position, "ld": 0.0, "st": 0,
		"bar": bar, "tail": tail, "mat": mi.material_override}
	_lights.append(l)


## Dégâts locaux des phares : seuls ceux proches du point d'impact prennent (choc d'angle :
## un seul phare). Les dégâts de la zone entière finissent aussi par les casser.
func _hurt_lights(lp: Vector3, d: float) -> void:
	for l in _lights:
		if int(l["st"]) >= 3:
			continue
		var p0: Vector3 = l["p0"]
		var dd := Vector2(lp.x - p0.x, (lp.z - p0.z) * 0.8).length()
		var w := clampf(1.25 - dd / 0.95, 0.0, 1.0)
		l["ld"] = float(l["ld"]) + d * 1.5 * w
		var lv := maxf(float(l["ld"]), float(car.zd[0 if l["front"] else 1]) * 0.42 * (0.6 + 0.4 * w))
		if lv >= L_TORN:
			_light_torn(l)
		elif lv >= L_LOOSE:
			if int(l["st"]) < 2:
				_light_loose(l)
		elif lv >= L_CRACK and int(l["st"]) < 2:
			_light_crack(l, clampf((lv - L_CRACK) / (L_LOOSE - L_CRACK), 0.0, 1.0), lp)


## Verre fêlé : étoile de fissures autour du point le plus proche du choc ; parfois un sursaut.
func _light_crack(l: Dictionary, k: float, lp: Vector3) -> void:
	Diag.car(car, "phare fêlé")
	var mi: MeshInstance3D = l["mi"]
	var cm: ShaderMaterial = l.get("crk")
	if cm == null:
		cm = ShaderMaterial.new()
		cm.shader = preload("res://shaders/car_lamp_crack.gdshader")
		var hs := _lens_half(mi.mesh)
		var p0: Vector3 = l["p0"]
		cm.set_shader_parameter("imp", Vector2(clampf((lp.x - p0.x) * 0.3, -hs.x * 0.7, hs.x * 0.7) + randf_range(-0.3, 0.3) * hs.x, randf_range(-0.5, 0.5) * hs.y))
		cm.set_shader_parameter("seed", randf() * 40.0)
		l["crk"] = cm
		if not l["bar"]:
			mi.material_overlay = cm
		l["st"] = maxi(int(l["st"]), 1)
		Fx.inst.shards(mi.global_position, car.linear_velocity * 0.6, 4, _lens_col(l), 0.025)
		if randf() < 0.5 and not l["off"]:
			_flicker(l, randf_range(0.15, 0.5), false)
	var a0: Variant = cm.get_shader_parameter("amt")
	cm.set_shader_parameter("amt", maxf(float(a0) if a0 != null else 0.0, 0.25 + k * 0.75))


## Bloc optique décroché : il pend devant son logement, clignote, puis s'éteint.
func _light_loose(l: Dictionary) -> void:
	Diag.car(car, "phare décroché")
	l["st"] = 2
	if l["bar"]:
		_flicker(l, randf_range(0.5, 1.5), true)
		return
	var mi: MeshInstance3D = l["mi"]
	var lens := _lens_copy(l, l["mat"])
	if not l.has("crk"):
		_light_crack(l, 1.0, _last_lp)
		mi.material_overlay = null
	var cm: ShaderMaterial = l["crk"]
	cm.set_shader_parameter("amt", 1.0)
	lens.material_overlay = cm
	var fz := signf((l["p0"] as Vector3).z)
	var hs := _lens_half(mi.mesh)
	l["lo"] = Vector3(randf_range(-0.03, 0.03), -hs.y * 1.8 - 0.04, fz * (hs.z + 0.03))
	l["rx"] = fz * randf_range(0.35, 0.7)
	l["rz"] = randf_range(-0.35, 0.35)
	lens.rotation = Vector3(l["rx"], 0.0, l["rz"])
	l["lens"] = lens
	_socket(l)
	_wires_make(l, hs)
	Fx.inst.shards(mi.global_position, car.linear_velocity * 0.6, 8, _lens_col(l), 0.03)
	_flicker(l, randf_range(0.7, 2.4), true)
	_dirty = true


## Fils du bloc qui pend : un ou deux brins noirs entre le logement et le bloc (un seul en Low). Ils se tendent et
## se balancent avec lui (_wires_upd), puis restent pendus au logement quand le bloc est arraché.
func _wires_make(l: Dictionary, hs: Vector3) -> void:
	var mi: MeshInstance3D = l["mi"]
	var ws: Array[MeshInstance3D] = []
	for i in (1 if Quality.level() == 0 else 2):
		var w := MeshInstance3D.new()
		w.name = "fil"
		w.mesh = _wire_mesh()
		w.material_override = CarMats.vrub() if i == 0 else _wire_mat()
		w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.get_parent().add_child(w)
		ws.append(w)
	l["wires"] = ws
	l["wh"] = hs
	l["wcut"] = false
	_wires_upd(l)


static var _wire_c: StandardMaterial3D
static func _wire_mat() -> StandardMaterial3D:
	if _wire_c == null:
		_wire_c = StandardMaterial3D.new()
		_wire_c.albedo_color = Color(0.5, 0.12, 0.06)
		_wire_c.roughness = 0.6
	return _wire_c


static var _wire_m: CylinderMesh
static func _wire_mesh() -> CylinderMesh:
	if _wire_m == null:
		_wire_m = CylinderMesh.new()
		_wire_m.top_radius = 0.01
		_wire_m.bottom_radius = 0.01
		_wire_m.height = 1.0
		_wire_m.radial_segments = 4
		_wire_m.rings = 0
		_wire_m.cap_top = false
		_wire_m.cap_bottom = false
	return _wire_m


## Place les brins : accrochés au logement (p0 déplacé avec la tôle) et au bloc ; bloc arraché : ils pendent, courts.
func _wires_upd(l: Dictionary) -> void:
	if not l.has("wires"):
		return
	# Le support peut avoir disparu avec un débris avant la fin de la manche.
	if not is_instance_valid(l["mi"]):
		for wire in l["wires"]:
			if is_instance_valid(wire):
				wire.queue_free()
		l.erase("wires")
		return
	var hs: Vector3 = l["wh"]
	var mi: MeshInstance3D = l["mi"]
	var fz := signf((l["p0"] as Vector3).z + 1e-4)
	var ws: Array = l["wires"]
	var live := is_instance_valid(l.get("lens"))
	var lens: Node3D = l["lens"] if live else null
	for i in ws.size():
		if not is_instance_valid(ws[i]):
			continue
		var w: MeshInstance3D = ws[i]
		var sx := (-1.0 if i == 0 else 1.0) * hs.x * 0.45
		var a := mi.position + mi.basis * Vector3(sx, -hs.y * 0.3, fz * hs.z * 0.4)
		var b: Vector3
		if live:
			b = lens.position + lens.basis * Vector3(sx * 0.8, hs.y * 0.75, fz * hs.z * 0.2)
		else:
			var sw := 0.02 * sin(Car.sim_t * 6.0 + float(i) * 2.0)
			b = a + Vector3(sx * 0.3 + sw, -0.13 - 0.05 * float(i), fz * 0.04)
		var d := b - a
		var ln := d.length()
		if ln < 0.003:
			continue
		var y := d / ln
		var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
		w.transform = Transform3D(Basis(x, y * ln, x.cross(y)), (a + b) * 0.5)


## Bloc optique arraché : il part en débris, éclats de verre et de plastique, l'ampoule claque ;
## il reste le logement vide.
func _light_torn(l: Dictionary) -> void:
	Diag.car(car, "phare arraché")
	var was_on: bool = not l["off"]
	var st := int(l["st"])
	l["st"] = 3
	l["off"] = true
	_flick.erase(l)
	var mi: MeshInstance3D = l["mi"]
	var lens: MeshInstance3D = l.get("lens")
	if lens == null or not is_instance_valid(lens):
		lens = _lens_copy(l, l["mat"])
		lens.position = mi.position
		lens.rotation = mi.rotation
	lens.material_override = CarMats.lens_dead(not l["tail"])
	lens.material_overlay = l.get("crk")
	l.erase("lens")
	var pos := lens.global_position
	l.erase("lens")
	Fx.inst.add_debris(lens, 0.05, car.linear_velocity, false, _kick(_last_n, _last_dv, 0.8) if _last_dv > 0.0 else Vector3.ZERO)
	if l["bar"]:
		mi.visible = false
	elif st < 2:
		_socket(l)
	if not l["bar"] and not l.has("wires"):
		_wires_make(l, _lens_half(mi.mesh))      # arraché d'un coup : deux bouts de fils pendent quand même
	_wires_upd(l)
	var cv := car.linear_velocity * 0.6
	Fx.inst.shards(pos, cv, 14 if Quality.level() == 0 else 22, _lens_col(l), 0.035)
	Fx.inst.shards(pos, cv, 6, Color(0.08, 0.08, 0.085, 1.0), 0.05)
	if was_on:
		Fx.inst.bulb_pop(pos)
	_dirty = true


## Copie du bloc optique (même maillage), placée au même endroit, avec le matériau mat.
func _lens_copy(l: Dictionary, mat: Material) -> MeshInstance3D:
	var mi: MeshInstance3D = l["mi"]
	var c := MeshInstance3D.new()
	c.name = "optique"
	c.mesh = mi.mesh
	c.material_override = mat
	c.cast_shadow = mi.cast_shadow
	mi.get_parent().add_child(c)
	c.transform = mi.transform
	return c


## Le bloc d'origine devient le logement vide (cavité sombre, réflecteur, éclats sur le bord).
func _socket(l: Dictionary) -> void:
	Diag.car(car, "logement de phare")
	var mi: MeshInstance3D = l["mi"]
	var hs := _lens_half(mi.mesh)
	var sm := ShaderMaterial.new()
	sm.shader = preload("res://shaders/car_socket.gdshader")
	sm.set_shader_parameter("hs", hs)
	sm.set_shader_parameter("fz", signf((l["p0"] as Vector3).z + 1e-4))
	sm.set_shader_parameter("rnd", _lens_round(mi.mesh))
	sm.set_shader_parameter("depth", clampf(maxf(hs.x, hs.y) * 1.3, 0.08, 0.18))
	sm.set_shader_parameter("seed", randf() * 20.0)
	if l["tail"]:
		sm.set_shader_parameter("refl", Color(0.45, 0.1, 0.08))
		sm.set_shader_parameter("lens", Color(0.6, 0.06, 0.05))
	mi.material_override = sm
	mi.material_overlay = null
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Le phare clignote pendant dur secondes ; puis il s'éteint si die, sinon il se rallume.
func _flicker(l: Dictionary, dur: float, die: bool) -> void:
	l["ft"] = Car.sim_t + dur
	l["fn"] = 0.0
	l["fd"] = die
	if not _flick.has(l):
		_flick.append(l)


func _update_flicker() -> void:
	var t := Car.sim_t
	for i in range(_flick.size() - 1, -1, -1):
		var l := _flick[i]
		var tgt: MeshInstance3D = l.get("lens", l["mi"])
		if not is_instance_valid(tgt):
			_flick.remove_at(i)
			continue
		if t >= float(l["ft"]):
			_flick.remove_at(i)
			var dead: bool = l["fd"] or not car.alive
			l["off"] = dead
			tgt.material_override = CarMats.lens_dead(not l["tail"]) if dead else l["mat"]
			continue
		if t >= float(l["fn"]):
			var on := randf() < 0.45
			l["fn"] = t + randf_range(0.03, 0.16)
			l["off"] = not on
			tgt.material_override = l["mat"] if on else CarMats.lens_dead(not l["tail"])


static func _lens_half(mesh: Mesh) -> Vector3:
	var bb := mesh.get_aabb()
	return Vector3(maxf(absf(bb.position.x), absf(bb.end.x)), maxf(absf(bb.position.y), absf(bb.end.y)), maxf(absf(bb.position.z), absf(bb.end.z)))


## Bloc rond (cylindre) ou rectangulaire : un bloc rectangulaire a des sommets dans les coins.
static func _lens_round(mesh: Mesh) -> bool:
	if _lens_info.has(mesh):
		return _lens_info[mesh]
	var hs := _lens_half(mesh)
	var rnd := true
	var arr := mesh.surface_get_arrays(0)
	for v: Vector3 in arr[Mesh.ARRAY_VERTEX]:
		if absf(v.x) > hs.x * 0.86 and absf(v.y) > hs.y * 0.86:
			rnd = false
			break
	_lens_info[mesh] = rnd
	return rnd


func _lens_col(l: Dictionary) -> Color:
	return Color(0.75, 0.12, 0.08, 0.95) if l["tail"] else Color(0.86, 0.88, 0.9, 0.9)


# ================================================================ animation et feu

func _physics_process(dt: float) -> void:
	if car == null or Fx.inst == null:
		return
	var t := Car.sim_t
	if _glass_all_t > 0.0 and t >= _glass_all_t:
		_glass_all_t = -1.0
		for z in 4:
			glass(z, 1.0)
		Sound.crash(6.0, car.global_position, false)
	_animate_loose(dt)
	_drag_sparks(dt)
	_emit(dt, t)


func _process(_dt: float) -> void:
	if not _flick.is_empty():
		_update_flicker()
	if _dirty:
		_push()
	# Suie autour du moteur en feu.
	if absf(_soot - _soot_sent) > 0.03:
		_soot_sent = _soot
		paint.set_shader_parameter("soot", _soot)
	# Lumières des feux de cette voiture (Fx les place après toutes les voitures).
	var fx := Fx.inst
	if fx and (_burn_g > 0.05 or _fire_on):
		var o := car.get_global_transform_interpolated().origin
		if _burn_g > 0.05:
			fx.burning.append({"pos": o + Vector3.UP * (_top + 0.6), "power": _burn_g})
		if _fire_on:
			fx.fire_light(o + Vector3.UP * 1.2, 1.6 if car.alive else 2.2)


func _animate_loose(dt: float) -> void:
	if _loose.is_empty() and _lights.is_empty():
		return
	var lv := car.linear_velocity
	var sp := Vector2(lv.x, lv.z).length()
	var kk := minf(1.0, sp / 8.0 + 0.25)
	for p in _loose:
		if p["done"]:
			continue
		var L: Dictionary = p["lo"]
		L["t"] = float(L["t"]) + dt
		var k: String = L["k"]
		var m: Node3D = p["m"]
		var s: float = L.get("s", 1.0)
		if not L.get("on", false):
			# Jeu ouvert : le panneau dépasse un peu, immobile (il vibre à peine en roulant).
			var g := 0.03 + 0.008 * sin(float(L["t"]) * 31.0) * minf(1.0, sp / 15.0)
			match k:
				"hood":
					m.rotation.x = -g
				"trunk":
					m.rotation.x = g * 0.8
				"door":
					m.rotation.y = -s * g
				"fender":
					m.rotation.y = s * g * 0.6
			continue
		if p.get("ev", "") != "":
			_animate_panel_event(p, L, k, m, dt, sp, kk)
			continue
		var a: float = float(L["b"]) + float(L["a"]) * sin(float(L["t"]) * float(L["f"])) * kk
		match k:
			"hood":
				# Le vent soulève le capot jusqu'à le plaquer devant le pare-brise ; il se tord.
				var lift := clampf((sp - 7.0) / 15.0, 0.0, 1.0)
				var tgt := a + lift * 1.45 + lift * 0.12 * sin(float(L["t"]) * 17.0)
				L["cur"] = lerpf(float(L.get("cur", a)), tgt, minf(1.0, dt * 4.0))
				m.rotation.x = -float(L["cur"])
				m.rotation.z = s * 0.06 * (1.0 + lift)
				if lift > 0.95 and sp > 20.0 and randf() < dt * 0.25 and float(L["t"]) > 3.0:
					_drop_part(p)
			"trunk":
				m.rotation.x = a
			"door":
				m.rotation.y = -s * a
			"fender":
				m.rotation.y = s * a
			"bump":
				if p.has("hinge"):
					(p["hinge"] as Node3D).rotation.z = -s * minf(a, float(p["amax"]))
			_:
				m.rotation.z = s * a
	# Blocs optiques qui pendent : ils se balancent.
	for l in _lights:
		if l.has("lens") and is_instance_valid(l["lens"]):
			var ln: Node3D = l["lens"]
			ln.rotation.x = float(l["rx"]) + 0.15 * sin(Car.sim_t * 9.0 + float(l["rz"]) * 7.0) * kk
			ln.rotation.z = float(l["rz"]) + 0.1 * sin(Car.sim_t * 7.0) * kk
			_wires_upd(l)
		elif l.has("wires"):
			_wires_upd(l)


## Capot ou coffre déverrouillé (pop) ou plié (fold) par un gros choc (voir _panel_event).
func _animate_panel_event(p: Dictionary, L: Dictionary, k: String, m: Node3D, dt: float, sp: float, kk: float) -> void:
	var sg := 1.0 if k == "hood" else -1.0
	var t := float(L["t"])
	if p["ev"] == "pop":
		# Ressort amorti : il saute à son angle d'ouverture, rebondit un peu, puis vibre ; le vent le pousse encore.
		var lift := clampf((sp - 7.0) / 15.0, 0.0, 1.0) if k == "hood" else 0.0
		var acc := (float(L["open"]) + lift * 0.3 - float(L["ang"])) * 120.0 - float(L["angv"]) * 9.0
		L["angv"] = float(L["angv"]) + acc * dt
		L["ang"] = float(L["ang"]) + float(L["angv"]) * dt
		m.rotation.x = -sg * (float(L["ang"]) + 0.03 * sin(t * 15.0) * kk)
		m.rotation.z = float(L.get("s", 1.0)) * 0.05 * (1.0 + lift)
		if L["tear"] and Car.sim_t >= float(L["tear_t"]) and sp > 4.0:
			_launch_panel(p)
	else:
		# Le pli s'ouvre d'un coup, puis le panneau reste calé, à peine soulevé.
		var fc := float(L["fc"])
		if fc < 1.0:
			fc = minf(1.0, lerpf(fc, 1.0, minf(1.0, dt * 12.0)) + dt * 0.4)
			L["fc"] = fc
			var pf := Vector4(float(L["fz"]), float(L["fa"]) * fc, float(L["fz2"]), float(L["fa2"]) * fc)
			(p["mi"] as MeshInstance3D).set_instance_shader_parameter("pfold", pf)
			_fold_kids(p, pf)
		m.rotation.x = -sg * (0.09 + 0.015 * sin(t * 9.0) * kk)
		m.rotation.z = float(L.get("s", 1.0)) * 0.04


## Pièces qui traînent par terre : étincelles au point de contact.
func _drag_sparks(dt: float) -> void:
	if car.arena == null:
		return
	var lv := car.linear_velocity
	var sp := lv.length()
	if sp < 2.5:
		return
	_rim_sparks(dt, lv, sp)
	if _drag.is_empty():
		return
	for p in _drag:
		var nd: Node3D = p.get("hinge", p["m"])
		if not is_instance_valid(nd) or not nd.is_inside_tree():
			continue
		var wp := nd.global_transform * (p["drag"] as Vector3)
		if wp.y - car.arena.height_at(wp.x, wp.z) > 0.09:
			continue
		if car.is_player:
			Sound.scrape(sp * 0.7)      # le raclement s'entend tant que la pièce touche le sol
		if randf() < dt * sp * 2.2:
			Fx.inst.scrape(wp, -lv / sp, sp, true)


## Pneu arraché : la jante nue racle le sol (étincelles au ras du sol, bruit métallique).
func _rim_sparks(dt: float, lv: Vector3, sp: float) -> void:
	for k in car.wheels.size():
		if car.lost[k] or car.tf[k] < 2:
			continue
		var w: Dictionary = car.wheels[k]
		if float(w["pen"]) <= -0.99:
			continue
		var wp := car.global_transform * Vector3(float(w["x"]), 0.0, float(w["z"]))
		if car.is_player and k == 0:
			Sound.scrape(sp * 0.5)
		if randf() < dt * sp * 1.6:
			Fx.inst.scrape(wp, -lv / sp, sp, true)


## Moyeu et disque de frein qui restent à la place d'une roue arrachée (visibles dans le passage de roue).
func _hub_stub(piv: Node3D, side: float) -> void:
	var st := Node3D.new()
	st.position = piv.position
	st.rotation = Vector3(0.0, piv.rotation.y, piv.rotation.z)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.32, 0.31, 0.3)
	mat.metallic = 0.85
	mat.roughness = 0.45
	var dm := CylinderMesh.new()
	dm.top_radius = car.wr * 0.5
	dm.bottom_radius = car.wr * 0.5
	dm.height = 0.025
	dm.radial_segments = 20
	var disc := MeshInstance3D.new()
	disc.mesh = dm
	disc.material_override = mat
	disc.rotation.z = PI * 0.5
	disc.position.x = -side * 0.02
	st.add_child(disc)
	var hm := CylinderMesh.new()
	hm.top_radius = car.wr * 0.2
	hm.bottom_radius = car.wr * 0.2
	hm.height = 0.12
	hm.radial_segments = 12
	var hub := MeshInstance3D.new()
	hub.mesh = hm
	hub.material_override = mat
	hub.rotation.z = PI * 0.5
	hub.position.x = side * 0.04
	st.add_child(hub)
	for i in 5:
		var a := TAU * i / 5.0
		var sm := CylinderMesh.new()
		sm.top_radius = 0.011
		sm.bottom_radius = 0.011
		sm.height = 0.05
		sm.radial_segments = 5
		var stud := MeshInstance3D.new()
		stud.mesh = sm
		stud.material_override = mat
		stud.rotation.z = PI * 0.5
		stud.position = Vector3(side * 0.1, sin(a), cos(a)) * Vector3(1.0, car.wr * 0.13, car.wr * 0.13)
		st.add_child(stud)
	car.add_child(st)


func _emit(dt: float, t: float) -> void:
	var fx := Fx.inst
	var xf := car.global_transform
	var vel := car.linear_velocity
	var alive := car.alive
	var hp := car.hp
	var td := t - _dead_t
	var k60 := dt * 60.0     # le jeu web tire au sort une fois par image (60 i/s)

	# Petites flammes sous le capot, et en HQ des braises qui s'envolent.
	_fire_on = (hp < 12.0) if alive else (td < 9.0)
	if _fire_on:
		var fr := (12.0 - hp) / 12.0 * 0.55 if alive else 0.8
		if randf() < fr * k60:
			var fp := xf * (_eng + Vector3(randf_range(-0.3, 0.3), 0.1, randf_range(-0.3, 0.3)))
			fx.fire.emit(fp,
				Vector3(vel.x * 0.4 + randf_range(-0.3, 0.3), randf_range(1.5, 3.5), vel.z * 0.4 + randf_range(-0.3, 0.3)),
				randf_range(0.35, 0.7), randf_range(0.35, 0.6), 1.0, Color(1.0, randf_range(0.4, 0.7), 0.1, 1.0), -1.2)
			if _hq and randf() < 0.4:
				fx.spark.emit(fp + Vector3(randf_range(-0.3, 0.3), 0.3, randf_range(-0.3, 0.3)),
					Vector3(randf_range(-0.6, 0.6), randf_range(1.5, 3.5), randf_range(-0.6, 0.6)),
					randf_range(0.8, 1.6), randf_range(0.04, 0.07), 0.0, Color(1.0, 0.55, 0.15, 1.0), -0.6)

	# Fumée moteur : vapeur claire, puis noire quand le moteur est en train de lâcher.
	var sm := 16.0 if not alive else ((55.0 - hp) / 55.0 * 14.0 if hp < 55.0 else (4.0 if float(car.zd[0]) > 60.0 else 0.0))
	_s_acc += sm * dt
	var n := 0
	while _s_acc >= 1.0 and n < 6:
		n += 1
		_s_acc -= 1.0
		var steam := alive and hp >= 55.0
		var dk := 0.07 if not alive else (0.85 if steam else lerpf(0.7, 0.12, (55.0 - hp) / 55.0))
		fx.smoke.emit(xf * (_eng + Vector3(randf_range(-0.3, 0.3), 0.0, randf_range(-0.3, 0.3))),
			Vector3(vel.x * 0.3 + randf_range(-0.3, 0.3), randf_range(1.0, 2.2), vel.z * 0.3 + randf_range(-0.3, 0.3)),
			randf_range(1.6, 2.8), 0.5, 2.4, Color(dk, dk, dk * 0.96, 0.35 if steam else 0.6), -0.35)

	# Feu moteur : moteur presque mort, gros choc de face, ou épave (45 s).
	if (not alive and td < 45.0) or (alive and (hp < 10.0 or t < _ef_t)):
		_soot = minf(1.0, _soot + dt * (0.06 if alive else 0.1))
		_f_acc += (((10.0 - hp) * 1.05 + 2.5 if hp < 10.0 else 9.0) if alive else 26.0) * dt
		n = 0
		while _f_acc >= 1.0 and n < 6:
			n += 1
			_f_acc -= 1.0
			fx.fire.emit(xf * (_eng + Vector3(randf_range(-0.5, 0.5), -0.1, randf_range(-0.4, 0.4))),
				Vector3(randf_range(-0.3, 0.3), randf_range(1.5, 3.0), randf_range(-0.3, 0.3)),
				randf_range(0.35, 0.7), 0.65, -0.45, Color(1.0, 0.42 + randf() * 0.25, 0.1, 0.9), -2.0)
	else:
		_f_acc = 0.0

	# L'épave brûle tout entière pendant 52 s, puis s'éteint (plus de flammes en HQ).
	_burn_g = 0.0
	if not alive and _dead_t >= 0.0:
		if td < 52.0:
			var sp := clampf((td - 0.3) / 3.2, 0.0, 1.0)
			var fd := 1.0 - (td - 40.0) / 12.0 if td > 40.0 else 1.0
			var hc := car.hc
			var big := 1.25 if _t["cat"] == "truck" else 1.0
			_fb_acc += (78.0 if _hq else 46.0) * sp * fd * dt
			n = 0
			while _fb_acc >= 1.0 and n < 12:
				n += 1
				_fb_acc -= 1.0
				var p := _burn_pts[randi() % _burn_pts.size()]
				var k := randf_range(0.35, 0.92)
				var lp := Vector3(p.x * k, hc + (p.y - hc) * k + 0.12, p.z * k * minf(1.0, 0.25 + sp))
				fx.fire.emit(xf * lp + Vector3(randf_range(-0.25, 0.25), 0.0, randf_range(-0.25, 0.25)),
					Vector3(randf_range(-0.45, 0.45), randf_range(2.0, 4.2), randf_range(-0.45, 0.45)),
					randf_range(0.55, 1.05), randf_range(0.9, 1.6) * big, -0.55, Color(1.0, 0.34 + randf() * 0.32, 0.07, 0.95), -2.4)
			_sb_acc += (14.0 if _hq else 8.0) * maxf(sp, 0.3) * ((fd * 0.6 + 0.4) if td > 40.0 else 1.0) * dt
			n = 0
			var wind := fx.wind() * 0.6
			while _sb_acc >= 1.0 and n < 4:
				n += 1
				_sb_acc -= 1.0
				fx.smoke.emit(xf * Vector3(randf_range(-0.4, 0.4), _top + 0.3, randf_range(-0.8, 0.8)),
					Vector3(randf_range(-0.4, 0.4) + wind, randf_range(2.4, 3.6), randf_range(-0.4, 0.4)),
					randf_range(2.6, 3.8), randf_range(1.1, 1.6), 3.4, Color(0.05, 0.045, 0.04, 0.72), -0.5)
			if _hq and randf() < dt * 6.0 * sp * fd:
				fx.spark.emit(xf * Vector3(randf_range(-0.5, 0.5), car.hc + 0.4, randf_range(-1.0, 1.0)),
					Vector3(randf_range(-1.0, 1.0), randf_range(3.0, 6.0), randf_range(-1.0, 1.0)),
					randf_range(1.0, 2.2), randf_range(0.04, 0.07), 0.0, Color(1.0, 0.55, 0.15, 1.0), -0.4)
			var e := sp * fd * (0.55 + 0.25 * sin(t * 17.0 + _seed) + 0.2 * sin(t * 29.0))
			paint.set_shader_parameter("glow", e * 0.2)
			var bu := minf(1.0, td / 7.0)
			paint.set_shader_parameter("burn", bu)
			glass_mat.set_shader_parameter("burn", bu)
			for m: ShaderMaterial in _pmats.values():
				m.set_shader_parameter("burn", bu * 0.85)
			for trim in _moving_trim:
				trim.set_shader_parameter("burn", bu * 0.85)
			_burn_g = sp * fd
		elif td < 53.0:
			paint.set_shader_parameter("glow", 0.0)
