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

## Modèles à longs profilés d'un seul tenant (châssis, ridelles) : tronçons de 90 cm au plus, pour qu'ils plient (web : LONGF).
const LONG_FRAME := ["ct", "dp", "mx", "tr", "tw", "pk", "rm", "rd", "bs"]
const BODY_HIT_GAP := 0.18     # délai minimal entre deux chocs de carrosserie au sol (s)
const MAX_DENTS := 24
const MAX_PNL := 12
## Modèles dont les détails affleurent la tôle : panneau découpé posé au ras de la caisse
## et tôle cachée reculée de 12 mm ; sinon le panneau est 12 mm au-dessus (web : FLUSH).
const FLUSH := ["gt", "u2", "o2", "rd", "rv", "sp", "rc", "ht", "ml", "mk", "mv", "jp", "pk", "mu", "my", "tg", "rm", "s5", "e3", "x3", "sd", "ji", "d1", "a6", "p9", "w2", "ec", "dt", "cp", "u1", "u3", "u4", "ra", "u5", "u6", "u7", "u8", "o1", "o3", "o4", "o5", "o7", "o6", "o8", "aq", "hc", "cz", "bs", "tw", "g1"]
## Bord avant du capot (m) quand il dépasse la limite commune : sans cela la bande de tôle devant le capot reste seule
## en l'air (web : HOODF).
const HOOD_FRONT := {"e3": 2.92, "d1": 2.72, "tw": 4.15}
## Largeur ajoutée au capot de chaque côté (m) : la bande de tôle entre lui et l'aile part avec lui (web : HOODW).
const HOOD_SIDE := {"ji": 0.05}
## Verre vraiment transparent et habitacle du modèle visibles dès Standard au lieu de xHigh ; les autres modèles montrent
## l'habitacle calculé par car_glass.gdshaderinc (web : CLAIR).
const CLEAR := ["ra", "rm", "u6", "u7"]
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
var win := Vector3.ZERO            # zWF, zWR (pare-brise et lunette), lunette arrière (1) ou non
var pn := PackedVector4Array()     # état de chaque vitre (CarGlass) : impact (xy), état 0 à 1, graine
var pn_v := 0                      # change à chaque vitre abîmée (vue cockpit)
var _glass_mats: Array[ShaderMaterial] = []   # vitres : caisse, vitres fixes et copies des vitres posées sur un ouvrant
var _panes: Array[Dictionary] = []
var _pane_d := PackedFloat32Array()    # dégâts reçus par vitre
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
var _core: Array = []              # bloc moteur affiché : coin bas, coin haut, z de la cloison (vide : aucun)
var _tab_z := -100.0               # tablier d'une coque modelée : le moteur s'écrase contre lui, jamais au travers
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
var _frame_y := -10.0               # dessus du châssis (frame_y de car_dent.gdshaderinc)
var _roof_front := 100.0  # hors caisse si le raccord n’est pas calibré
var _crush_h := Vector4.ZERO
var _roof_x := 0.0
var _bend := Vector4.ZERO          # châssis fléchi : creux au milieu, banane, nez qui pique, queue qui pique (m)
var _roof_max := 0.12
var _crush_max := Vector2(0.4, 0.4)
var _zone0 := Vector2(1.0, -1.0)   # début des zones d'origine (avant, arrière), sans élargissement
var _crush_k := Vector2.ONE        # tassement affiché / _crush : il occupe toute la zone élargie des avants courts
# Limites de l'enfoncement et bloc moteur rigide (mêmes noms dans car_dent.gdshaderinc, sans le tiret).
var _dent_gain := Vector4(1.0, 1.0, 1.0, 9.0)
var _dent_cap := Vector4(9.0, 9.0, -9.0, 0.0)
var _posts := Vector4(99.0, 99.0, 99.0, 99.0)
var _core_a := Vector4.ZERO
var _core_b := Vector4.ZERO
var _core_r := Vector4.ZERO
var _core_max := 0.0               # recul possible du bloc (m)
var _core_lr := Vector2.ZERO       # recul de chaque côté du bloc (m)
var _an_mz := 0.0                  # _raw.z, moyenne des accroches (_an_at)
var _raw := Vector3.ZERO          # recul au dernier point de disp_at, avant réduction et limite (_rip_at)
var _mz := 0.0                     # poussée en long au dernier point de disp_at, avant limite
var _zv := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])   # dégâts d'aspect par zone (comme car.zd, mais sans ménager celui qui fonce)
var _pnl := PackedVector4Array()
var _soot := 0.0
var _soot_sent := 0.0
var _dirty := false
var _frz := {}                     # état figé et matières des pièces parties au dernier choc (freeze)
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
static var _core_cache := {}
static var _hid_cache := {}         # structure cachée par modèle : clé -> maillage fusionné (couleurs dans les sommets)
static var _hid_src_m: StandardMaterial3D
static var _sup_cache := {}         # support par modèle et niveau (_support)


## Vitres transparentes et habitacle du modèle montré : en xHigh, et dès Standard pour CLEAR ou si le modèle le demande
## (« intv », jeu web : seeIn), avec la définition plus grossière de son paquet Standard.
static func sees_in(id: String) -> bool:
	return Quality.xq() or (Quality.level() >= 1 and (CLEAR.has(id) or VehicleTypes.meta(id).has("intv")))


## Coque modelée, étanche entre moteur, roues et habitacle (clé tient du modèle).
func has_tub() -> bool:
	return _m.has("tient")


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
	var ql := Quality.level()

	paint = ShaderMaterial.new()
	paint.shader = preload("res://shaders/car_paint.gdshader")
	paint.render_priority = 1      # après les autres pièces : la peinture, chère, échoue au test de profondeur là où elles la cachent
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
	# Vitres : opaques, sauf quand l'habitacle se voit (sees_in ; jeu web : TR). Teinte propre et rugosité (gClean).
	glass_mat = ShaderMaterial.new()
	glass_mat.shader = load("res://shaders/car_glass_xq.gdshader" if sees_in(car.type_id) else "res://shaders/car_glass.gdshader")
	_g_clean = Vector4(0.03, 0.032, 0.03, 0.3) if car.fury else Vector4(0.015, 0.02, 0.028, 0.04)
	glass_mat.set_shader_parameter("g", _g_clean)
	var zwr = _m.get("zWR")
	win = Vector3(float(_m.get("zWF", float(_t["L"]) * 0.2)), float(zwr) if zwr != null else -99.0, 1.0 if zwr != null else 0.0)
	var l2: Array = _m.get("L2", [0.0, float(_t["ride"]), float(_t["ride"]) + float(_t["H"])])
	glass_mat.set_shader_parameter("l2", Vector2(l2[1], l2[2]))
	glass_mat.set_shader_parameter("hq", Quality.hq())
	Reflections.give_env(glass_mat)
	_mats.append(glass_mat)
	# Plis des bosses : fréquence et niveaux selon la finesse du maillage (BodyMesh.EDGE).
	var wr := Vector3(3.6 + 1.1 * ql, 1.0, 1.0 if ql >= 2 else 0.0)
	paint.set_shader_parameter("dent_wr", wr)
	glass_mat.set_shader_parameter("dent_wr", wr)
	# Vitres fixes du modèle : le verre commun (CarMats.vglass), avec les mêmes états et la même transparence.
	var glass_st := glass_mat.duplicate() as ShaderMaterial
	glass_st.set_shader_parameter("g", Vector4(0.012, 0.016, 0.02, 0.05))
	glass_st.set_meta("cockpit_fixed_glass", true)
	Reflections.give_env(glass_st)
	_mats.append(glass_st)
	_glass_mats = [glass_mat, glass_st]
	var glass_mis: Array[MeshInstance3D] = []

	var part_info: Dictionary = _m.get("parts", {})
	var groups := {}
	var body_mi: MeshInstance3D = null
	var glass_mi: MeshInstance3D = null
	var aabb := AABB()
	var first := true
	var lamp_mis: Array[MeshInstance3D] = []
	var stat_mis: Array[MeshInstance3D] = []
	var def_mis := {}
	var ints: Array[MeshInstance3D] = []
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
			if _own_of(mi.name) != null:
				mi.set_instance_shader_parameter("dent_k", 5.0)      # tôle de structure (car_paint) : couleur caisse des deux côtés, sans décor
			if mat == "cargo":
				mi.set_instance_shader_parameter("tint", Color(cargo_color.srgb_to_linear(), 1.0))
		elif k == "def":
			mi.material_override = glass_mat if key == "glass" else _part_mat(CarMats.vtrim(), true)
		elif k == "static":
			if mat == "glass":
				mi.material_override = glass_st
				glass_mis.append(mi)
			else:
				# Cellule de l'habitacle : ni neige, ni faux reflet de ciel, comme le reste de l'intérieur.
				mi.material_override = _part_mat(CarMats.v_mat(mat, car.type_id), key != "cell", false, key == "cell")
				if Quality.level() == 0 and float((_m.get("mats", {}).get(mat, {}) as Dictionary).get("a", 1.0)) < 1.0:
					mi.visible = false      # Low : verre de phare transparent non dessiné (comme le jeu web)
		elif k == "int" and sees_in(car.type_id):
			# Habitacle visible : il suit l'écrasement de la tôle et reste dessous (mur) au lieu de passer au travers.
			# Aspect seulement : ni les dégâts, ni les contacts n'en dépendent.
			mi.material_override = _part_mat(CarMats.v_mat(mat, car.type_id), false, false, true)
		elif k != "light":
			mi.material_override = CarMats.shiny(CarMats.v_mat(mat, car.type_id))
		if k == "int":
			if _m.has("mur") and sees_in(car.type_id):
				var wk := "mur#%s%s#%s" % [car.type_id, "_xq" if Quality.xq() else "", mi.name]
				if not _cache.has(wk):
					_cache[wk] = _walled(mi.mesh, _m["mur"])
				mi.mesh = _cache[wk]
			# Garniture de porte (tient) : elle suit sa porte comme une garniture extérieure.
			if _own_of(mi.name):
				mi.extra_cull_margin = 0.6
				stat_mis.append(mi)
			else:
				ints.append(mi)
			continue
		if k == "hid":
			if not _hid.has(key):
				_hid[key] = []
			(_hid[key] as Array).append(mi)
			continue
		if k == "def":
			mi.extra_cull_margin = 0.6
			def_mis[key] = mi
			if key == "btrim":
				var bk := "btrim#%s%s%s" % [car.type_id, "_xq" if Quality.xq() else "", "_vu" if sees_in(car.type_id) else ""]
				if not _cache.has(bk):
					# Coque modelée (tient) : ses passages de roue sont en place et ferment l'habitacle.
					_cache[bk] = mi.mesh if _m.has("tient") else CarCorners.arch_in(car, mi.mesh, _m.get("mur", {}) if sees_in(car.type_id) else {})
				mi.mesh = _cache[bk]
			elif key == "cargo":
				# Caisse de camion à très grands triangles : elle se creuse comme ses charnières et ses feux.
				var gk := "cargo#%s%s" % [car.type_id, "_xq" if Quality.xq() else ""]
				if not _cache.has(gk):
					_cache[gk] = _fine(mi.mesh, 0.6)
				mi.mesh = _cache[gk]
			if key == "paint":
				body_mi = mi
			elif key == "glass":
				glass_mi = mi
			var bb := mi.mesh.get_aabb()
			aabb = bb if first else aabb.merge(bb)
			first = false
		elif k == "static":
			mi.extra_cull_margin = 0.6
			if key == "cell" and _m.has("mur"):
				var ck := "mur#%s%s#%s" % [car.type_id, "_xq" if Quality.xq() else "", mi.name]
				if not _cache.has(ck):
					_cache[ck] = _walled(mi.mesh, _m["mur"])
				mi.mesh = _cache[ck]
			elif mat == "paint":
				# Tôle fixe (cabine de tw) : même finesse que la carrosserie, pour ce qui est posé dessus.
				var fk := "stat#%s#%s%s" % [mi.name, car.type_id, "_xq" if Quality.xq() else ""]
				if not _cache.has(fk):
					_cache[fk] = _fine(mi.mesh, 0.35)
				mi.mesh = _cache[fk]
			elif mat != "glass" and car.type_id in LONG_FRAME:
				var lk := "long#%s#%s%s" % [mi.name, car.type_id, "_xq" if Quality.xq() else ""]
				if not _cache.has(lk):
					_cache[lk] = _fine(mi.mesh, 0.9, true)
				mi.mesh = _cache[lk]
			elif car.type_id == "ji" and mat == "seamk":
				# Bout de joint de 3 cm enfermé dans le pare-chocs arrière : retiré, il resterait seul une fois celui-ci tombé.
				var sk := "seam#ji%s" % ("_xq" if Quality.xq() else "")
				if not _cache.has(sk):
					var arr := mi.mesh.surface_get_arrays(0)
					var P: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
					var keep := PackedInt32Array()
					var bx := AABB(Vector3(0.95, 0.5, -2.19), Vector3(0.2, 0.1, 0.08))
					var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
					for q in range(0, I.size(), 3):
						if not (bx.has_point(P[I[q]] * Vector3(signf(P[I[q]].x), 1, 1)) and bx.has_point(P[I[q + 1]] * Vector3(signf(P[I[q + 1]].x), 1, 1)) and bx.has_point(P[I[q + 2]] * Vector3(signf(P[I[q + 2]].x), 1, 1))):
							keep.append_array([I[q], I[q + 1], I[q + 2]])
					arr[Mesh.ARRAY_INDEX] = keep
					var am := ArrayMesh.new()
					am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
					am.surface_set_material(0, mi.mesh.surface_get_material(0))
					_cache[sk] = am
				mi.mesh = _cache[sk]
			if mat == "amber" or mat == "lgl" or mat == "lglo4":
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
			mi.set_meta("lk", key)
			_new_light(mi, front, false, mat == "tail")
		elif k == "lsub":
			if Quality.level() == 0 and float((_m.get("mats", {}).get(mat, {}) as Dictionary).get("a", 1.0)) < 1.0:
				mi.visible = false      # Low : verre de phare transparent non dessiné
			# Pièce portée par un feu (recul) : fille du bloc optique, elle pend et part avec lui (_lens_copy).
			for l in _lights:
				var lm: MeshInstance3D = l["mi"]
				if lm.get_meta("lk", "") == key:
					mi.owner = null
					mi.reparent(lm, false)
					mi.position = Vector3.ZERO
					break
	for lm in lamp_mis:
		_split_lamp(lm)
	_part_split(stat_mis)
	_lim = aabb.size * 0.5
	_top = aabb.end.y
	if body_mi:
		var td := _type_data(body_mi, glass_mi, glass_mis)
		body_mi.mesh = td["body"]
		if glass_mi and td.has("glass"):
			glass_mi.mesh = td["glass"]
		for mi in glass_mis:
			mi.mesh = td["fixed"][String(mi.name)]
		_panes = td["panes"]
		rt = td["rt"]
		_burn_pts = td["burn"]
		for pd: Dictionary in td["panels"]:
			_add_panel(body_mi, pd)
		_setup_engine(body_mi, def_mis, stat_mis)
	if _hid.has("bay") and def_mis.has("cargo"):
		# Vrai compartiment de charge : la boîte noire ne sert plus qu'aux chocs (boxes.cargo).
		(def_mis["cargo"] as MeshInstance3D).visible = false
	_setup_hid()
	if car.pilot.is_empty():
		car.pilot = CarPilot.mine() if car.is_player else CarPilot.look_for(car.driver_name)
	var cab_node: Node3D = ints[0].get_parent() if not ints.is_empty() and sees_in(car.type_id) else null
	var place := CarPilot.strip(car, ints) if cab_node else null
	_merge_int(ints)
	if place:
		CarPilot.add(car, place, cab_node, _m.get("mur", {}))
	pn.resize(CarGlass.MAX)
	pn.fill(Vector4.ZERO)
	_pane_d.resize(_panes.size())
	for i in _panes.size():
		pn[i].w = randf() * 50.0
	glass_set("pn", pn)
	if not _panes.is_empty():
		var cb := CarGlass.cabin(_panes)
		var cv: Vector4 = cb[0]
		if _t.get("rhd", false):
			cv.x = -cv.x
		glass_set("cab", cv)
		glass_set("cab_z", cb[1])
		glass_set("cab_n", 12 if Quality.level() == 0 else 18)
		glass_set("crew", CarPilot.tints(car.pilot))
	if body_mi:
		_support(body_mi, def_mis, stat_mis)
	if _burn_pts.is_empty():
		_burn_pts.append(Vector3(0.0, _top, 0.0))
	for p in _parts:
		_fit_part(p)
	_setup_crush()
	_setup_core()
	_push()
	# Formes des pièces qui pourront tomber, relevées maintenant : rien à relire en pleine partie.
	for p in _parts:
		DebrisShape.prepare(p["m"])
	for l in _lights + _lamps:
		if is_instance_valid(l["mi"]):
			DebrisShape.prepare(l["mi"])


## Copie d'un maillage dont aucune arête ne dépasse e (m), seulement dans le sens de la caisse si lengthwise.
static func _fine(src: Mesh, e: float, lengthwise := false, cap: Array = []) -> Mesh:
	if src.get_surface_count() != 1:
		return src
	var arr := src.surface_get_arrays(0)
	if arr[Mesh.ARRAY_COLOR] == null:
		var col := PackedColorArray()
		col.resize((arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		col.fill(Color.WHITE)
		arr[Mesh.ARRAY_COLOR] = col
	arr = BodyMesh.refine(arr, e, 4, lengthwise)
	if not cap.is_empty():      # [hauteur, z, z] : rien au-dessus de cette hauteur entre ces deux z
		var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		for i in vs.size():
			if vs[i].y > float(cap[0]) and vs[i].z > float(cap[1]) and vs[i].z < float(cap[2]):
				vs[i].y = float(cap[0])
		arr[Mesh.ARRAY_VERTEX] = vs
	arr[Mesh.ARRAY_TANGENT] = null
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], CarLod.levels(arr))
	m.surface_set_material(0, src.surface_get_material(0))
	return m


## Une pièce du modèle en plusieurs morceaux éloignés (plus de 50 cm entre eux : gyrophares avant et arrière) devient plusieurs
## pièces, chacune avec son accroche. Les morceaux d'un pare-chocs ou d'une calandre qui ne le touchent pas (baguettes de passage
## de roue, ouïes du capot, support de roue de secours), ou d'un rétroviseur à part (antéviseur), deviennent des garnitures fixes (stats) : elles suivent la tôle.
func _part_split(stats: Array[MeshInstance3D]) -> void:
	var ck := "split#%s%s" % [car.type_id, "_xq" if Quality.xq() else ""]
	if not _cache.has(ck):
		_cache[ck] = {}
	var C: Dictionary = _cache[ck]
	for p: Dictionary in _parts.duplicate():
		var g: Node3D = p["m"]
		var key: String = p["key"]
		var ms := g.find_children("*", "MeshInstance3D", false, false)
		if not C.has(key):
			var near := 0.05 if p.has("lo") else (0.15 if key.begins_with("mir") else (-1.0 if key == "scoop" else 0.0))
			C[key] = _split_calc(ms, g.position, near, near != 0.0 or key == "grille")
		var L: Array = C[key]
		if L.is_empty():
			continue
		for i in range(1, L.size()):
			var s: Dictionary = L[i]
			var b: AABB = s["b"]
			var h: Vector3 = s["h"]
			var nd := g.get_parent() as Node3D
			if not s["fix"]:
				nd = Node3D.new()
				nd.name = "piece_%s_%d" % [key, i]
				nd.position = h
				g.get_parent().add_child(nd)
				var zf := h.z / (float(_t["L"]) * 0.5)
				_parts.append({"m": nd, "z": (0 if zf > 0.0 else 1) if absf(zf) > 0.5 else (2 if h.x > 0.0 else 3), "th": p["th"], "r": p["r"],
					"done": false, "key": "%s~%d" % [key, i], "p0": h, "bb": AABB(b.position - h, b.size)})
			for j in ms.size():
				if s["m"][j] == null:
					continue
				var mi := ms[j] as MeshInstance3D
				var x := MeshInstance3D.new()
				x.mesh = s["m"][j]
				x.material_override = mi.material_override
				x.cast_shadow = mi.cast_shadow
				if s["fix"]:
					var mat := String(mi.name).split("__")[2]
					x.name = "static__%s_%d__%s__1" % [key, j, mat]
					if x.material_override != paint:
						x.material_override = _part_mat(CarMats.v_mat(mat, car.type_id), true)
					x.extra_cull_margin = 0.6
					stats.append(x)
				else:
					x.name = mi.name
				nd.add_child(x)
				if x.material_override == paint and not s["fix"]:
					x.set_instance_shader_parameter("lpos_off", h)
					x.set_instance_shader_parameter("dent_k", 0.0)
		if L[0]["m"].all(func(m: Variant) -> bool: return m == null):
			_parts.erase(p)
			g.get_parent().remove_child(g)
			g.queue_free()
			continue
		var b0: AABB = L[0]["b"]
		p["bb"] = AABB(b0.position - g.position, b0.size)
		for j in ms.size():
			if L[0]["m"][j] == null:
				g.remove_child(ms[j])
				(ms[j] as Node).queue_free()
			else:
				(ms[j] as MeshInstance3D).mesh = L[0]["m"][j]


## Groupes de morceaux d'une pièce (maillages ms, posés en o0) : [{m : maillage par ms (ou null), b : boîte, h : pivot, fix : garniture
## fixe}], le plus gros d'abord ; vide si la pièce est d'un seul tenant. near > 0 : ce qui est à plus de near (m) du plus grand
## morceau, de proche en proche, est à part ; near < 0 : tout (fond d'une prise d'air moulée dans le capot) ; sinon seulement 50 cm de vide. fix : les autres morceaux font une garniture fixe.
func _split_calc(ms: Array, o0: Vector3, near: float, fix: bool) -> Array:
	var cs := []             # [maillage, triangles, boîte (véhicule)]
	var arrs := []
	for j in ms.size():
		var mesh := (ms[j] as MeshInstance3D).mesh
		if mesh == null or mesh.get_surface_count() != 1:
			return []
		var arr := mesh.surface_get_arrays(0)
		arrs.append(arr)
		var P: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(P.size()))
		for e: Array in _sup_pieces(P, I)["c"]:
			cs.append([j, e[0], AABB((e[1] as AABB).position + o0, (e[1] as AABB).size)])
	if cs.size() < 2 and near >= 0.0:
		return []
	# Suites de morceaux le long de la voiture, séparées par plus de 50 cm de vide.
	cs.sort_custom(func(a: Array, b: Array) -> bool: return (a[2] as AABB).position.z < (b[2] as AABB).position.z)
	var gr := []
	var end := -1e9
	for c in cs:
		var b: AABB = c[2]
		if b.position.z > end + 0.5:
			gr.append([])
		gr[-1].append(c)
		end = maxf(end, b.end.z)
	if near == 0.0 and not fix and gr.size() == 1:
		# Deux moitiés écartées, une par côté (échappement) : chacune suit et perd ses attaches de son côté.
		var lr := [[], []]
		for c in cs:
			var b: AABB = c[2]
			if b.position.x < 0.2 and b.end.x > -0.2:
				lr = [[], []]
				break
			lr[0 if b.position.x > 0.0 else 1].append(c)
		if not lr[0].is_empty() and not lr[1].is_empty():
			gr = lr
	if near < 0.0:
		gr = [[], cs]
	elif near > 0.0 and cs.size() < 400:
		var mn: Array = cs[0]
		for c in cs:
			if (c[2] as AABB).size.x > (mn[2] as AABB).size.x:
				mn = c
		var on := [mn]
		var rest := cs.duplicate()
		rest.erase(mn)
		var i := 0
		while i < on.size():
			var b := (on[i][2] as AABB).grow(near)
			i += 1
			for k in range(rest.size() - 1, -1, -1):
				if b.intersects(rest[k][2]):
					on.append(rest[k])
					rest.remove_at(k)
		gr = [on, rest] if not rest.is_empty() else [on]
	elif gr.size() > 1:
		var nt := func(l: Array) -> int: return l.reduce(func(n: int, c: Array) -> int: return n + (c[1] as PackedInt32Array).size(), 0)
		gr.sort_custom(func(a: Array, b: Array) -> bool: return nt.call(a) > nt.call(b))
		if fix:
			var rest := []
			for k in range(1, gr.size()):
				rest.append_array(gr[k])
			gr = [gr[0], rest]
	if gr.size() < 2:
		return []
	var out := []
	for l: Array in gr:
		var b: AABB = l[0][2] if not l.is_empty() else AABB()
		var ts := []
		for j in ms.size():
			ts.append(PackedInt32Array())
		for c in l:
			b = b.merge(c[2])
			var a: PackedInt32Array = ts[c[0]]
			a.append_array(c[1])
			ts[c[0]] = a
		out.append({"b": b, "ts": ts, "fix": fix})
	for i in out.size():
		var h := o0 if i == 0 else (Vector3.ZERO if fix else (out[i]["b"] as AABB).get_center())
		out[i]["h"] = h
		var m := []
		for j in ms.size():
			var a: PackedInt32Array = out[i]["ts"][j]
			m.append(_sup_cut(arrs[j], a, Transform3D(Basis.IDENTITY, o0), h) if not a.is_empty() else null)
		out[i]["m"] = m
		out[i].erase("ts")
	return out


## Ajoute une pièce détachable (accessoires Fury et Nawak) : elle tombe quand les dégâts
## de la zone dépassent th. off est appelé au moment où elle se détache.
func add_part(node: Node3D, zone: int, th: float, r: float, off := Callable()) -> void:
	var p := {"m": node, "z": zone, "th": th, "r": r, "done": false, "key": "kit", "p0": node.position}
	if off.is_valid():
		p["off"] = off
	_fit_part(p)
	_parts.append(p)
	_sup_late(p)


## Retire une pièce du modèle qu'un accessoire de boutique remplace (aileron de ec, voir ShopKit.OWN_WING).
func remove_part(key: String) -> void:
	for p: Dictionary in _parts.duplicate():
		if p["key"] == key:
			_parts.erase(p)
			(p["m"] as Node3D).visible = false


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
		g = float({"bump": 1.0, "hood": 1.25, "trunk": 1.25, "door": 1.3, "fender": 1.3, "slide": 1.3, "leaf": 1.3}.get(p["lo"]["k"], 1.2))
	else:
		var key: String = p["key"]
		if key.begins_with("mir"):
			g = 1.8
		elif key.begins_with("exh") or key == "ant":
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
## snowy : garniture extérieure, la neige s'y pose en Alaska (ni l'habitacle, ni le compartiment moteur).
## hold : moteur d'une coque modelée, retenu par le tablier (tab_z).
## cab : habitacle ; sans faux reflet de ciel (rendu Compatibilité) hors métal, comme quand il était rigide.
func _part_mat(src: Material, snowy := false, hold := false, cab := false) -> Material:
	var sm := src as StandardMaterial3D
	# Verre transparent (cache de phare fixe : o1, tw, o5, o6) : gardé tel quel, car_part ne connaît pas la transparence
	# et le rendait blanc opaque ; il ne suit pas les bosses, comme dans le jeu web.
	if sm == null or sm.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		return src
	snowy = snowy and car.arena != null and car.arena.kind == Arena.ALASKA
	cab = cab and sm.metallic < 0.3
	var key: Variant = [sm, hold, cab] if snowy or hold or cab else sm
	if _pmats.has(key):
		return _pmats[key]
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/car_part.gdshader")
	m.set_shader_parameter("albedo", Color(sm.albedo_color.r, sm.albedo_color.g, sm.albedo_color.b))
	m.set_shader_parameter("metallic", sm.metallic)
	m.set_shader_parameter("roughness", sm.roughness)
	m.set_shader_parameter("occ", sm.vertex_color_use_as_albedo)
	if sm.albedo_texture:
		m.set_shader_parameter("tex_on", true)
		m.set_shader_parameter("tex", sm.albedo_texture)
	if sm.emission_enabled:
		m.set_shader_parameter("emission", sm.emission)
		m.set_shader_parameter("emission_energy", sm.emission_energy_multiplier)
	Reflections.give_env(m)
	if cab:
		m.set_shader_parameter("env_k", 0.0)
	if snowy:
		m.set_shader_parameter("snowy", true)
		m.set_shader_parameter("snow_fin", Quality.level() > 0)
	if hold:
		m.set_shader_parameter("dent_k", 5.0)
		m.set_shader_parameter("tab_z", _tab_z)
	_pmats[key] = m
	_mats.append(m)
	return m


## Habitacle (mur : peau de la caisse en cases de p m, l demi-largeur, t hauteur du dessus, tools/veh_mur.py) : chaque point
## retient la tôle qui le couvre, UV2.x = 4 + demi-largeur sous la ceinture, 8 + hauteur au-dessus. car_part.gdshader
## l'empêche de passer au travers quand elle s'enfonce (murAttr dans le jeu web).
static func _walled(src: Mesh, w: Dictionary) -> ArrayMesh:
	var a := src.surface_get_arrays(0)
	a[Mesh.ARRAY_TEX_UV2] = wall_uv(a[Mesh.ARRAY_VERTEX], w)
	a[Mesh.ARRAY_TANGENT] = null
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return out


## UV2 des points v (repère de la caisse) : la tôle w qui les couvre.
static func wall_uv(v: PackedVector3Array, w: Dictionary) -> PackedVector2Array:
	var p: float = w["p"]
	var n: Array = w["n"]
	var o := PackedFloat64Array(w["o"])
	var tt := PackedFloat32Array(w["t"])
	var tl := PackedFloat32Array(w["l"])
	var nz := int(n[0]) - 1.001
	var u2 := PackedVector2Array()
	u2.resize(v.size())
	for i in v.size():
		var q := v[i]
		var up := q.y > o[2]
		var tb := tt if up else tl
		var m := int(n[2] if up else n[1])
		var fa := clampf((q.z - o[0]) / p, 0.0, nz)
		var fb := clampf(absf(q.x) / p if up else (q.y - o[1]) / p, 0.0, m - 1.001)
		var k := int(fa) * m + int(fb)
		fa -= int(fa)
		fb -= int(fb)
		var s := lerpf(lerpf(tb[k], tb[k + 1], fb), lerpf(tb[k + m], tb[k + m + 1], fb), fa)
		if s - (q.y if up else absf(q.x)) > 0.004:
			u2[i].x = (8.0 if up else 4.0) + s
	return u2


## Matière commune des pièces réunies (CarLot) : elle reçoit bosses, écrasement et brûlure comme les autres.
func lot_mat(m: ShaderMaterial) -> void:
	m.set_shader_parameter("snow_fin", Quality.level() > 0)
	m.set_shader_parameter("tab_z", _tab_z)
	_mats.append(m)
	_moving_trim.append(m)
	_push()


## Caisse et vitres du modèle, préparées une fois pour toutes les voitures du même modèle.
func _type_data(body_mi: MeshInstance3D, glass_mi: MeshInstance3D, glass_mis: Array[MeshInstance3D]) -> Dictionary:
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
	# Panneaux découpés ; la tôle qu'ils couvrent est marquée dans l'alpha des sommets.
	var panels: Array[Dictionary] = []
	var cut := PanelCut.new(arr[Mesh.ARRAY_VERTEX], arr[Mesh.ARRAY_NORMAL], arr[Mesh.ARRAY_COLOR], arr[Mesh.ARRAY_INDEX])
	_cut_panels(cut, panels, BodyMesh.edge_for(level))
	td["panels"] = panels
	arr[Mesh.ARRAY_VERTEX] = cut.pos
	arr[Mesh.ARRAY_NORMAL] = cut.nrm
	arr[Mesh.ARRAY_COLOR] = cut.col
	arr[Mesh.ARRAY_INDEX] = cut.tri
	arr[Mesh.ARRAY_TANGENT] = null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], CarLod.levels(arr))
	if src.surface_get_material(0):
		mesh.surface_set_material(0, src.surface_get_material(0))
	td["body"] = mesh
	# Vitres (CarGlass) : celles de la caisse suivent ses bosses (même finesse), puis les vitres fixes.
	var panes: Array[Dictionary] = []
	var root := body_mi.get_parent()
	if glass_mi:
		td["glass"] = CarGlass.prepare(glass_mi.mesh, _rel_xf(glass_mi, root), _m, panes, maxf(0.08, BodyMesh.edge_for(level) * 1.4))
	td["fixed"] = {}
	for mi in glass_mis:
		td["fixed"][String(mi.name)] = CarGlass.prepare(mi.mesh, _rel_xf(mi, root), _m, panes)
	td["panes"] = panes
	_cache[ckey] = td
	return td


## Ouvrants à découper dans la caisse : zone en z, y et x, sens de la tôle prise (ax, au moins nt), charnière (hf, hx, top :
## voir _panel), pièce et recul de la tôle quand il tombe (web : panDefs).
func _pan_defs() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var W: float = _m["W"]
	var L: float = _m["L"]
	var belt: Array = _m.get("belt", [float(_t["ride"]) + float(_t["H"]), float(_t["ride"]) + float(_t["H"])])
	var bot: float = _m.get("bot", _t["ride"])
	var hz = _m.get("hz")
	var tz = _m.get("tz")
	if _m.get("hood") != null and hz != null:
		# hy : demi-largeurs du capot (pare-brise, nez), données du modèle si son arête est en biais.
		out.append({"s": 0.0, "z0": float(hz[0]) + 0.08, "z1": float(HOOD_FRONT.get(car.type_id, L * 0.5 - 0.16)), "y0": float(belt[1]) - 0.12, "y1": 99.0,
			"hx": _m.get("hy", [W * 0.39, W * 0.39]), "ax": Vector3.UP, "nt": 0.45, "hf": -1.0, "hs": 0.0, "top": true,
			"part": {"z": 0, "th": 96.0, "r": 0.5, "cover": true, "lo": {"th": 30.0, "k": "hood", "b": 0.3, "a": 0.2, "f": 8.0}},
			"push": Vector3(0.0, -0.2, 0.0)})
		if HOOD_SIDE.has(car.type_id):
			out[-1]["hx"] = (out[-1]["hx"] as Array).map(func(x: float) -> float: return x + float(HOOD_SIDE[car.type_id]))
		if _m.has("hc"):
			var hc: Array = (_m["hc"] as Array).duplicate()
			if HOOD_FRONT.has(car.type_id):      # même pente jusqu'au bord avant
				var a: Array = hc[-2]
				var b: Array = hc[-1]
				var zf: float = HOOD_FRONT[car.type_id]
				hc.append([zf, float(b[1]) + (float(b[1]) - float(a[1])) * (zf - float(b[0])) / (float(b[0]) - float(a[0]))])
			_top_contour(out[-1], hc, float(_m.get("hcb", float(belt[1]) - 0.5)))
			if _m.has("hcb"):      # g1 : toute la tôle du contour au-dessus de hcb, retombée avant comprise ; hcr : bord arrière creux
				out[-1]["nt"] = -2.0
				out[-1]["re"] = _m.get("hcr", [])
	# Moteur arrière sans coffre (l'autocar) : trappe moteur sur la face arrière, articulée en haut.
	var eng_a = _m.get("eng")
	if tz == null and _m.get("hood") == null and eng_a != null and float(eng_a[2]) < -1.0:
		out.append({"s": 0.0, "z0": -L * 0.5 - 1.0, "z1": -L * 0.5 + 0.3, "y0": bot + 0.1, "y1": float(belt[0]) - 0.05,
			"hx": [W * 0.39, W * 0.39], "ax": Vector3(0.0, 0.0, -1.0), "nt": 0.55, "hf": -1.0, "hs": 0.0, "top": true,
			"part": {"z": 1, "th": 90.0, "r": 0.5, "cover": true, "lo": {"th": 30.0, "k": "trunk", "b": 0.36, "a": 0.24, "f": 7.0}},
			"push": Vector3(0.0, 0.0, 0.2)})
	if tz != null:
		out.append({"s": 0.0, "z0": -L * 0.5 + 0.16, "z1": float(tz[0]) - 0.06, "y0": float(belt[0]) - 0.12, "y1": 99.0,
			"hx": [W * 0.39, W * 0.39], "ax": Vector3.UP, "nt": 0.45, "hf": 1.0, "hs": 0.0, "top": true,
			"part": {"z": 1, "th": 90.0, "r": 0.4, "lo": {"th": 30.0, "k": "trunk", "b": 0.36, "a": 0.24, "f": 7.0}},
			"push": Vector3(0.0, -0.18, 0.0)})
	# Hayon vertical (u8) : z limite, puis [hauteur, demi-largeur] de bas en haut (web : V.gate). Articulé en haut, il découvre
	# le compartiment moteur modélisé.
	var gate = _m.get("gate")
	if gate != null:
		var hp: Array = (gate as Array).slice(1)
		var hw := 0.0
		for q: Array in hp:
			hw = maxf(hw, q[1])
		out.append({"s": 0.0, "z0": -L, "z1": float(gate[0]), "y0": float(hp[0][0]), "y1": float(hp[-1][0]),
			"hx": [hw, hw], "hp": hp, "ax": Vector3(0.0, 0.0, -1.0), "nt": float(_m.get("gaten", 0.45)),   # hayon incliné (hc) : tout le contour
			"hf": 1.0, "hs": 0.0, "top": true,
			"part": {"z": 1, "th": 90.0, "r": 0.4, "lo": {"th": 30.0, "k": "trunk", "gate": true, "b": 0.36, "a": 0.24, "f": 7.0}},
			"push": Vector3(0.0, 0.0, 0.2)})
	# Couvercle horizontal au-dessus d'un moteur arrière (sp, web : V.lid).
	if _m.has("lid"):
		out.append({"s": 0.0, "y1": 99.0, "ax": Vector3.UP, "nt": 0.45, "hf": 1.0, "hs": 0.0, "top": true,
			"part": {"z": 1, "th": 90.0, "r": 0.4, "lo": {"th": 30.0, "k": "trunk", "b": 0.36, "a": 0.24, "f": 7.0}},
			"push": Vector3(0.0, -0.18, 0.0)})
		_top_contour(out[-1], _m["lid"], float(belt[0]) - 0.5)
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
	# Portes et ailes découpées sur leurs vrais joints (clé lat du modèle, g1 ; web : V.lat) : [genre, demi-largeur mini (ou bord
	# intérieur vu de dessus [z, |x|, ...]),
	# contour en z, y], des deux côtés ; elles remplacent celles déduites des coutures.
	var lat: Array = _m.get("lat", [])
	var own := func(k: String) -> bool: return lat.any(func(q: Array) -> bool: return q[0] == k)
	if not own.call("door"):
		for dr in doors:
			for sd in [1.0, -1.0]:
				var d := _side_def("door", sd)
				d.merge({"z0": float(dr[0]) + 0.04, "z1": float(dr[1]) - 0.04, "y0": bot + 0.12, "y1": float(belt[0]) - 0.02, "x0": W * 0.36})
				out.append(d)
	# Ailes avant : entre les portes et l'avant.
	if _m.get("hood") != null and doors.size() > 0 and not own.call("fender"):
		var zr := -INF
		for dr in doors:
			zr = maxf(zr, float(dr[1]))
		zr += 0.05
		var zf := L * 0.5 - 0.3
		if zf - zr > 0.4:
			for sd in [1.0, -1.0]:
				var d := _side_def("fender", sd)
				d.merge({"z0": zr, "z1": zf, "y0": bot + 0.12, "y1": float(belt[1]) - 0.02, "x0": W * 0.38})
				out.append(d)
	for q: Array in lat:
		var c := _contour(q, 2, true)
		var xl: Array = q[1] if q[1] is Array else []
		var x0 := INF if not xl.is_empty() else float(q[1])
		for i in range(1, xl.size(), 2):
			x0 = minf(x0, xl[i])
		for sd in [1.0, -1.0]:
			var d := _side_def(q[0], sd)
			d.merge({"z0": c["a0"], "z1": c["a1"], "y0": c["y0"], "y1": c["y1"], "x0": x0, "xl": xl, "pl": c["pl"], "nt": -2.0, "fst": true}, true)
			out.append(d)
	# Ouvrants tracés sur leurs joints (clé pan du modèle, u4) : coulissante (slide, contour en z, y) et portes arrière
	# battantes (leaf, contour en x, y). Mêmes seuils que les portes et le coffre ; les deux battants ne partent pas ensemble.
	for q: Array in _m.get("pan", []):
		var name := String(q[0])
		var sl := name.begins_with("slide")
		var sd := 1.0 if name.ends_with("L") else -1.0
		var c := _contour(q, 1, sl)
		var d := {"s": sd if sl else 0.0, "y0": c["y0"], "y1": c["y1"], "pl": c["pl"], "nt": 0.35, "hf": 1.0, "hs": sd, "top": false, "push": Vector3.ZERO}
		if sl:
			d.merge({"z0": c["a0"], "z1": c["a1"], "x0": W * 0.36, "ax": Vector3(sd, 0.0, 0.0),
				"part": {"z": 2 if sd > 0.0 else 3, "th": 88.0, "r": 0.45, "lo": {"th": 38.0, "k": "slide", "s": sd, "b": 0.16, "a": 0.08, "f": 7.0}}})
		else:
			d.merge({"z0": -L * 0.5 - 1.0, "z1": -L * 0.5 + 0.41, "hx": [W * 0.5, W * 0.5], "ax": Vector3(0.0, 0.0, -1.0),
				"part": {"z": 1, "th": 90.0 + sd * 4.0, "r": 0.4, "lo": {"th": 30.0, "k": "leaf", "s": sd, "b": 0.55, "a": 0.35, "f": 5.0}}})
		out.append(d)
	return out


## Porte ou aile du côté sd (1 : gauche) : sens de la tôle, charnière, pièce et recul de la tôle quand elle tombe.
static func _side_def(k: String, sd: float) -> Dictionary:
	var d := {"s": sd, "ax": Vector3(sd, 0.0, 0.0), "nt": 0.55, "hs": sd, "top": false}
	if k == "door":
		d.merge({"hf": 1.0, "push": Vector3(-sd * 0.08, 0.0, 0.0),
			"part": {"z": 2 if sd > 0.0 else 3, "th": 88.0, "r": 0.45, "lo": {"th": 38.0, "k": "door", "s": sd, "b": 0.45, "a": 0.35, "f": 6.0}}})
	else:
		d.merge({"hf": -1.0, "push": Vector3(-sd * 0.05, 0.0, 0.0),
			"part": {"z": 0, "z2": 2 if sd > 0.0 else 3, "th": 80.0, "r": 0.35, "lo": {"th": 34.0, "k": "fender", "s": sd, "b": 0.1, "a": 0.08, "f": 11.0}}})
	return d


## Contour convexe [z ou x, y, ...] d'un ouvrant tracé, lu dans q à partir de i0 : étendue (a0, a1, y0, y1) et demi-plans pl
## (en z si side, sinon en x) pour PanelCut.
static func _contour(q: Array, i0: int, side: bool) -> Dictionary:
	var pts := PackedVector2Array()
	for i in range(i0, q.size(), 2):
		pts.append(Vector2(q[i], q[i + 1]))
	var ar := 0.0
	var bx := Rect2(pts[0], Vector2.ZERO)
	for i in pts.size():
		ar += pts[i].cross(pts[(i + 1) % pts.size()])
		bx = bx.expand(pts[i])
	var pl: Array[Vector4] = []
	for i in pts.size():
		var u := (pts[(i + 1) % pts.size()] - pts[i]).normalized() * signf(ar)
		pl.append(Vector4(0.0 if side else -u.y, u.x, -u.y if side else 0.0, u.y * pts[i].x - u.x * pts[i].y))
	return {"a0": bx.position.x, "a1": bx.end.x, "y0": bx.position.y, "y1": bx.end.y, "pl": pl}


## Ouvrant d découpé sur son vrai joint (sp : capot « hc », couvercle « lid ») : contour hp = [z, demi-largeur] vu de dessus,
## convexe, z croissant.
static func _top_contour(d: Dictionary, hp: Array, y0: float) -> void:
	var hw := 0.0
	for q: Array in hp:
		hw = maxf(hw, q[1])
	d.merge({"z0": float(hp[0][0]), "z1": float(hp[-1][0]), "y0": y0, "hx": [hw, hw], "hp": hp, "hz": true}, true)


func _cut_panels(cut: PanelCut, out: Array[Dictionary], edge: float) -> void:
	var defs: Array[Dictionary] = []
	for d in _pan_defs():
		if float(d["z1"]) > float(d["z0"]) and float(d["y1"]) > float(d["y0"]):
			defs.append(d)
	cut.run(defs, float(_m["W"]), edge)
	var ids := PackedInt32Array()
	ids.resize(defs.size())
	for i in defs.size():
		ids[i] = _panel(cut, i, defs[i], out)
	cut.mark(ids)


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


## Axe d'un ouvrant tracé : la coulissante pend à son rail du haut, un battant tourne sur son bord extérieur.
func _hang(pa: PackedVector3Array, d: Dictionary) -> Vector3:
	var bb := AABB(pa[0], Vector3.ZERO)
	for p in pa:
		bb = bb.expand(p)
	var slide: bool = float(d["s"]) != 0.0
	var xo := bb.end.x if float(d["hs"]) > 0.0 else bb.position.x
	var m := Vector3.ZERO
	var n := 0
	for p in pa:
		if (p.y > bb.end.y - 0.08) if slide else (absf(p.x - xo) < 0.08):
			m += p
			n += 1
	m /= maxf(1.0, n)
	return Vector3(m.x, bb.end.y, bb.get_center().z) if slide else Vector3(xo, bb.get_center().y, m.z)


## Ouvrant q de la coupe (PanelCut) en un panneau à part, posé 12 mm au-dessus de la caisse, qui tourne autour de sa
## charnière : sur le bord avant (hf > 0) ou arrière (hf < 0) du panneau, côté hs (0 = au milieu), en haut (top) ou à
## mi-hauteur. Rend son numéro (0 : trop petit) ; push = recul de la tôle qu'il couvrait quand il tombe.
func _panel(cut: PanelCut, q: int, d: Dictionary, out: Array[Dictionary]) -> int:
	if out.size() >= MAX_PNL:
		return 0
	var gap := 0.0 if car.type_id in FLUSH else 0.012
	var map := {}
	var pos := PackedVector3Array()
	var nrm := PackedVector3Array()
	var col := PackedColorArray()
	var idx := PackedInt32Array()
	var tl := PackedInt32Array()       # triangles de la caisse sous le panneau (_support)
	var zt := PackedInt32Array()       # et de toute sa zone : cette tôle part ou recule avec lui
	for t in cut.zone.size():
		if (cut.zone[t] >> q) & 1:
			zt.append(t)
		if (cut.pan[t] >> q) & 1 == 0:
			continue
		tl.append(t)
		for e in 3:
			var v := cut.tri[t * 3 + e]
			var j: int = map.get(v, -1)
			if j < 0:
				j = pos.size()
				map[v] = j
				pos.append(cut.pos[v] + cut.nrm[v] * gap)
				nrm.append(cut.nrm[v])
				var cc := cut.col[v]
				col.append(Color(cc.r, cc.g, cc.b, 1.0))
			idx.append(j)
	if idx.size() < 90:
		return 0
	var pid := out.size() + 1
	var e := _ext(pos, d["hf"])
	var hg := Vector3(float(d["hs"]) * float(e["x"]), e["yt"] if d["top"] else e["ym"], e["zb"])
	if d.has("pl") and not d.has("fst"):
		hg = _hang(pos, d)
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
	out.append({"mesh": mesh, "hg": hg, "id": pid, "part": d["part"], "push": d["push"], "back": -(d["ax"] as Vector3), "pt": tl, "zt": zt})
	return pid


## Moteur modélisé sous le capot (voitures et camions à capot : voir EngineBay), posé caché ; le capot qui s'ouvre,
## se plie ou part le dévoile (_reveal_engine). Les camions à cabine avancée n'ont pas de capot.
func _setup_engine(body_mi: MeshInstance3D, defs: Dictionary, stats: Array[MeshInstance3D]) -> void:
	var hood := {}
	for p in _parts:
		if p.get("cover", false):
			hood = p
	if hood.is_empty() or _hid.has("malle"):      # malle avant sous le capot : le moteur est derrière
		return
	var id: String = car.type_id
	var own: bool = _hid.has("moteur")      # moteur modelé avec la voiture : déjà à sa place
	if own and Quality.xq():
		id += "_xq"
	if not _engine_cache.has(id):
		var rear: bool = hood["lo"]["k"] == "trunk"
		if own:
			_engine_cache[id] = _own_engine(_hid["moteur"])
		elif _m.has("tient") and not rear:
			var cb := _coque_bay(body_mi.get_parent(), hood, stats)
			_engine_cache[id] = EngineBay.build(cb[0], _m, _t, false, cb[2], cb[1])
			_engine_cache[id]["tab"] = cb[3]
		else:
			_engine_cache[id] = EngineBay.build(hood["box"], _m, _t, rear, null if rear else _engine_shell(body_mi.get_parent(), hood["box"], defs, stats))
	if own:
		for mi: MeshInstance3D in _hid["moteur"]:
			mi.get_parent().remove_child(mi)
			mi.queue_free()
		_hid.erase("moteur")
	var d: Dictionary = _engine_cache[id]
	_tab_z = d.get("tab", -100.0)
	_core = d.get("core", [])
	_engine = MeshInstance3D.new()
	_engine.name = "moteur"
	_engine.mesh = d["mesh"]
	var ks: Array = d["mats"]
	for i in ks.size():
		var sm := CarMats.v_mat(ks[i], car.type_id) if own else EngineBay.src_mat(ks[i])
		_engine.set_surface_override_material(i, _part_mat(sm, false, d.has("tab")))
	_engine.extra_cull_margin = 0.6
	_engine.visible = false
	body_mi.get_parent().add_child(_engine)


## Moteur modelé avec la voiture (groupes hid « moteur », clé pal ; web : palGeo) : une surface par finition, teinte et
## occlusion dans les sommets ; tab = z du tablier contre lequel il s'écrase.
func _own_engine(ms: Array) -> Dictionary:
	# Le rendu Compatibilité lit les couleurs de sommets en sRGB (Mobile : linéaires), comme dans _merge_hid.
	var srgb := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var mesh := ArrayMesh.new()
	var ks: Array[String] = []
	for mi: MeshInstance3D in ms:
		var a := mi.mesh.surface_get_arrays(0)
		if srgb:
			var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
			for i in c.size():
				var e := c[i].linear_to_srgb()
				e.a = c[i].a
				c[i] = e
			a[Mesh.ARRAY_COLOR] = c
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		ks.append(String(mi.name).split("__")[2])
	return {"mesh": mesh, "mats": ks, "tab": float(_m["tab"]), "core": core_own(range(mesh.get_surface_count()).map(func(i: int) -> Array: return mesh.surface_get_arrays(i)), _m["tab"])}


## Compartiment modelé (coque, clé tient ; web : engBay) : le moteur se loge entre le tablier, les demi-blocs, le plancher et le
## fond de la calandre, sous le dessus du capot. Rend [boîte, hauteur du plancher, enveloppe, z du tablier].
func _coque_bay(root: Node, hood: Dictionary, stats: Array[MeshInstance3D]) -> Array:
	var b: AABB = hood["box"]
	var ms := []
	for mi in stats:
		if is_instance_valid(mi) and _own_of(mi.name) == "":
			ms.append(_mesh_tris(mi.mesh, _rel_xf(mi, root)))
	var y0 := INF
	var zt := -INF
	var zr: float = _m["hcr"][0][0] if _m.has("hcr") else b.position.z      # bord arrière creux : son milieu, pas ses coins
	for mt: Array in ms:
		for v: Vector3 in mt[0]:
			if v.z > zr + 0.1 and v.z < b.end.z - 0.3:
				y0 = minf(y0, v.y)
	for mt: Array in ms:
		for v: Vector3 in mt[0]:
			if absf(v.x) < 0.6 and v.y > y0 - 0.12 and v.y < y0 + 0.05 and v.z < zr + 0.02:
				zt = maxf(zt, v.z)
	y0 += 0.005
	var ha: Array = (hood["mi"] as MeshInstance3D).mesh.surface_get_arrays(0)
	var P: PackedVector3Array = ha[Mesh.ARRAY_VERTEX]
	var N: PackedVector3Array = ha[Mesh.ARRAY_NORMAL]
	var yt := b.end.y
	for i in P.size():
		if N[i].y > 0.45:      # dessus du capot, sans sa retombée avant
			yt = minf(yt, P[i].y + (hood["m"] as Node3D).position.y)
	var hb := AABB(Vector3(b.position.x, yt, zt - 0.045), Vector3(b.size.x, b.end.y - yt, b.end.z - zt + 0.045))
	var sh := EngineBay.Shell.new(hb.position.z, y0, hb.end.y)
	for mt: Array in ms:
		sh.add(mt[0], mt[1])
	sh.close(true)
	return [hb, y0, sh, zt]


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
## - coffre vide (moteur pour rc) : apparaît quand le couvercle s'ouvre ou part (la tôle dessous disparaît) ;
## - passage de roue : apparaît quand l'aile est arrachée (la tôle dessous disparaît) ;
## - malle avant (malle, sp et rc) : sous le capot d'une voiture à moteur arrière, à la place du moteur ;
## - compartiment de charge (bay, u4) : commun à la coulissante et aux battants, apparaît dès que l'un d'eux s'ouvre ou part.
func _setup_hid() -> void:
	if _hid.is_empty():
		return
	var id := car.type_id + ("_xq" if Quality.xq() else "")
	if not _hid_cache.has(id):
		_hid_cache[id] = _merge_hid(_hid)
	var merged: Dictionary = _hid_cache[id]
	var ek := "trunkin" if _eng.z < 0.0 else "malle"      # moteur modelé : derrière les sièges, ou dans malle s'il est devant (o8)
	if merged.has(ek) and merged.has("malle"):
		if not _core_cache.has(id):
			_core_cache[id] = core_own([(merged[ek] as ArrayMesh).surface_get_arrays(0)])
		_core = _core_cache[id]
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
				if p.has("pid") and p["lo"]["k"] in ["door", "slide", "leaf"] and float(p["lo"]["s"]) * c.x > 0.0:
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
						or (key == "malle" and k == "hood") \
						or (key == "bay" and k in ["slide", "leaf"]) \
						or (key.begins_with("arch") and k == "fender" and float(p["lo"]["s"]) * c.x > 0.0):
					p["rev"] = mi


## Habitacle visible dès Standard, modèles à ouvrants tracés (pan, u4) : un seul maillage, couleur et occlusion dans les
## sommets ; en xHigh il garde une matière par morceau.
func _merge_int(ints: Array[MeshInstance3D]) -> void:
	if ints.is_empty() or Quality.xq() or not _m.has("pan") or not sees_in(car.type_id):
		return
	var id := car.type_id + "#int"
	if not _hid_cache.has(id):
		_hid_cache[id] = _merge_hid({"int": ints})
	var mi := MeshInstance3D.new()
	mi.name = "int__int__mix"
	mi.mesh = (_hid_cache[id] as Dictionary)["int"]
	mi.material_override = _part_mat(_hid_src(), false, false, true)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ints[0].get_parent().add_child(mi)
	car.interior.assign([mi])      # la vue cockpit le cache à la place des morceaux
	for o in ints:
		o.get_parent().remove_child(o)
		o.queue_free()


## Matériau source des structures cachées fixes (couleur des sommets = couleur et occlusion), commun à toutes les voitures.
static func _hid_src() -> StandardMaterial3D:
	if _hid_src_m == null:
		_hid_src_m = StandardMaterial3D.new()
		_hid_src_m.albedo_color = Color.WHITE
		_hid_src_m.vertex_color_use_as_albedo = true
		_hid_src_m.roughness = 0.75
		_hid_src_m.metallic = 0.25
	return _hid_src_m


func _merge_hid(src: Dictionary) -> Dictionary:
	var mats: Dictionary = _m.get("mats", {})
	var out := {}
	# Le rendu Compatibilité lit les couleurs de sommets en sRGB (Mobile : linéaires). Converties seulement pour les modèles à
	# ouvrants tracés (pan, u4), dont la soute et l'habitacle se voient de près ; les autres gardent leur aspect.
	var srgb: bool = _m.has("pan") and RenderingServer.get_current_rendering_method() == "gl_compatibility"
	for key: String in src:
		var pos := PackedVector3Array()
		var nrm := PackedVector3Array()
		var col := PackedColorArray()
		var idx := PackedInt32Array()
		var wall := PackedVector2Array()      # habitacle : la tôle qui le couvre (_walled)
		for mi: MeshInstance3D in src[key]:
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
			if a[Mesh.ARRAY_TEX_UV2] != null:
				wall.resize(o)
				wall.append_array(a[Mesh.ARRAY_TEX_UV2])
			var xf := mi.transform
			for i in P.size():
				pos.append(xf * P[i])
				nrm.append(xf.basis * N[i])
				var occ: float = (C as PackedColorArray)[i].r if C != null else 1.0
				if srgb:
					occ = pow(occ, 2.2)      # l'occlusion du modèle, elle, garde le rendu des autres pièces
				var cv := Color(float(ca[0]) * occ, float(ca[1]) * occ, float(ca[2]) * occ)
				col.append(cv.linear_to_srgb() if srgb else cv)
			if I == null:
				for i in P.size():
					idx.append(o + i)
			else:
				# rr : haut-parleur des portes arrière à 9 cm de la garniture dans le modèle, retiré.
				var air := car.type_id == "rr" and mat == "dark" and key.begins_with("din") and key.ends_with("0")
				for q in range(0, I.size(), 3):
					if air and (xf * P[I[q]]).z < -1.4:
						continue
					for e in 3:
						idx.append(o + int(I[q + e]))
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = pos
		arr[Mesh.ARRAY_NORMAL] = nrm
		arr[Mesh.ARRAY_COLOR] = col
		arr[Mesh.ARRAY_INDEX] = idx
		if not wall.is_empty():
			wall.resize(pos.size())
			arr[Mesh.ARRAY_TEX_UV2] = wall
		if key.begins_with("din"):
			arr = BodyMesh.refine(arr, 0.2)      # l'habillage de porte se creuse comme ce qui est posé dessus
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out[key] = mesh
	return out


## Coffre qui s'ouvre (rev : coffre vide dessous) : il apparaît et la tôle du couvercle disparaît. Le compartiment de charge
## est commun à plusieurs ouvrants : chacun perce sa propre tôle (hol).
func _reveal_hid(p: Dictionary, hole: bool) -> void:
	if p.has("din"):
		(p["din"] as Node3D).visible = true
	if not hole or not p.has("rev"):
		return
	if p.get("hol", false):
		return
	p["hol"] = true
	(p["rev"] as Node3D).visible = true
	if p.has("pid"):
		_pnl[int(p["pid"]) - 1] = Vector4(0.0, 0.0, 0.0, 2.0)
		_dirty = true


## Structure modelée derrière l'ouvrant p (clé tient du modèle ; web : nuB) : demi-bloc sous l'aile, feuillures et habitacle
## sous la porte. La caisse s'ouvre vraiment, au lieu d'une tôle reculée.
func _bare(p: Dictionary) -> bool:
	var k: String = p["lo"]["k"]
	return _m.has("tient") and (k == "fender" or (k == "door" and sees_in(car.type_id)))


## Ouvrant qui emporte le maillage k d'après le modèle (clé tient : {clé de groupe : genre}) : door, fender, trunk ; "" : aucun,
## il reste sur la caisse (coque) ; null : à déduire des contacts (_sup_build).
func _own_of(k: String) -> Variant:
	var bits := k.split("__")
	if bits.size() >= 3 and bits[1] == "cell":
		return ""      # cellule fixe de l'habitacle : toujours sur la caisse, sans coque modelée
	return (_m.get("tient", {}) as Dictionary).get(bits[1]) if bits.size() >= 3 and bits[0] in ["static", "int"] else null


## Le capot s'ouvre, se plie ou part : le moteur apparaît et la tôle qu'il couvrait disparaît.
func _reveal_engine(p: Dictionary) -> void:
	if p.has("pid") and _bare(p):
		_pnl[int(p["pid"]) - 1] = Vector4(0.0, 0.0, 0.0, 2.0)
		_dirty = true
	if p.has("rev") and p["lo"]["k"] in ["hood", "trunk", "slide", "leaf"]:
		_reveal_hid(p, true)
	if p.has("lo") and p["lo"].has("gate") and p.has("pid"):
		_pnl[int(p["pid"]) - 1] = Vector4(0.0, 0.0, 0.0, 2.0)
		_glass_drop(p)
		_dirty = true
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
		var back: Vector3 = (pd["push"] as Vector3 if (pd["push"] as Vector3) != Vector3.ZERO else pd["back"] as Vector3).normalized() * 0.012
		_pnl[int(pd["id"]) - 1] = Vector4(back.x, back.y, back.z, 1.0)
		_dirty = true
	part["done"] = false
	part["key"] = "panel"
	part["panel"] = true
	var pb: AABB = (pd["mesh"] as Mesh).get_aabb()
	part["box"] = AABB(hg + pb.position, pb.size)
	part["mi"] = mi                    # pour plier le panneau (instance uniform pfold)
	part["len"] = 0.0 if part["lo"].has("gate") else pb.size.z    # longueur du panneau, de la charnière au bout libre (0 : hayon vertical, jamais plié)
	part["pt"] = pd["pt"]
	part["zt"] = pd["zt"]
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
	var zf0 := float(hz[0]) + 0.05 if hz != null else hl - 1.0
	var zr0 := float(tz[0]) - 0.05 if tz != null else -hl + 1.0
	var zf := minf(zf0, hl - (0.6 if cab else 0.9))
	var zr := maxf(zr0, -hl + 0.9)
	_crush_g = Vector4(zf, zr, by, hl)
	_zone0 = Vector2(zf0, zr0)
	var boxes: Dictionary = _m.get("boxes", {})
	var gb: Array = boxes.get("glass", [0.0, 0.0, -hl * 0.4, 0.0, 0.0, hl * 0.4])
	_roof_front = float(_m["zWF"]) if car.type_id in ["cy", "jp"] and _m.get("zWF") != null else hl + 1.0
	_crush_h = Vector4(_top, float(_m.get("W", _t["W"])) * 0.5, float(gb[2]), float(gb[5]))
	var truck: bool = _t["cat"] == "truck"
	var bot: Variant = _m.get("bot")
	_frame_y = maxf(float(_t["ride"]), float(bot) if bot != null else 0.0) + (0.2 if truck else 0.1) + float(_t.get("ub", 0.0))
	# _crush garde l'échelle d'origine : décrochages et petites pièces en dépendent.
	var c0 := Vector2(minf(0.72, (hl - zf0) * 0.6), minf(0.68, (zr0 + hl) * 0.6))
	_crush_max = c0 * (0.7 if truck else 1.0)
	_crush_k = Vector2(minf(0.72, (hl - zf) * 0.6), minf(0.68, (zr + hl) * 0.6)) / c0
	# Part de l'enfoncement gardée et limites : 40 % de la zone côté moteur, 50 % de l'autre (_setup_core), 20 cm sur les flancs.
	var tk := 0.7 if truck else 1.0
	_dent_gain = Vector4(0.225 * (hl - zf), 0.225 * (zr + hl), 0.136, 0.2 * tk)
	_dent_cap = Vector4(0.4 * (hl - zf) * tk, 0.4 * (zr + hl) * tk, float(_t["W"]) * 0.25, float(_t["ride"]) + float(_t["H"]) * 0.4)
	# Toit : il s'arrête à 6 cm au-dessus des yeux du pilote (vue cockpit) ; le panneau s'affaisse
	# encore de 45 % au milieu (car_dent.gdshaderinc), d'où le facteur 1,45.
	var eye := CarCockpit.eye(car.type_id, false) # limite historique de déformation, indépendante du cadrage
	_roof_max = clampf((_top - eye.y - 0.06) / 1.45, 0.05, 0.28)


## Bloc moteur rigide : celui qui est affiché (moteur commun ou modelé, _engine_cache), à défaut une boîte autour de _m.eng.
## Le côté sans moteur s'enfonce un peu plus ; les montants sont les bords des portes. Même calcul : coreInit (jeu web).
func _setup_core() -> void:
	var c: Array = _core
	if c.is_empty():
		c = [_eng - Vector3(0.35, 0.3, 0.4), _eng + Vector3(0.35, 0.3, 0.4), _eng.z - signf(_eng.z) * 0.6]
	var a: Vector3 = c[0]
	var b: Vector3 = c[1]
	var sg := 1.0 if a.z + b.z > 0.0 else -1.0
	_core_a = Vector4(a.x, a.y, a.z, c[2])
	_core_b = Vector4(b.x, b.y, b.z, sg)
	_core_max = minf(0.1, 0.6 * maxf(0.0, a.z - _core_a.w if sg > 0.0 else _core_a.w - b.z))
	if sg > 0.0:
		_dent_cap.y *= 1.25
	else:
		_dent_cap.x *= 1.25
	var zs: Array[float] = []
	for p in _parts:
		if not p.has("box") or not p.has("lo") or not p["lo"]["k"] in ["door", "slide"]:
			continue
		var bx: AABB = p["box"]
		for z: float in [bx.position.z, bx.end.z]:
			if zs.size() < 4 and not zs.any(func(v: float) -> bool: return absf(v - z) < 0.35):
				zs.append(z)
	while zs.size() < 4:
		zs.append(99.0)
	_posts = Vector4(zs[0], zs[1], zs[2], zs[3])


## Le bloc recule quand la tôle bute sur lui : chaque côté selon la poussée devant lui, jamais en arrière.
func _core_step() -> void:
	var sg := _core_b.w
	if sg == 0.0:
		return
	var hl := _crush_g.w
	var room := 0.85 * maxf(0.05, (hl - _core_b.z if sg > 0.0 else hl + _core_a.z) - 0.09)
	var x := (_core_b.x - _core_a.x) * 0.5
	var xc := (_core_a.x + _core_b.x) * 0.5
	for i in 2:
		disp_at(Vector3(xc + (x if i else -x), (_core_a.y + _core_b.y) * 0.5, sg * hl))
		var s := absf(_mz) * (_dent_gain.x if sg > 0.0 else _dent_gain.y)
		_core_lr[i] = maxf(_core_lr[i], _core_max * smoothstep(0.0, 1.0, (s - 0.5 * room) / room))
	_core_r.x = (_core_lr.x + _core_lr.y) * 0.5
	_core_r.y = clampf((_core_lr.y - _core_lr.x) / (2.0 * x), -0.05, 0.05)


## Bloc d'un moteur modelé : 6 à 94 % de la surface de ses tôles sur chaque axe, sans les grandes parois (jeu web : coreOf).
## ms : tableaux de maillages ; tab : z de la cloison, sinon le fond de la pièce. Renvoie [coin bas, coin haut, cloison].
static func core_own(ms: Array, tab: Variant = null) -> Array:
	var tri := PackedVector4Array()      # centre, surface
	var lo := Vector3.INF
	var hi := -Vector3.INF
	var sum := 0.0
	for a: Array in ms:
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var ix := PackedInt32Array()
		if a[Mesh.ARRAY_INDEX] != null:
			ix = a[Mesh.ARRAY_INDEX]
		var n := ix.size() if not ix.is_empty() else v.size()
		for t in range(0, n - 2, 3):
			var p := v[ix[t]] if not ix.is_empty() else v[t]
			var q := v[ix[t + 1]] if not ix.is_empty() else v[t + 1]
			var r := v[ix[t + 2]] if not ix.is_empty() else v[t + 2]
			if maxf(p.distance_to(q), maxf(q.distance_to(r), r.distance_to(p))) > 0.55:
				continue
			var c := (p + q + r) / 3.0
			var s := (q - p).cross(r - p).length()
			tri.append(Vector4(c.x, c.y, c.z, s))
			lo = lo.min(c)
			hi = hi.max(c)
			sum += s
	if tri.size() < 400:      # bac à bagages : le moteur n'est pas là
		return []
	var a0 := Vector3.ZERO
	var b0 := Vector3.ZERO
	for e in 3:
		var l := []
		for t in tri:
			l.append(Vector2(t[e], t.w))
		l.sort()
		var s := 0.0
		var got := false
		for t: Vector2 in l:
			s += t.y
			if not got and s >= 0.06 * sum:
				a0[e] = t.x
				got = true
			if s >= 0.94 * sum:
				b0[e] = t.x
				break
	return [a0, b0, (float(tab) if tab != null else lo.z) if a0.z > 0.0 else hi.z]


## Recul visible du bout avant (side 1) ou arrière (-1) à hauteur de pare-chocs : la tôle la plus en avant touche la première.
func nose(side: float) -> float:
	var m := 9.0
	for x: float in [-0.6, -0.3, 0.0, 0.3, 0.6]:
		m = minf(m, -side * disp_at(Vector3(x * float(_t["W"]) * 0.5, float(_t["ride"]) + float(_t["H"]) * 0.5, side * _crush_g.w)).z)
	return maxf(m, 0.0)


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


## Déformation en p dans l'état st (freeze), plis compris si wr (dent_wr) en a : forme d'une pièce arrachée (DebrisShape).
func disp_in(st: Dictionary, p: Vector3, wr := Vector3.ZERO) -> Vector3:
	var now := [_dc, _dv, _crush, _roof_x, _bend, _core_r]
	_dc = st["dc"]
	_dv = st["dv"]
	_crush = st["crush"]
	_roof_x = st["roof_x"]
	_bend = st["bend"]
	_core_r = st["core_r"]
	var d := disp_at(p, wr)
	_dc = now[0]
	_dv = now[1]
	_crush = now[2]
	_roof_x = now[3]
	_bend = now[4]
	_core_r = now[5]
	return d


## La voiture continue de se froisser : la pièce node, qui la quitte, garde la forme qu'elle a. Ses matières déformables sont
## copiées (mêmes shaders) avec l'état du moment, partagées tant que la voiture n'a pas changé. Renvoie cet état.
func freeze(node: Node3D) -> Dictionary:
	var k := hash([_dc, _dv, _crush, _roof_x, _bend, _core_r])
	if int(_frz.get("k", 0)) != k:
		_frz = {"k": k, "m": {}, "dc": _dc.duplicate(), "dv": _dv.duplicate(), "crush": _crush, "roof_x": _roof_x, "bend": _bend, "core_r": _core_r}
	var ms: Dictionary = _frz["m"]
	for q: Node in [node] + node.find_children("*", "MeshInstance3D", true, false):
		var mi := q as MeshInstance3D
		var m := mi.material_override as ShaderMaterial if mi else null
		if m == null or m.get_shader_parameter("dent_c") == null:
			continue
		if not ms.has(m):
			ms[m] = m.duplicate()
			_put(ms[m], _frz)
		mi.material_override = ms[m]
	return _frz


## Écrit l'état st (freeze) dans la matière m. Il a ses propres listes de bosses : celles de la voiture, partagées avec ses
## matières, changeraient aussi la pièce tombée au choc suivant.
static func _put(m: ShaderMaterial, st: Dictionary) -> void:
	var dc: PackedVector4Array = st["dc"]
	var n := 0
	for i in dc.size():
		if dc[i].w > 0.0:
			n = i + 1
	m.set_shader_parameter("dent_c", dc)
	m.set_shader_parameter("dent_v", st["dv"])
	m.set_shader_parameter("dent_n", n)
	m.set_shader_parameter("crush", st["crush"])
	m.set_shader_parameter("roof_x", st["roof_x"])
	m.set_shader_parameter("bend", st["bend"])
	m.set_shader_parameter("core_r", st["core_r"])


# Bruits de car_dent.gdshaderinc (dh, dn, dr), pour quelques points d'une pièce qui tombe.
static func _dh(p: Vector3) -> float:
	p = (p * 0.1031).posmod(1.0)
	var k := p.x * (p.z + 31.32) + p.y * (p.y + 31.32) + p.z * (p.x + 31.32)
	return fposmod((p.x + p.y + 2.0 * k) * (p.z + k), 1.0)


static func _dn(p: Vector3) -> float:
	var i := p.floor()
	var f := p - i
	f = f * f * (Vector3(3.0, 3.0, 3.0) - 2.0 * f)
	return lerpf(lerpf(lerpf(_dh(i), _dh(i + Vector3(1, 0, 0)), f.x), lerpf(_dh(i + Vector3(0, 1, 0)), _dh(i + Vector3(1, 1, 0)), f.x), f.y),
		lerpf(lerpf(_dh(i + Vector3(0, 0, 1)), _dh(i + Vector3(1, 0, 1)), f.x), lerpf(_dh(i + Vector3(0, 1, 1)), _dh(i + Vector3(1, 1, 1)), f.x), f.y), f.z)


## Crête (dr) centrée sur 0.
static func _dr(p: Vector3) -> float:
	return 0.5 - absf(2.0 * _dn(p) - 1.0)


## Plis d'une bosse (wr dans dent_disp), en part de sa profondeur ; f : profil de la bosse, vn : sa direction.
static func _wrinkle(wr: Vector3, f: float, vn: Vector3, q: Vector3, w: float) -> float:
	var ring := f * (1.0 - f) * 4.0
	var qq := q * wr.x + Vector3(w, w, w)
	var tl := vn.cross(Vector3.UP if absf(vn.y) < 0.9 else Vector3.RIGHT).normalized()
	var ph := (q.dot(tl.cross(vn)) + absf(q.dot(tl)) * 0.9) * wr.x * 0.62 + w
	var r := (0.5 - absf(2.0 * fposmod(ph, 1.0) - 1.0)) * 0.95 + _dr(qq) * 0.3
	if wr.z > 0.5:
		r += _dr(qq * 2.3 + Vector3(3.7, 3.7, 3.7)) * 0.4
	r += ((_dn(qq * 0.6 + Vector3(9, 9, 9)) - 0.5) * 0.35 + _dr(qq * 1.9 + Vector3(9, 9, 9)) * 0.45) * f * (1.0 - ring)
	return 0.7 * wr.y * r * (ring + 0.25 * f)


## Pli en travers d'une zone écrasée (pl dans dent_disp), centré sur 0 ; side : 0 devant, 1 derrière.
static func _pleat(p: Vector3, t: float, side: float) -> float:
	var g := _dn(Vector3(p.x * 2.4, p.y * 2.4, lerpf(1.7, 5.9, side))) - 0.5
	return absf(fposmod(clampf(t * (1.0 + 0.3 * g), 0.0, 1.0) * 3.2 + 0.35 * g + p.x * 0.4 + side * 0.5, 1.0) - 0.5) * 2.0 - 0.5


## Même calcul que dent_disp (car_dent.gdshaderinc), sans les plis (sauf wr : dent_wr) :
## sert à déplacer les pièces, phares et accessoires avec la tôle.
func disp_at(p: Vector3, wr := Vector3.ZERO) -> Vector3:
	# Même transition entre la baie et le pavillon que dans dent_disp.
	var pane := smoothstep(_roof_front - 0.32, _roof_front, p.z) if _crush.z > 0.0 else 0.0
	var panel := smoothstep(0.76, 1.0, (p.y - _crush_g.z) / maxf(0.1, _crush_h.x - _crush_g.z)) * (1.0 - pane) if _crush.z > 0.0 else 1.0
	var m := Vector3.ZERO      # enfoncement voulu
	var o := Vector3.ZERO      # plis, bourrelets, ailes gonflées
	var raw := Vector3.ZERO    # recul avant réduction et limite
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
		if r > c.w * 1.91:
			continue
		var u := q / maxf(r, 1e-4)
		var w := _dv[i].w
		var lob := 1.0 + 0.17 * sin(u.dot(Vector3(2.9, 1.7, 3.3)) * 2.2 + w) + 0.1 * sin(u.dot(Vector3(-1.3, 3.1, 2.1)) * 2.9 + w * 1.7)
		var s := r / (c.w * lob)
		var f := 1.0 - smoothstep(0.58, 0.95, s)
		f = lerpf(f, pow(1.0 - minf(s, 1.0), 1.5), maxf(sw, sz) * smoothstep(0.45, 1.0, c.w) * 0.4)
		var depth := a * f * _dent_gain.z
		var j := 0.0
		if wr.y > 0.0 and f > 0.003 and f < 0.997:
			j += _wrinkle(wr, f, v / maxf(a, 1e-4), q, w) * minf(a, 0.3) / maxf(a, 1e-4)
		if s > 0.8 and s < 1.5:      # tôle qui bombe autour du creux (rim du shader)
			j -= smoothstep(0.8, 1.0, s) * (1.0 - smoothstep(1.0, 1.5, s)) * 0.23 * minf(a, 0.3) / a
		var l := panel if v.y < -0.9 * a else 1.0
		var l0 := 0.0 if r > c.w * 1.7 else l
		if sw > 0.0 and p.y < _frame_y + 0.25:
			var e := _crush_h.y + signf(v.x) * p.x
			var d0 := a * f
			l0 *= lerpf(1.0, minf(1.0, maxf(d0 - maxf(e - 0.1, 0.0), 0.45 * maxf(d0 - 0.1, 0.0)) / d0) * (1.0 - 0.8 * smoothstep(0.2, 0.8, absf(p.z - c.z) / _crush_g.w)) if d0 > 0.001 else 0.0, sw * (1.0 - smoothstep(_frame_y, _frame_y + 0.25, p.y)))
			l *= lerpf(1.0, minf(1.0, maxf(depth - maxf(e - 0.1, 0.0), 0.45 * maxf(depth - 0.1, 0.0)) / maxf(depth, 0.01)) * (1.0 - 0.8 * smoothstep(0.2, 0.8, absf(p.z - c.z) / _crush_g.w)), sw * (1.0 - smoothstep(_frame_y, _frame_y + 0.25, p.y)))
		m += v * f * l
		raw += v * (f + j) * l0
		o += v * Vector3(0.35 + 0.64 * smoothstep(0.4, 0.6, a), 1.0, 0.5) * j * l
	var hl := _crush_g.w
	# Tassement de zone ; pour les décrochages (raw), celui de la zone d'origine (_zone0).
	for e in 2:
		var sd := 1.0 if e == 0 else -1.0
		var c := _crush[e]
		if c <= 0.0:
			continue
		if sd * p.z > sd * _crush_g[e]:
			var k: float = c * _crush_k[e] * (1.0 + _core_r[2 + e] * clampf(p.x / _crush_h.y, -1.0, 1.0))
			m.z -= sd * k * _zone_t(p, e, _crush_g[e])
			o += _zone_fold(p, e, k, _crush_g[e], wr.y > 0.0)
			o.y += k * _zone_t(p, e, _crush_g[e]) * (0.08 - 0.17 * absf(sin(p.x * 3.3 + (0.7 if e == 0 else 2.0))) + 0.03 * sin(p.x * 11.0 + p.y * 3.0))      # pare-chocs et traverses se tordent
		if sd * p.z > sd * _zone0[e]:
			raw.z -= sd * c * _zone_t(p, e, _zone0[e])
			raw += _zone_fold(p, e, c, _zone0[e], false)
	_mz = m.z
	var d := _limit(p, m, o)
	raw -= d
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
	_raw = (raw + d).clamp(-lim, lim)
	return d.clamp(-lim, lim)


## Avancée dans la zone tassée e (0 avant, 1 arrière) qui commence en gz : 0 au début, 1 au bout.
func _zone_t(p: Vector3, e: int, gz: float) -> float:
	var hl := _crush_g.w
	return clampf((p.z - gz) / (hl - gz) if e == 0 else (gz - p.z) / (hl + gz), 0.0, 1.0)


## Capot en toit et ailes gonflées d'une zone tassée de k mètres.
func _zone_fold(p: Vector3, e: int, k: float, gz: float, pleat: bool) -> Vector3:
	var t := _zone_t(p, e, gz)
	var top := smoothstep(_crush_g.z - 0.2, _crush_g.z + 0.02, p.y)
	var fold := (1.0 - absf(2.0 * t - 0.9) / 1.1) * smoothstep(0.0, 0.12, t)
	return Vector3(signf(p.x) * k * (0.28 if e == 0 else 0.26) * sin(PI * t) * smoothstep(_crush_h.y * 0.55, _crush_h.y * 0.92, absf(p.x)) * 1.05,
		k * ((0.36 if e == 0 else 0.32) + (0.16 * _pleat(p, t, float(e)) if pleat else 0.0)) * fold * top, 0.0)


## Recul avant limite : les pièces lâchent au même choc quelle que soit la profondeur affichée.
func _rip_at(p: Vector3) -> Vector3:
	disp_at(p)
	return _raw


static func _sat(x: float, c: float) -> float:
	var q := x * x / (c * c)
	return x / sqrt(sqrt(1.0 + q * q))


## Même calcul que dent_limit (car_dent.gdshaderinc) : enfoncement voulu m réduit et saturé, plis w, bloc moteur rigide.
func _limit(p: Vector3, m: Vector3, w: Vector3) -> Vector3:
	var hl := _crush_g.w
	var front := p.z > 0.0
	var t := clampf((p.z - _crush_g.x) / (hl - _crush_g.x) if front else (_crush_g.y - p.z) / (hl + _crush_g.y), 0.0, 1.0)
	var cap := _dent_cap.x if front else _dent_cap.y
	var q := 0.0
	for i in 4:
		q = maxf(q, 1.0 - smoothstep(0.06, 0.22, absf(p.z - _posts[i])))
	var post := 1.0 - 0.35 * q
	var rail := 1.0 - 0.3 * (1.0 - smoothstep(0.03, 0.2, absf(absf(p.x) - _dent_cap.z))) * (1.0 - smoothstep(0.08, 0.25, absf(p.y - _dent_cap.w)))
	m.x *= _dent_gain.z * post
	m.z *= lerpf(_dent_gain.y, _dent_gain.x, smoothstep(-0.5, 0.5, p.z)) * rail
	var cx := _dent_gain.w * post
	if _core_b.w == 0.0:
		return Vector3(_sat(m.x, cx), m.y, _sat(m.z, (0.05 + cap * t) * rail)) + w
	var a := Vector3(_core_a.x, _core_a.y, _core_a.z)
	var b := Vector3(_core_b.x, _core_b.y, _core_b.z)
	var c := (a + b) * 0.5
	var h := (a - p).max(p - b).max(Vector3.ZERO)
	var sg := _core_b.w
	var r := _core_r.x + _core_r.y * (p.x - c.x)
	var ri := maxf(r, 0.0) if (1.0 if front else -1.0) == sg else 0.0
	var o := p.z - b.z if front else a.z - p.z
	var up := p.y - b.y
	var kx := smoothstep(-0.5, 0.0, o)
	var wv := (1.0 - smoothstep(0.45 * kx, 0.3 + 0.65 * kx, h.x)) * (1.0 - smoothstep(0.4 * kx, 0.25 + 0.65 * kx, a.y - p.y))
	var cn := lerpf(cap, minf(cap, ri + 0.85 * maxf((hl - b.z if front else hl + a.z) - 0.09, 0.0)), wv * (1.0 - smoothstep(0.1, 0.5, up)))
	var k := smoothstep(0.0, 0.15, o)
	wv *= 1.0 - smoothstep(0.2 * k, 0.08 + 0.37 * k, up)
	var cz := 0.05 + cn * t
	cz = lerpf(cz, minf(cz, ri + 0.85 * maxf(o - 0.09, 0.0)) * (0.75 + 0.25 * sin(p.x * 6.5 + p.y * 4.1 + 1.0)), wv) * rail + 0.002
	m.z = _sat(m.z, cz)
	w.z = lerpf(w.z, _sat(w.z, 0.6 * maxf(o - 0.08 + ri - absf(m.z), 0.0) + 0.001), wv)
	var wx := (1.0 - smoothstep(0.0, 0.15, h.y)) * (1.0 - smoothstep(0.0, 0.15, h.z))
	m.x = _sat(m.x, lerpf(cx, minf(cx, 0.78 * h.x), wx) + 0.002)
	w.x = lerpf(w.x, _sat(w.x, 0.6 * maxf(h.x - absf(m.x), 0.0) + 0.001), wx)
	var d := m + w
	var z := p.z + d.z
	var wt := (1.0 - smoothstep(0.0, 0.2, h.x)) * (1.0 - smoothstep(0.0, 0.2, maxf(maxf(a.z - z, z - b.z), 0.0))) * smoothstep(-0.05, 0.0, up)
	if d.y < 0.0:
		d.y = lerpf(d.y, _sat(d.y, 0.7 * maxf(up, 0.0) + 0.002), wt)
	var s := (p.z - _core_a.w) * sg
	var l := a.z - _core_a.w if sg > 0.0 else _core_a.w - b.z
	h.z = maxf(maxf(p.z - b.z if sg > 0.0 else a.z - p.z, -s), 0.0)
	return d.lerp(Vector3(sg * _core_r.y * (p.z - c.z), 0.0, -sg * r) * clampf(s / maxf(l, 0.01), 0.0, 1.0), 1.0 - smoothstep(0.0, 0.03, h.length()))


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


## Recul moyen de la tôle aux points d'accroche d'une pièce ou d'un feu (_sup_anc), à défaut à son pivot.
func _an_at(e: Dictionary) -> Vector3:
	if not e.has("an"):
		var d := disp_at(e["p0"])
		_an_mz = _raw.z
		return d
	var s := Vector3.ZERO
	_an_mz = 0.0
	var an: PackedVector3Array = e["an"]
	for a in an:
		s += disp_at(a)
		_an_mz += _raw.z / an.size()
	return s / an.size()


## Pièce tenue par ses deux pieds (th 999, aileron de w2) : elle pivote avec eux et suit la pente de la tôle. Oriente nd et
## renvoie le recul de son pivot ; les autres pièces gardent leur orientation (_an_at).
func _an_tilt(p: Dictionary, nd: Node3D) -> Vector3:
	if float(p["th"]) <= 900.0 or not p.has("an"):
		return _an_at(p)
	var an: PackedVector3Array = p["an"]
	var d := PackedVector3Array()
	var at: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var dp: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var n := [0, 0]
	for a in an:
		var k := 0 if a.x < 0.0 else 1
		d.append(disp_at(a))
		at[k] += a
		dp[k] += d[-1]
		n[k] += 1
	if n[0] == 0 or n[1] == 0:
		return _an_at(p)
	for k in 2:
		at[k] /= float(n[k])
		dp[k] /= float(n[k])
	var sy := 0.0
	var sz := 0.0
	var ny := 0.0
	var nz := 0.0
	for i in an.size():
		var k := 0 if an[i].x < 0.0 else 1
		var z := an[i].z - at[k].z
		var y := an[i].y - at[k].y
		sy += z * (y + d[i].y - dp[k].y)
		sz += z * (z + d[i].z - dp[k].z)
		ny += z * y
		nz += z * z
	# Angles comptés depuis la pose neuve : les accroches ne sont ni de niveau ni en face l'une de l'autre.
	var pitch := clampf(atan2(ny, nz) - atan2(sy, sz), -0.5, 0.5) if sz > 0.002 else 0.0
	var v0 := at[1] - at[0]
	var v := v0 + dp[1] - dp[0]
	var yaw := atan2(-v.z, v.x) - atan2(-v0.z, v0.x)
	var roll := atan2(v.y, Vector2(v.x, v.z).length()) - atan2(v0.y, Vector2(v0.x, v0.z).length())
	var b := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, roll) * Basis(Vector3.RIGHT, pitch)
	nd.basis = b
	var e := (at[0] + at[1]) * 0.5
	var p0: Vector3 = p["p0"]
	return e + (dp[0] + dp[1]) * 0.5 + b * (p0 - e) - p0


## Ses pieds fléchissent : leur bas reste posé sur la tôle froissée (chaque point suit son triangle de malle), le haut
## garde sa forme. da : recul de son pivot (_an_tilt). Mêmes calculs que anFlex du jeu web.
func _an_flex(p: Dictionary, nd: Node3D, da: Vector3) -> void:
	if float(p["th"]) <= 900.0 or not p.has("an"):
		return
	var fx: Dictionary = _sup.get("fx", {})
	if fx.is_empty():
		return
	var pts: PackedVector3Array = fx["k"]
	var sv: PackedVector3Array = fx["v"]
	var ti: PackedInt32Array = fx["t"]
	var tw: PackedVector3Array = fx["tw"]
	var d := PackedVector3Array()
	for q in sv:
		d.append(disp_at(q))
	var ib := nd.basis.inverse()
	var e := PackedVector3Array()
	var mx := 0.0
	for i in pts.size():
		var w := tw[i]
		var r := ib * (pts[i] + d[ti[i * 3]] * w.x + d[ti[i * 3 + 1]] * w.y + d[ti[i * 3 + 2]] * w.z - da) - pts[i]
		e.append(r)
		mx = maxf(mx, r.length())
	if mx < 0.002 and not p.has("am"):
		return
	var ms: Array = fx["ms"]
	if not p.has("am"):
		var l: Array[ArrayMesh] = []
		for i in ms.size():
			l.append(ArrayMesh.new())
		p["am"] = l
	for q in ms.size():
		var m: Dictionary = ms[q]
		var arr: Array = m["arr"]
		var v0: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var n0: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var vs := v0.duplicate()
		var ns := n0.duplicate()
		var ix: PackedInt32Array = m["i"]
		var w: PackedVector2Array = m["w"]
		var bi: PackedInt32Array = m["bi"]
		var bw: PackedFloat32Array = m["bw"]
		for j in ix.size():
			var i := ix[j]
			var r := e[bi[j * 4]] * bw[j * 4]
			for o in range(j * 4 + 1, j * 4 + 4):
				if bw[o] == 0.0:
					break
				r += e[bi[o]] * bw[o]
			vs[i] = v0[i] + r * w[j].x
			var n := n0[i]
			n.y -= w[j].y * r.dot(n) / maxf(0.2, 1.0 + w[j].y * r.y)
			ns[i] = n.normalized()
		var a := arr.duplicate()
		a[Mesh.ARRAY_VERTEX] = vs
		a[Mesh.ARRAY_NORMAL] = ns
		var am: ArrayMesh = p["am"][q]
		am.clear_surfaces()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		am.surface_set_material(0, m["mat"])
		var mi := nd.get_node_or_null(NodePath(m["n"])) as MeshInstance3D
		if mi:
			mi.mesh = am


## Prépare _an_flex au chargement (_support) : points du bas (k) et leur triangle de malle (v sommets, t indices, tw poids) ; sommets fléchis (i),
## poids 1 en bas à 0 sous la lame et sa pente (w), points suivis (bi, bw : quatre au plus).
func _flex_init(p: Dictionary, nd: Node3D) -> Dictionary:
	var fx := {}
	var tr: MeshInstance3D = null
	for q in _parts:
		if q.has("pid") and is_same(q["m"], p.get("sup")):
			tr = q["mi"]
	if tr == null:
		return fx
	var p0: Vector3 = p["p0"]
	var y0 := -INF
	for a: Vector3 in p["an"]:
		y0 = maxf(y0, a.y - p0.y + 0.02)
	var top := -INF
	var src: Array[MeshInstance3D] = []
	for c in nd.get_children():
		var mi := c as MeshInstance3D
		if mi and mi.mesh and mi.mesh.get_surface_count() == 1:
			src.append(mi)
			top = maxf(top, mi.mesh.get_aabb().end.y)
	var y1 := y0 + 0.8 * (top - y0)
	var pts := PackedVector3Array()
	var ids := {}
	var ms := []
	for mi in src:
		var arr := mi.mesh.surface_get_arrays(0)
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var ix := PackedInt32Array()
		var w := PackedVector2Array()
		var bi := PackedInt32Array()
		var bw := PackedFloat32Array()
		for i in v.size():
			var u := clampf((v[i].y - y0) / (y1 - y0), 0.0, 1.0)
			if u >= 1.0:
				continue
			ix.append(i)
			w.append(Vector2(1.0 - u * u * (3.0 - 2.0 * u), -6.0 * u * (1.0 - u) / (y1 - y0)))
			var k := -1
			if u == 0.0:
				var ky := Vector3i((v[i] * 500.0).round())
				if not ids.has(ky):
					ids[ky] = pts.size()
					pts.append(v[i])
				k = ids[ky]
			bi.append_array([k, 0, 0, 0])
			bw.append_array([1.0, 0.0, 0.0, 0.0])
		ms.append({"n": String(mi.name), "arr": arr, "i": ix, "w": w, "bi": bi, "bw": bw, "mat": mi.mesh.surface_get_material(0)})
	# Triangle de tôle sous chaque point ; sans tôle dessous (débord), la plus proche en allant vers le milieu de la malle.
	var mt := _mesh_tris(tr.mesh, Transform3D(Basis.IDENTITY, tr.get_instance_shader_parameter("lpos_off")))
	var tv: PackedVector3Array = mt[0]
	var tx: PackedInt32Array = mt[1]
	var bb := tr.mesh.get_aabb()
	var mid := bb.get_center() + (tr.get_instance_shader_parameter("lpos_off") as Vector3)
	var hit: Array[Dictionary] = []
	hit.resize(pts.size())
	const H := 0.05
	for s in 14:
		var cells := {}
		for i in pts.size():
			if not hit[i].is_empty():
				continue
			var g := Vector2(pts[i].x + p0.x, pts[i].z + p0.z)
			g = g.move_toward(Vector2(mid.x, mid.z), s * 0.025)
			var c := Vector2i((g / H).floor())
			if not cells.has(c):
				cells[c] = []
			(cells[c] as Array).append([i, g])
		if cells.is_empty():
			break
		for f in range(0, tx.size(), 3):
			var a := tv[tx[f]]
			var b := tv[tx[f + 1]]
			var c := tv[tx[f + 2]]
			var c0 := Vector2i(floori(minf(a.x, minf(b.x, c.x)) / H), floori(minf(a.z, minf(b.z, c.z)) / H))
			var c1 := Vector2i(floori(maxf(a.x, maxf(b.x, c.x)) / H), floori(maxf(a.z, maxf(b.z, c.z)) / H))
			var q := (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z)
			if absf(q) < 1e-7:
				continue
			for gx in range(c0.x, c1.x + 1):
				for gz in range(c0.y, c1.y + 1):
					for h: Array in cells.get(Vector2i(gx, gz), []):
						var g: Vector2 = h[1]
						var u := ((b.z - c.z) * (g.x - c.x) + (c.x - b.x) * (g.y - c.z)) / q
						var w := ((c.z - a.z) * (g.x - c.x) + (a.x - c.x) * (g.y - c.z)) / q
						if u < -0.001 or w < -0.001 or u + w > 1.001:
							continue
						var y := u * a.y + w * b.y + (1.0 - u - w) * c.y
						if hit[h[0]].is_empty() or y > float(hit[h[0]]["y"]):
							hit[h[0]] = {"y": y, "f": f, "w": Vector3(u, w, 1.0 - u - w), "s": s}
	var sv := PackedVector3Array()
	var ti := PackedInt32Array()
	var tw := PackedVector3Array()
	var vi := {}
	for h in hit:
		if h.is_empty():
			return fx
		for k in 3:
			var q := tv[tx[int(h["f"]) + k]]
			if not vi.has(q):
				vi[q] = sv.size()
				sv.append(q)
			ti.append(vi[q])
		tw.append(h["w"])
	# Accroches (_an_tilt) : bout avant et bout arrière de chaque pied, tôle dessous.
	var xm := 0.0
	for q in pts:
		xm = maxf(xm, absf(q.x))
	var an := PackedVector3Array()
	for side: float in [-1.0, 1.0]:
		var fr := -1
		var re := -1
		for i in pts.size():
			if int(hit[i]["s"]) == 0 and pts[i].x * side > xm * 0.85:
				if fr < 0 or pts[i].z > pts[fr].z:
					fr = i
				if re < 0 or pts[i].z < pts[re].z:
					re = i
		if fr >= 0 and re != fr:
			an.append_array([pts[fr] + p0, pts[re] + p0])
	if an.size() == 4:
		fx["an"] = an
	# Joues au-dessus du bas : moyenne des quatre points les plus proches.
	for m: Dictionary in ms:
		var v: PackedVector3Array = (m["arr"] as Array)[Mesh.ARRAY_VERTEX]
		var ix: PackedInt32Array = m["i"]
		var bi: PackedInt32Array = m["bi"]
		var bw: PackedFloat32Array = m["bw"]
		for j in ix.size():
			if bi[j * 4] >= 0:
				continue
			var q := v[ix[j]]
			var l := []
			for k in pts.size():
				l.append(Vector2(1.0 / (Vector2(pts[k].x - q.x, pts[k].z - q.z).length_squared() + 0.0009), k))
			l.sort()
			l.reverse()
			var sum := 0.0
			for k in mini(4, l.size()):
				sum += (l[k] as Vector2).x
			for k in mini(4, l.size()):
				bi[j * 4 + k] = int((l[k] as Vector2).y)
				bw[j * 4 + k] = (l[k] as Vector2).x / sum
		m["bi"] = bi
		m["bw"] = bw
	fx["ms"] = ms
	fx["k"] = pts
	fx["v"] = sv
	fx["t"] = ti
	fx["tw"] = tw
	return fx


## Petite pièce dont la tôle se déforme de plus de 10 cm entre ses points d'accroche, ou pièce rigide (pare-chocs compris)
## dont une accroche part de plus de 8 cm en travers des autres (gros choc de côté ; 3 cm pour une calandre large, dont
## le bout bouge davantage) : elle lâche.
func _an_rip(p: Dictionary) -> bool:
	# th 999 (partprop de blend_cars.py) : pièce tenue par son support, elle ne le quitte jamais (aileron de w2 sur sa malle).
	if not p.has("an") or p["key"] == "kit" or float(p["th"]) > 900.0:
		return false
	var an: PackedVector3Array = p["an"]
	var mir := String(p["key"]).begins_with("mir")
	var mx := 0.05 if mir else 0.1      # un rétroviseur casse plus tôt
	var d := PackedVector3Array()
	for a in an:
		d.append(_rip_at(a))
	if an.size() < 2:
		return false
	var mean := 0.0
	for q in d:
		mean += q.x / d.size()
	var x0 := INF
	var x1 := -INF
	for a in an:
		x0 = minf(x0, a.x)
		x1 = maxf(x1, a.x)
	var lx := 0.03 if not p.has("lo") and x1 - x0 > 1.2 else 0.08
	for q in d:
		if absf(q.x - mean) > lx:
			return true
	if mir:
		# Grand rétroviseur de camion : un bras part de plus de 7 cm des autres.
		var c := Vector3.ZERO
		for q in d:
			c += q / d.size()
		for q in d:
			if q.distance_to(c) > 0.07:
				return true
	if p.has("lo"):
		return false
	for i in an.size():
		for j in i:
			if an[i].distance_to(an[j]) < 0.4 and d[i].distance_to(d[j]) > mx:
				return true
	return false


## Feu en barrettes : l'une d'elles s'écarte de plus de 5 cm de son boîtier.
func _light_rip(l: Dictionary) -> bool:
	var d := PackedVector3Array()
	var m := Vector3.ZERO
	for a: Vector3 in l["an"]:
		d.append(_rip_at(a))
		m += d[-1] / (l["an"] as PackedVector3Array).size()
	for q in d:
		if q.distance_to(m) > 0.05:
			return true
	return false


## Coque étanche modelée : un feu dont le recul avant réduction (`_an_mz`) dépasse 45 cm est broyé dans la tôle repliée, logement et fils compris (sinon il
## perce la cloison du coffre) ; vrai s'il n'y a plus rien à placer.
func _light_flat(l: Dictionary) -> bool:
	if l.get("flat", false):
		return true
	_an_at(l)
	if absf(_an_mz) < 0.45:      # recul avant réduction (_raw) : le feu est broyé au même choc qu'avant
		return false
	l["flat"] = true
	if int(l["st"]) < 3:
		_light_torn(l)
	if is_instance_valid(l["mi"]):
		(l["mi"] as Node3D).visible = false
	for w in l.get("wires", []):
		if is_instance_valid(w):
			(w as Node).queue_free()
	l.erase("wires")
	return true


## Envoie l'état des déformations aux matériaux (une fois par image au plus).
func _push() -> void:
	_dirty = false
	if car.lot:
		car.lot.poke()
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
		m.set_shader_parameter("frame_y", _frame_y)
		m.set_shader_parameter("roof_x", _roof_x)
		m.set_shader_parameter("dent_lim", lim)
		m.set_shader_parameter("bend", _bend)
		m.set_shader_parameter("dent_gain", _dent_gain)
		m.set_shader_parameter("crush_k", _crush_k)
		m.set_shader_parameter("dent_cap", _dent_cap)
		m.set_shader_parameter("posts", _posts)
		m.set_shader_parameter("core_a", _core_a)
		m.set_shader_parameter("core_b", _core_b)
		m.set_shader_parameter("core_r", _core_r)
		m.set_shader_parameter("snow_off", _snow_off)
	paint.set_shader_parameter("pnl", _pnl)
	if car.corners:
		car.corners.dirty()
	# Pièces, phares et accessoires suivent la tôle.
	for p in _parts:
		if not p.has("p0") or p["done"]:
			continue
		if p.get("hosted", false):
			if not p.has("lo") and _an_rip(p):
				_drop_part(p)
				continue
			var hn: Node3D = p.get("hinge", p["m"])
			if p.has("hb") and is_instance_valid(hn) and not hn.has_meta("fp"):
				var hd := _an_tilt(p, hn)
				hn.position = (p["hb"] as Vector3) + hd - (p["hd"] as Vector3)
				_an_flex(p, hn, hd)
			continue
		if (not p.has("lo") or p["lo"]["k"] == "bump") and _an_rip(p):
			_drop_part(p)
			continue
		var nd: Node3D = p.get("hinge", p["m"])
		if is_instance_valid(nd):
			p["da"] = _an_tilt(p, nd)
			nd.position = (p["h0"] if p.has("hinge") else p["p0"]) + (p["da"] as Vector3) + (p["dp"] if p.has("dp") else Vector3.ZERO)
			_an_flex(p, nd, p["da"])
	var tub := has_tub()
	for l in _lights:
		if l["bar"]:
			continue
		if l.get("rip", false) and int(l["st"]) < 3 and _light_rip(l):
			_light_torn(l)
			continue
		if tub and _light_flat(l):
			continue
		# Feu parti avec sa pièce (_light_carry) : la pièce, devenue débris, peut déjà être libérée (plafond de Fx).
		var ok := is_instance_valid(l["mi"])
		if l.has("host"):
			# Porté par un ouvrant ou une pièce (_carry) : il bouge avec lui.
			var hp: Vector3 = l["hp"]
			if l.has("hd") and hp == l["hp0"]:
				hp += _an_at(l) - (l["hd"] as Vector3)
			if ok:
				(l["mi"] as Node3D).position = hp
			if l.has("lens") and is_instance_valid(l["lens"]):
				(l["lens"] as Node3D).position = hp + (l["lo"] as Vector3)
			_wires_upd(l)
			continue
		var p0: Vector3 = l["p0"]
		var dd := _an_at(l)
		l["da"] = dd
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
		snow_melt(10.0, zone)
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
	_crush_step(lp.x)
	_glass_hit(lp, dvs * (1.15 if zone < 2 else 1.0), 1.5 if zone < 2 else 0.8)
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
	_crush_step(lp.x)


## Zones de déformation : l'avant ou l'arrière se tasse dès les chocs légers, de plus en plus (la moitié du
## maximum à 28 de dégâts d'aspect, presque tout à 80).
## lx : côté du choc. Dans un coin, ce côté se tasse davantage et la voiture se déforme de travers.
func _crush_step(lx := 0.0) -> void:
	var cf := pow(clampf((maxf(float(car.zd[0]), _zv[0]) * 1.35 - 3.0) / 90.0, 0.0, 1.0), 0.75) * _crush_max.x
	var cr := pow(clampf((maxf(float(car.zd[1]), _zv[1]) * 1.35 - 3.0) / 90.0, 0.0, 1.0), 0.75) * _crush_max.y
	var sk := clampf(lx / (float(_t["W"]) * 0.5), -1.0, 1.0) * 0.5
	if cf > _crush.x:
		_core_r.z += (sk - _core_r.z) * (cf - _crush.x) / cf
		_crush.x = cf
	if cr > _crush.y:
		_core_r.w += (sk - _core_r.w) * (cr - _crush.y) / cr
		_crush.y = cr
	_core_step()
	car.fit_crush(nose(1.0), nose(-1.0))     # la zone de contact recule avec la tôle visible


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
	# de la caméra de poursuite à 10 m ; les plus gros sont ensuite bornés par `_limit`. Le flanc reste raide pour se lire.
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
	_glass_hit(lp, v * (1.6 if n.y < 0.0 else 0.9), 0.9)
	_last_n = n
	_last_dv = v
	_hurt_parts(lp, n, v * 0.9, v)      # antenne, rétroviseurs, galerie... raclent le sol en tonneau
	_check_parts()
	_dirty = true


# ================================================================ neige sur la carrosserie (Alaska, car_snow.gdshaderinc)

## Neige que chaque coin a perdue (avant +x, avant -x, arrière +x, arrière -x) : il en reste Weather.car_snow - _snow_off,
## de 0 à 1. La couche revient d'elle-même avec les chutes, sans rien recalculer (épaves endormies comprises).
var _snow_off := Vector4.ZERO


## Couche restante des quatre coins (0 à 1).
func snow_left() -> Vector4:
	return (Vector4.ONE * Weather.car_snow - _snow_off).clamp(Vector4.ZERO, Vector4.ONE)


func _set_snow_off(v: Vector4) -> void:
	_snow_off = v
	for m in _mats:
		m.set_shader_parameter("snow_off", v)


## Neige secouée par un choc en lp (repère du véhicule), dv = variation de vitesse (m/s) ; all : toute la voiture pareil
## (réception d'un saut, toit au sol). Elle tombe en mottes et en poudre (Car.snHit du jeu web).
func snow_hit(lp: Vector3, dv: float, all := false) -> void:
	var t := Weather.car_snow
	var k := clampf((dv - 0.6) / 5.0, 0.0, 1.0)
	if t <= 0.0 or k <= 0.0:
		return
	var hw := maxf(_crush_h.y, 0.5)
	var hl := maxf(_crush_g.w, 1.0)
	var hx := clampf(lp.x / hw, -1.0, 1.0)
	var hz := clampf(lp.z / hl, -1.0, 1.0)
	var off := _snow_off
	var yr := float(_t["ride"]) + float(_t["H"]) + 0.08
	var v := car.linear_velocity
	var fx := Fx.inst
	var n := 0.0
	for i in 4:
		var sx := -1.0 if i % 2 else 1.0
		var sz := 1.0 if i < 2 else -1.0
		var a := clampf(t - off[i], 0.0, 1.0)
		if a < 0.02:
			continue
		var f := a * minf(1.0, k * (0.8 if all else 1.25 - 0.42 * Vector2(hx - sx, hz - sz).length() + 0.25))
		off[i] = t - a + f
		if fx == null:
			continue
		n += f * (18.0 if Quality.level() > 0 else 8.0)
		while n >= 1.0:
			n -= 1.0
			var z := sz * randf() * hl
			var p := car.global_transform * Vector3(sx * randf() * hw, yr + (float(_t["cabH"]) if absf(z) < hl * 0.4 else 0.0), z)
			var b := randf_range(0.82, 0.95)
			var d := randf() * TAU
			var s := randf_range(0.4, 1.8) + dv * 0.12
			fx.mud.emit(p, Vector3(v.x * 0.6 + cos(d) * s, randf_range(0.3, 1.6), v.z * 0.6 + sin(d) * s), randf_range(1.8, 3.6),
				randf_range(0.1, 0.28), -0.04, Color(b * 0.93, b * 0.96, b, 1.0), 9.8)
			if randf() < 0.4:
				fx.smoke.emit(p, Vector3(v.x * 0.4 + cos(d) * s * 0.5, randf_range(0.1, 0.6), v.z * 0.4 + sin(d) * s * 0.5),
					randf_range(0.5, 1.1), randf_range(0.25, 0.45), 0.8, Color(b * 0.95, b * 0.97, b, 0.3), 0.8)
	_set_snow_off(off)


## Feu : la neige fond sur ce bout (zone 0 avant, 1 arrière, -1 partout) et ne revient qu'au bout de sec secondes.
func snow_melt(sec: float, zone := -1) -> void:
	if Weather.car_snow <= 0.0 and not (car.arena and car.arena.kind == Arena.ALASKA):
		return
	var off := _snow_off
	for i in 4:
		if zone < 0 or (i < 2) == (zone == 0):
			off[i] = maxf(off[i], Weather.car_snow + sec * Weather.CAR_SNOW_RATE)
	_set_snow_off(off)


## Vitres d'un côté : nb = état minimal (0 à 1) voulu par les dégâts de la zone, appliqué vitre par vitre (_glass_hit).
func glass(zone: int, nb: float) -> void:
	Diag.car(car, "vitre")
	brk[zone] = maxf(brk[zone], nb)


## Paramètre commun à toutes les vitres de la voiture.
func glass_set(k: StringName, v: Variant) -> void:
	for m in _glass_mats:
		m.set_shader_parameter(k, v)


## Choc de dégâts d en lp (repère du véhicule), portée rad : chaque vitre encaisse selon sa distance au choc. Une vitre
## trempée éclate d'un coup sous un choc fort, un pare-brise se fendille puis se troue. Ne touche pas aux points de vie.
func _glass_hit(lp: Vector3, d: float, rad: float) -> void:
	var snd := false
	var nb := 0
	var ch := false
	for i in _panes.size():
		var q := pn[i]
		if q.z >= 1.0:
			continue
		var o := _panes[i]
		var c: Vector3 = o["c"]
		var n: Vector3 = o["n"]
		var lam: bool = o["k"] == 1
		var e := (lp - lp.clamp(o["lo"], o["hi"])) * Vector3(1.0, 0.6, 0.9)
		var h := d * exp(-e.length_squared() / (rad * rad))
		var z: float = (brk.z if c.x > 0.0 else brk.w) if absf(n.x) > 0.6 else (brk.x if n.z > 0.0 else brk.y)
		var rs := 0.8 + 0.4 * fposmod(q.w * 7.13, 1.0)
		_pane_d[i] += h
		var tot := _pane_d[i]
		var b := 0.0
		if lam:
			b = clampf((tot - 3.0) / 34.0, 0.0, 1.0)
		elif h >= 11.0 * rs or tot >= 26.0 * rs:
			b = 1.0
		elif h > 4.0 or tot > 8.0:
			b = clampf(tot / 36.0, 0.15, 0.7)
		b = maxf(b, 1.0 if z * rs >= 0.85 else (z * 0.8 if lam else 0.0))
		if b <= q.z:
			continue
		if q.z < 0.02:
			var hs: Vector2 = o["h"]
			q.x = clampf((lp - c).dot(o["u"]), -hs.x * 0.75, hs.x * 0.75) + randf_range(-0.15, 0.15) * minf(1.0, hs.x)
			q.y = clampf((lp - c).dot(o["v"]), -hs.y * 0.75, hs.y * 0.75) + randf_range(-0.1, 0.1) * minf(1.0, hs.y)
		var was := q.z
		q.z = b
		pn[i] = q
		ch = true
		if was < 0.85 and b >= 0.85:
			snd = true
			nb += 1
			_glass_out(o, nb)
		elif b - was > 0.12 and h > 3.0:
			Fx.inst.shards(car.global_transform * (car.model.transform * (c + (o["u"] as Vector3) * q.x + (o["v"] as Vector3) * q.y)),
				car.linear_velocity * 0.6, 4, Color(0.8, 0.88, 0.9, 0.9), 0.022)
	if ch:
		pn_v += 1
		glass_set("pn", pn)
	if snd:
		Sound.glass(car.global_position)


## La vitre o éclate : éclats projetés de toute sa surface vers l'extérieur (et un peu dedans), qui finissent au sol.
func _glass_out(o: Dictionary, nb: int) -> void:
	var hs: Vector2 = o["h"]
	var ql := Quality.level()
	var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
	var far := cam != null and cam.global_position.distance_squared_to(car.global_position) > 1600.0
	var cnt := roundi([45.0, 80.0, 110.0, 150.0][clampi(ql, 0, 3)] * clampf(sqrt(hs.x * hs.y * 4.0 / 0.45), 0.5, 1.6) \
		* (0.3 if far else 1.0) / (3.0 if nb > 4 else (1.7 if nb > 2 else 1.0)))
	var xf := car.global_transform * car.model.transform
	var u: Vector3 = xf.basis * (o["u"] as Vector3)
	var v: Vector3 = xf.basis * (o["v"] as Vector3)
	var n: Vector3 = xf.basis * (o["n"] as Vector3)
	var c := xf * ((o["c"] as Vector3) + disp_at(o["c"]))
	var cv := car.linear_velocity * 0.65
	var sh := 0.6 if o["k"] == 1 else 1.0
	for i in cnt:
		var p := c + u * (randf_range(-0.95, 0.95) * hs.x) + v * (randf_range(-0.9, 0.9) * hs.y)
		var f := (randf_range(0.6, 4.2) if i % 5 else -randf_range(0.3, 1.5)) * sh
		var g := randf_range(0.8, 1.1)
		var vel := Vector3(cv.x + n.x * f + randf_range(-0.9, 0.9), randf_range(-0.3, 2.4), cv.z + n.z * f + randf_range(-0.9, 0.9))
		Fx.inst.mud.emit(p, vel, randf_range(0.6, 1.3) if i % 3 else randf_range(2.5, 4.5),
			randf_range(0.02, 0.05) * (1.0 if i % 7 else 1.7), 0.0, Color(0.72 * g, 0.84 * g, 0.87 * g, 1.0), 9.8)
		if i % 4 == 0:
			Fx.inst.spark.emit(p, vel, randf_range(0.35, 0.8), randf_range(0.035, 0.07), 0.0, Color(0.8, 0.93, 1.0, 1.0), 9.8)


## La porte p emporte-t-elle toute la vitre o ? Alors aucun éclat ne reste au cadre, parti avec elle. Une porte coupée sous la
## vitre laisse le cadre sur la caisse : les éclats y restent (web : glassDrop).
static func _takes_pane(p: Dictionary, o: Dictionary) -> bool:
	var k: String = p["lo"]["k"]
	if not (k in ["door", "slide", "leaf"]):
		return false
	var b: AABB = p["box"]
	if not b.grow(0.12).has_point(o["c"]):
		return false
	var lo: Vector3 = o["lo"]
	var hi: Vector3 = o["hi"]
	for a: int in ([0, 1] if k == "leaf" else [1, 2]):
		if lo[a] < b.position[a] - 0.03 or hi[a] > b.end[a] + 0.03:
			return false
	return true


## Ouvrant arraché : sa vitre éclate avec lui (hayon : dès qu'il s'ouvre, et sans reste, car le cadre part avec lui ; porte :
## sans reste si elle emporte toute sa vitre).
func _glass_drop(p: Dictionary) -> void:
	var b := (p["box"] as AABB).grow(0.12)
	var nb := 0
	var gone := false
	for i in _panes.size():
		var o := _panes[i]
		var z := 2.0 if p["lo"].has("gate") or _takes_pane(p, o) else 1.0
		if pn[i].z < z and o["k"] != 1 and b.has_point(o["c"]):
			var was := pn[i].z
			pn[i].z = z
			gone = true
			if was < 0.85:
				nb += 1
				_glass_out(o, nb)
	if gone:
		pn_v += 1
		glass_set("pn", pn)
	if nb > 0:
		Sound.glass(car.global_position)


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
	if car.lot:
		car.lot.wake(n)


## Pièce arrachée : elle part en débris ; un panneau laisse la tôle d'en dessous nue et enfoncée.
## Arrachée par un choc (il y a moins d'une demi-seconde), elle part dans sa direction, d'autant plus
## vite que le choc est violent ; en perdant de l'élan (vent, jeu qui s'use), elle tombe simplement.
func _drop_part(p: Dictionary, forced := Vector3.ZERO) -> void:
	Diag.car(car, "pièce tombée")
	p["done"] = true
	if p.has("lo") and p["lo"]["k"] == "bump":
		_bumper_core(p)
	if p.has("pid"):
		_glass_drop(p)
		var push: Vector3 = p["push"]
		var hole: bool = _engine != null and p.get("cover", false)   # capot ou trappe partis : trou sur le moteur
		# Coffre ou aile partis : coffre vide, passage de roue ; porte partie en xHigh, ou dès Standard pour « intv » : on voit dedans.
		var rev: bool = p.has("rev") or p["lo"].has("gate") or _bare(p) or (p["lo"]["k"] == "door" and (Quality.xq() or (Quality.level() >= 1 and _m.has("intv"))))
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
	var mir := String(p["key"]).begins_with("mir")
	if mir:
		Fx.inst.shards(m.global_position, car.linear_velocity * 0.5, 5, Color(0.55, 0.68, 0.75, 0.9), 0.03)      # la glace
	var bx := DebrisShape.box(m)
	if not mir and DebrisShape.size_of(bx) < DebrisShape.SMALL:
		# Trop petite pour se voir au sol : des éclats, pas un débris.
		Fx.inst.shards(m.global_transform * bx.get_center(), car.linear_velocity * 0.6, 4 + int(DebrisShape.size_of(bx) * 20.0), Color(0.09, 0.09, 0.095, 1.0), 0.05)
		m.get_parent().remove_child(m)
		m.queue_free()
	else:
		Fx.inst.add_debris(m, p["r"], car.linear_velocity, false, kick, self)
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
		_sup_cache[ckey] = _sup_build(root, body_mi, defs, items, tg, pan.size(), rig)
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
	var PL: Dictionary = S["p"]
	var AN: Dictionary = S["a"]
	for q in rig:
		# Pièce posée sur une autre pièce : mêmes points d'accroche que celle qui la porte.
		var k: String = q["key"]
		for u in 8:
			var L: int = PL.get(k, 0)
			if L == 0 or tg[L - 1].has("pid"):
				break
			k = tg[L - 1]["key"]
		var an: PackedVector3Array = AN.get(k, PackedVector3Array())
		if not an.is_empty():
			q["an"] = an
	for i in mini(ls.size(), _lights.size()):
		var L: int = ls[i]
		_lights[i]["sup"] = (tg[L - 1]["m"] if L > 0 else null)
		var an: PackedVector3Array = S["la"][i]
		if L > 0 and tg[L - 1].has("an"):
			an = tg[L - 1]["an"]
		if not an.is_empty():
			_lights[i]["an"] = an
			_lights[i]["multi"] = S["lr"][i]
			_lights[i]["rip"] = S["lr"][i] and (L == 0 or tg[L - 1].has("pid"))
	for q in rig:
		var key: String = q["key"]
		if key.begins_with("mir") and int(PL.get(key, 0)) == 0:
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
		if float(q["th"]) > 900.0 and q.has("an") and q.has("sup") and not S.has("fx"):
			S["fx"] = _flex_init(q, q["m"])          # commun aux voitures du même modèle, comme le reste de S
			if (S["fx"] as Dictionary).has("an"):
				AN[q["key"]] = S["fx"]["an"]
				q["an"] = S["fx"]["an"]
	_sup_on = true


static func _sup_rigid(q: Dictionary) -> bool:
	return not (q.has("lo") and q["lo"]["k"] == "bump") and not String(q["key"]).begins_with("mir")


func _sup_key(mi: MeshInstance3D) -> String:
	return String(mi.get_meta("sk", String(mi.name)))


func _sup_build(root: Node, body_mi: MeshInstance3D, defs: Dictionary, items: Array[MeshInstance3D], tg: Array[Dictionary], np: int, rig: Array[Dictionary]) -> Dictionary:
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
	# Le reste de la zone d'un ouvrant part ou recule avec lui : cette tôle ne tient rien.
	for i in nt:
		if tg[i].has("zt"):
			for t: int in tg[i]["zt"]:
				if lab[t] == 1:
					lab[t] = 1 << (i + 1)
	var R := {}
	# Caisse affinée (BodyMesh.refine) : à partir du niveau 2, ses arêtes font environ une case ; ses sommets suffisent.
	_sg_mark(R, o, BP, BI, 0, lab, BodyMesh.edge_for(Quality.level()) <= 0.06)
	for k in ["glass", "cargo"]:
		if defs.has(k) and is_instance_valid(defs[k]):
			var gt := _mesh_tris((defs[k] as MeshInstance3D).mesh, _rel_xf(defs[k], root))
			# La lunette d'un hayon part avec lui : ce qu'elle touche (cadre, pieds d'aileron) le suit.
			var gl := PackedInt32Array()
			for i in (nt if k == "glass" else 0):
				if tg[i].has("lo") and tg[i]["lo"].has("gate"):
					var gb: AABB = boxes[i + 1]
					gl.resize(gt[1].size() / 3)
					for t in gl.size():
						var v: Vector3 = gt[0][gt[1][t * 3]]
						gl[t] = (1 << (i + 1)) if v.z < gb.end.z and v.y > gb.position.y and v.y < gb.end.y else 1
			_sg_mark(R, o, gt[0], gt[1], 1, gl)
	for e in pm:
		_sg_mark(R, o, e[0], e[1], e[2])
	var D := _sg_dilate(R)
	var all := 0x7ffffffe if nt >= 30 else (1 << (nt + 1)) - 2
	var pnl := (1 << (np + 1)) - 2
	var S := {"m": {}, "l": [], "la": [], "p": {}, "lr": [], "a": {}, "sm": {}, "g": {}, "np": np, "o": o}
	var M: Dictionary = S["m"]
	# Les passages de roue ne tiennent jamais au capot ni au coffre ; un morceau noir du milieu (sortie d'air de capot), si.
	var hw := float(_t["W"]) * 0.36
	var ab := all
	for i in np:
		if tg[i]["lo"]["k"] in ["hood", "trunk", "slide", "leaf"]:
			ab &= ~(1 << (i + 1))
	# Garnitures : maillages, morceaux d'un seul tenant et leurs boîtes.
	var smt := {}
	var held := {}                     # pièces rattachées par le modèle (clé tient)
	var al: Array[AABB] = []
	var small: Array[Dictionary] = []
	var big: Array[AABB] = []
	var hl := float(_t["L"]) * 0.5
	for mi in items:
		var k := _sup_key(mi)
		if smt.has(k) or mi.mesh == null or mi.mesh.get_surface_count() != 1:
			continue
		var mt := _mesh_tris(mi.mesh, _rel_xf(mi, root))
		var gk: Variant = _own_of(k)
		if gk != null:      # pièce rattachée par le modèle : pas de contact à chercher
			smt[k] = [mt[0], mt[1], {"c": []}, []]
			held[k] = _sup_own(mt[0], mt[1], tg, np, gk)
			continue
		var pc := _sup_pieces(mt[0], mt[1])
		smt[k] = [mt[0], mt[1], pc, []]
		if not k.begins_with("static__"):
			continue
		for e: Array in pc["c"]:
			var b: AABB = e[1]
			al.append(b)
			var z := b.get_center().z
			if maxf(b.size.x, maxf(b.size.y, b.size.z)) < 0.65 and absf(z) > hl * 0.8 and not k.contains("__glass__"):
				small.append({"k": k, "e": e, "b": b, "v": 1 if z > 0.0 else 2, "no": false})
			else:
				big.append(b)
	var frames := []                   # vitres qu'une porte emporte, avec son rang (_sup_frame)
	for q in _panes:
		if q["k"] == 1:
			continue
		for i in nt:
			if tg[i].has("lo") and tg[i].has("box") and _takes_pane(tg[i], q):
				frames.append([i + 1, q])
				break
	for k: String in smt:
		var e: Array = smt[k]
		if held.has(k):
			M[k] = held[k]
			continue
		# Une vitre reste entière : coupée triangle par triangle, elle laissait des dents en bas quand la porte bouge.
		var gl := k.begins_with("static__") and k.contains("__glass__")
		M[k] = _sup_frame(D, o, e[0], e[1], e[2], _sup_mesh(D, R, o, e[0], e[1], e[2], nt, all, boxes, gl, 0.5 if gl else 0.25, al, e[3], ab if k == "def:btrim" else all, hw, pnl), frames)
	var lfl := []
	var hold: Array[AABB] = []         # feux et pièces rigides : ce qui les porte ne tombe pas
	for i in nt:
		if not tg[i].has("pid"):
			hold.append(boxes[i + 1])
	for l in _lights:
		var lm: MeshInstance3D = l["mi"]
		var mt := _mesh_tris(lm.mesh, _rel_xf(lm, root))
		hold.append(_rel_xf(lm, root) * lm.mesh.get_aabb())
		var c := PackedInt32Array()
		c.resize(nt + 1)
		c = _sup_cnt(D, o, mt[0], c)
		var L := _sup_pick(c, all, (mt[0] as PackedVector3Array).size(), 0.25)
		lfl.append([(S["l"] as Array).size(), mt, L, _sup_pieces(mt[0], mt[1])["c"]])
		(S["lr"] as Array).append(false)
		(S["l"] as Array).append(L)
		(S["la"] as Array).append(_sup_anc(D, R, o, [mt[0]], 0, false))
	_sup_drop(small, big, hold, S["sm"], smt)
	var rmt := {}
	for q in rig:
		var own := 1 << (tg.find(q) + 1) if tg.has(q) else 0
		var c := PackedInt32Array()
		c.resize(nt + 1)
		var s := c.duplicate()
		var n := 0
		var mts := []
		var ws := []
		for mi in (q["m"] as Node).find_children("*", "MeshInstance3D", true, false):
			var mt := _mesh_tris((mi as MeshInstance3D).mesh, _rel_xf(mi as Node3D, root))
			mts.append([mi, mt])
			ws.append(mt[0])
			n += (mt[0] as PackedVector3Array).size()
			c = _sup_cnt(D, o, mt[0], c)
			s = _sup_near(R, o, mt[0], mt[1], PackedInt32Array(), s, own, false)
		rmt[q["key"]] = [mts, own, s, ws]
		(S["a"] as Dictionary)[q["key"]] = _sup_anc(D, R, o, ws, own, false)
		var L := _sup_pick(c, pnl, n, 0.25) if _sup_rigid(q) else 0
		if float(q["th"]) > 900.0:
			# Vissée sur la malle (th 999, aileron de w2), quel que soit le nombre de sommets qui la touchent.
			for i in np:
				if tg[i]["lo"]["k"] == "trunk":
					L = i + 1
		if L == 0 and _sup_rigid(q) and not _sup_any(s):
			# Posée près d'une aile sans rien toucher (antenne) : elle part avec l'aile.
			for i in np:
				if tg[i]["lo"]["k"] == "fender" and c[i + 1] > 0 and c[i + 1] >= c[0]:
					L = i + 1
		if L == 0 and s[0] == 0 and not q.has("lo"):
			L = _sup_host(S, tg, s, own)            # ne touche vraiment qu'une autre pièce : elle la suit
		(S["p"] as Dictionary)[q["key"]] = L
		# Pièce rattachée par le modèle (tient ; calandre de g1 : elle reste sur la face avant) : entière, sans contact cherché.
		if L == 0 and not q.has("lo") and not String(q["key"]).begins_with("mir") and not (_m.get("tient", {}) as Dictionary).has(q["key"]):
			# Pièce qui reste : ses morceaux posés sur un ouvrant (ouïes du capot d'une calandre) le suivent ; ceux d'un
			# pare-chocs restent sur lui, un rétroviseur part en entier.
			for e in mts:
				var mi: MeshInstance3D = e[0]
				if mi.mesh.get_surface_count() == 1:
					var pc := _sup_pieces(e[1][0], e[1][1])
					M["p:%s/%s" % [q["key"], mi.name]] = _sup_away(_sup_mesh(D, R, o, e[1][0], e[1][1], pc, nt, pnl, boxes, true, 0.25), e[1][0], e[1][1], pc, tg, BP, BI)
	_sup_chain(S, D, R, o, smt, lfl, nt, all, ab, hw, rig, rmt, tg, boxes, pnl)
	_sup_seal(M, smt, held, tg, np)
	# Grille des ouvrants seuls, gardée pour les pièces ajoutées après (kits, Fury) : _sup_late.
	var gp := {}
	for k: int in D:
		var m: int = int(D[k]) & (pnl | 1)
		if m != 0:
			gp[k] = m
	S["gp"] = gp
	var gr := {}
	for k: int in R:
		var m: int = int(R[k]) & (pnl | 1)
		if m != 0:
			gr[k] = m
	S["gr"] = gr
	return S


## Joint d'une vitre qu'une porte emporte en entier : le morceau d'un seul tenant qui en fait le tour part avec elle (web : supCalc).
func _sup_seal(M: Dictionary, smt: Dictionary, held: Dictionary, tg: Array[Dictionary], np: int) -> void:
	for i in np:
		var ax: Array = [0, 1] if tg[i]["lo"]["k"] == "leaf" else [1, 2]
		for q in _panes:
			if q["k"] == 1 or not _takes_pane(tg[i], q):
				continue
			var lo: Vector3 = q["lo"]
			var hi: Vector3 = q["hi"]
			var out := AABB(lo, hi - lo).grow(0.09)
			for k: String in smt:
				if held.has(k) or not k.begins_with("static__"):
					continue
				for e: Array in smt[k][2]["c"]:
					var b: AABB = e[1]
					if not out.encloses(b) or not ax.all(func(a: int) -> bool: return b.position[a] < lo[a] + 0.03 and b.end[a] > hi[a] - 0.03):
						continue
					var own: PackedByteArray = M[k]
					if own.is_empty():
						own.resize((smt[k][1] as PackedInt32Array).size() / 3)
					for t: int in e[0]:
						own[t] = i + 1
					M[k] = own


## Cible de chaque triangle d'une pièce tenue par un genre d'ouvrant (clé tient) : celui de son côté, ou le seul du genre ;
## vide : aucun, elle reste sur la caisse.
static func _sup_own(P: PackedVector3Array, I: PackedInt32Array, tg: Array[Dictionary], np: int, kind: String) -> PackedByteArray:
	var out := PackedByteArray()
	var l: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array()]      # à gauche, à droite
	for i in np:
		var lo: Dictionary = tg[i]["lo"]
		if lo["k"] == kind:
			# Capot et hayon sont d'un seul tenant : s n'y est que le côté où ils se plient.
			var s := 0.0 if kind in ["hood", "trunk"] else float(lo.get("s", 0.0))
			if s >= 0.0:
				l[0].append(i + 1)
			if s <= 0.0:
				l[1].append(i + 1)
	if l[0].is_empty() and l[1].is_empty():
		return out
	out.resize(I.size() / 3)
	if l[0].size() < 2 and l[1].size() < 2:
		for t in out.size():
			var c := l[0 if P[I[t * 3]].x + P[I[t * 3 + 1]].x + P[I[t * 3 + 2]].x > 0.0 else 1]
			out[t] = 0 if c.is_empty() else c[0]
		return out
	# Plusieurs portes du même côté : chaque morceau d'un seul tenant suit celle qui est à sa hauteur ; un morceau qui court sur
	# deux portes est partagé au joint.
	for e: Array in _sup_pieces(P, I)["c"]:
		for h in 2:
			if l[h].is_empty():
				continue
			var ts := PackedInt32Array()
			var a := 1e9
			var b := -1e9
			for t: int in e[0]:
				if (P[I[t * 3]].x + P[I[t * 3 + 1]].x + P[I[t * 3 + 2]].x > 0.0) != (h == 0):
					continue
				ts.append(t)
				for q in 3:
					a = minf(a, P[I[t * 3 + q]].z)
					b = maxf(b, P[I[t * 3 + q]].z)
			if ts.is_empty():
				continue
			var k := _sup_abreast(tg, l[h], (a + b) * 0.5)
			var bx: AABB = tg[k - 1]["box"]
			var whole := a > bx.position.z - 0.15 and b < bx.end.z + 0.15
			for t in ts:
				out[t] = k if whole else _sup_abreast(tg, l[h], (P[I[t * 3]].z + P[I[t * 3 + 1]].z + P[I[t * 3 + 2]].z) / 3.0)
	return out


## Ouvrant de la liste l (cibles, à partir de 1) le plus proche de la longueur z.
static func _sup_abreast(tg: Array[Dictionary], l: PackedInt32Array, z: float) -> int:
	var k := l[0]
	var d := 1e9
	for i in l:
		var b: AABB = tg[i - 1]["box"]
		var e := maxf(b.position.z - z, z - b.end.z)
		if e < d:
			d = e
			k = i
	return k


## Cible la plus touchée (s : contacts serrés) qui ne dépend pas elle-même de la pièce own ; 0 si aucune.
static func _sup_host(S: Dictionary, tg: Array[Dictionary], s: PackedInt32Array, own: int) -> int:
	var b := 0
	for i in range(1, s.size()):
		if s[i] > s[b]:
			b = i
	var k := b
	for u in 8:
		if k == 0 or (1 << k) == own:
			break
		k = int((S["p"] as Dictionary).get(tg[k - 1]["key"], 0)) if not tg[k - 1].has("pid") else 0
	return b if k == 0 else 0


## Points d'accroche d'une pièce rigide ou d'un feu (maillages ws) : 4 sommets au plus, écartés, parmi ceux qui touchent la
## caisse (à défaut une autre pièce) ; own = son bit. La pièce suit la tôle à ces endroits-là, pas à son pivot (_push) :
## rétroviseur, antenne ou marchepied ne restent pas en l'air. top : sans contact, le haut de la pièce.
static func _sup_anc(D: Dictionary, R: Dictionary, o: Vector3, ws: Array, own: int, top: bool) -> PackedVector3Array:
	var ls: Array[PackedVector3Array] = [PackedVector3Array(), PackedVector3Array(), PackedVector3Array(), PackedVector3Array()]
	for w: PackedVector3Array in ws:
		for q in w:
			var m := (int(D.get(_sg_key(o, q), 0)) if not D.is_empty() else _sup_at(R, o, q)) & ~own
			if m == 0:
				continue
			var s := _sup_atn(R, o, q) & ~own
			ls[(0 if s & 1 else 1) if s != 0 else (2 if m & 1 else 3)].append(q)
	var P := PackedVector3Array()
	for l in ls:
		if not l.is_empty():
			P = l
			break
	if P.is_empty():
		if not top:
			return P
		var hy := -1e9
		for w: PackedVector3Array in ws:
			for q in w:
				hy = maxf(hy, q.y)
		for w: PackedVector3Array in ws:
			for q in w:
				if q.y > hy - 0.03:
					P.append(q)
		if P.is_empty():
			return P
	var out := PackedVector3Array([P[0]])
	while out.size() < 4:
		var bd := 0.04
		var bq := Vector3.INF
		for q in P:
			var d := 1e9
			for v in out:
				d = minf(d, q.distance_to(v))
			if d > bd:
				bd = d
				bq = q
		if bq == Vector3.INF:
			break
		out.append(bq)
	return out


## Petits morceaux (moins de 65 cm) tout au bout de la voiture : ils tombent quand ce bout est écrasé de plus de 30 cm
## (car_part.gdshader, UV2.x : 1 devant, 2 derrière). Un groupe qui se touche tombe en entier, ou pas du tout s'il porte
## un feu ou une pièce (hold) ou relie deux autres morceaux (big).
static func _sup_drop(small: Array[Dictionary], big: Array[AABB], hold: Array[AABB], sm: Dictionary, smt: Dictionary) -> void:
	if small.size() > 800:
		return
	var seen := {}
	for i0 in small.size():
		if seen.has(i0):
			continue
		seen[i0] = true
		var g := PackedInt32Array([i0])
		var bg := {}
		var no := false
		var i := 0
		while i < g.size():
			var b: AABB = (small[g[i]]["b"] as AABB).grow(0.03)
			i += 1
			if not no:
				for x in hold:
					if b.intersects(x):
						no = true
						break
				if not no:
					for k in big.size():
						if b.intersects(big[k]):
							bg[k] = true
					no = bg.size() > 1
			for k in small.size():
				if not seen.has(k) and b.intersects(small[k]["b"]):
					seen[k] = true
					g.append(k)
		if no:
			for k in g:
				small[k]["no"] = true
	# Un groupe à moins de 8 cm d'un groupe gardé reste avec lui.
	for it in 6:
		var ch := false
		for a in small:
			if a["no"]:
				continue
			var b: AABB = (a["b"] as AABB).grow(0.08)
			for x in small:
				if x["no"] and b.intersects(x["b"]):
					a["no"] = true
					ch = true
					break
		if not ch:
			break
	for a in small:
		if a["no"]:
			continue
		var k: String = a["k"]
		if not sm.has(k):
			var z := PackedByteArray()
			z.resize((smt[k][0] as PackedVector3Array).size())
			sm[k] = z
		var va: PackedByteArray = sm[k]
		var I: PackedInt32Array = smt[k][1]
		for t: int in a["e"][0]:
			for q in 3:
				va[I[t * 3 + q]] = a["v"]
		sm[k] = va


## Chaîne : un morceau fixe, un feu ou une pièce qui ne touche ni la caisse ni un ouvrant (feu posé sur un élargisseur) suit
## ce qui le porte. De proche en proche : les contacts serrés d'abord, les contacts lâches (5 cm) seulement à défaut.
static func _sup_chain(S: Dictionary, D: Dictionary, R: Dictionary, o: Vector3, smt: Dictionary, lfl: Array, nt: int, all: int, ab: int, hw: float, rig: Array[Dictionary], rmt: Dictionary, tg: Array[Dictionary], boxes: Array, pnl: int) -> void:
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
		var df: Array = smt[k][3]
		for e: Array in smt[k][2]["c"]:
			var ts: PackedInt32Array = e[0]
			var lo := _sup_loose(D, R, o, P, I, ts, nt)
			if lo or df.has(ts[0]):
				# 4e valeur : cible de repli, si aucun voisin ne le tient (-1 : la caisse, 0 : aucune).
				var pf := -1 if tl.is_empty() or tl[ts[0]] == 0 else int(tl[ts[0]])
				fl.append([k, ts, (e[1] as AABB).grow(0.08), 0 if lo else pf])
				for t in ts:
					lab[t] = 0
		_sg_mark(R2, o, P, I, 0, lab)
	var zero := PackedInt32Array()
	zero.resize(nt + 1)
	var ls := false
	var nw: Array[AABB] = []          # posés à la passe d'avant : seuls leurs voisins sont à revoir
	for it in 16:
		var dn := []
		var nx: Array[AABB] = []
		for j in range(fl.size() - 1, -1, -1):
			var k: String = fl[j][0]
			var ts: PackedInt32Array = fl[j][1]
			var P: PackedVector3Array = smt[k][0]
			var I: PackedInt32Array = smt[k][1]
			if ls and int(fl[j][3]) != 0:
				continue
			if not ls:
				var bx: AABB = fl[j][2]
				if it > 0 and not nw.any(func(b: AABB) -> bool: return bx.intersects(b)):
					continue
				if not _sup_any(_sup_near(R2, o, P, I, ts, zero, 0, true)):
					continue
			var vs := {}
			for t in ts:
				for q in 3:
					vs[I[t * 3 + q]] = true
			var c := zero.duplicate()
			var tot := false
			for v: int in vs:
				var m := _sup_at(R2, o, P[v])
				if m != 0:
					tot = true
					for b in nt + 1:
						if (m >> b) & 1:
							c[b] += 1
			if not tot:
				continue
			var aw := ab if k == "def:btrim" and not _sup_mid((fl[j][2] as AABB).grow(-0.08), hw) else all
			if c[0] > 0:
				aw &= ~_sup_big(boxes, (fl[j][2] as AABB).grow(-0.08), pnl)
			aw &= ~_sup_far(boxes, (fl[j][2] as AABB).grow(-0.08), pnl)
			var L := _sup_pick(c, aw, vs.size(), 0.0)
			if L == 0:
				L = _sup_tight(R2, o, P, I, ts, nt, aw)
			if L == 0 and int(fl[j][3]) != 0:
				L = _sup_pick(_sup_near(R2, o, P, I, ts, zero.duplicate(), 0, false), aw, 1, 0.0)
			var tl: PackedByteArray = M[k]
			if L > 0 and tl.is_empty():
				tl.resize(I.size() / 3)
			if not tl.is_empty():
				for t in ts:
					tl[t] = L
				M[k] = tl
			dn.append([P, I, ts, (1 << L) if L > 0 else 1])
			nx.append(fl[j][2])
			fl.remove_at(j)
		for e in dn:
			_sg_mark(R2, o, e[0], e[1], e[3], PackedInt32Array(), false, e[2])
		if dn.is_empty() and not ls:
			# Plus aucun contact serré : ceux qui ont une cible de repli la gardent, et tiennent à leur tour leurs voisins.
			for j in range(fl.size() - 1, -1, -1):
				if int(fl[j][3]) != 0:
					dn.append(fl[j])
					nx.append(fl[j][2])
					_sg_mark(R2, o, smt[fl[j][0]][0], smt[fl[j][0]][1], 1 << maxi(int(fl[j][3]), 0), PackedInt32Array(), false, fl[j][1])
					fl.remove_at(j)
		if dn.is_empty() and ls:
			break
		ls = dn.is_empty()
		if not ls:
			nw = nx
	var SL: Array = S["l"]
	for e in lfl:
		var mt: Array = e[1]
		var s := _sup_near(R, o, mt[0], mt[1], PackedInt32Array(), zero.duplicate(), 0, false)
		var h := int(e[2])
		if (e[3] as Array).size() > 2:
			# Feu en plusieurs barrettes : une accroche par barrette, sur son boîtier ; il casse si elles s'écartent (_push).
			var an := PackedVector3Array()
			for c: Array in e[3]:
				var w := PackedVector3Array()
				for v: int in c[2]:
					w.append(mt[0][v])
				var a := _sup_anc({}, R2, o, [w], 0, false)
				if not a.is_empty():
					an.append(a[0])
			if an.size() > 1:
				S["la"][e[0]] = an
				S["lr"][e[0]] = true
		# Cible : la plus touchée ; à défaut de contact, ce que suivent les garnitures voisines.
		var tn := _sup_any(s)
		if h == 0 and tn and s[0] == 0:
			h = _sup_best(s, all)
		if h > 0:
			# Feu à côté d'un ouvrant mais tenu par son boîtier : il suit le boîtier.
			var g := _sup_near(R2, o, mt[0], mt[1], PackedInt32Array(), zero.duplicate(), 0, false)
			var b := 0
			for i in g.size():
				if g[i] > g[b]:
					b = i
			var nn := 0
			for q: Vector3 in mt[0]:
				if (_sup_atn(R, o, q) >> h) & 1:
					nn += 1
			SL[e[0]] = b if g[b] > 2 * s[h] or (g[b] > 0 and nn * 2 < (mt[0] as PackedVector3Array).size()) else h
			continue
		if tn:
			continue
		var c := zero.duplicate()
		for q: Vector3 in mt[0]:
			var m := _sup_at(R2, o, q)
			for b in nt + 1:
				if (m >> b) & 1:
					c[b] += 1
		var L := _sup_pick(c, all, (mt[0] as PackedVector3Array).size(), 0.0)
		SL[e[0]] = L if L > 0 else _sup_tight(R2, o, mt[0], mt[1], PackedInt32Array(), nt, all)
	for q in rig:
		var key: String = q["key"]
		var e: Array = rmt[key]
		# Accroche sur une garniture (rétroviseur posé contre la vitre), à défaut de tôle.
		if ((S["a"] as Dictionary)[key] as PackedVector3Array).is_empty():
			(S["a"] as Dictionary)[key] = _sup_anc({}, R2, o, e[3], 0, true)
		# Pièce qui ne touche que des garnitures : elle suit ce qui les porte.
		if q.has("lo") or int((S["p"] as Dictionary)[key]) > 0 or _sup_any(e[2]):
			continue
		var s := zero.duplicate()
		for mt in e[0]:
			s = _sup_near(R2, o, mt[1][0], mt[1][1], PackedInt32Array(), s, e[1], false)
		if s[0] == 0:
			(S["p"] as Dictionary)[key] = _sup_host(S, tg, s, e[1])


## Morceau (triangles ts) qui ne touche rien dans D, ou petit morceau seulement à côté de quelque chose (aucun contact serré).
static func _sup_loose(D: Dictionary, R: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, ts: PackedInt32Array, nt: int) -> bool:
	var hit := false
	for t in ts:
		if int(D.get(_sg_key(o, P[I[t * 3]]), 0)) != 0 or int(D.get(_sg_key(o, P[I[t * 3 + 1]]), 0)) != 0 or int(D.get(_sg_key(o, P[I[t * 3 + 2]]), 0)) != 0:
			hit = true
			break
	if not hit:
		return true
	if ts.size() >= 600:
		return false
	var z := PackedInt32Array()
	z.resize(nt + 1)
	return not _sup_any(_sup_near(R, o, P, I, ts, z, 0, true))


static func _sup_any(c: PackedInt32Array) -> bool:
	for v in c:
		if v != 0:
			return true
	return false


static func _sup_best(s: PackedInt32Array, allow: int) -> int:
	var b := 0
	for i in range(1, s.size()):
		if (allow >> i) & 1 and s[i] > s[b]:
			b = i
	return b


## Bits de la case de q et de ses 26 voisines dans une grille non étendue.
static func _sup_at(R: Dictionary, o: Vector3, q: Vector3) -> int:
	var k := _sg_key(o, q)
	if k < 0:
		return 0
	var m := 0
	for dz in [-SUP_Z, 0, SUP_Z]:
		for dy in [-SUP_Y, 0, SUP_Y]:
			for dx in [-1, 0, 1]:
				m |= int(R.get(k + dx + dy + dz, 0))
	return m


## Contact serré : bits des cases à moins de 2 cm de q.
static func _sup_atn(R: Dictionary, o: Vector3, q: Vector3) -> int:
	var a := (q - o - Vector3.ONE * 0.02) / SUP_H
	var b := (q - o + Vector3.ONE * 0.02) / SUP_H
	var m := 0
	var x0 := floori(a.x)
	var x1 := floori(b.x)
	for z in range(floori(a.z), floori(b.z) + 1):
		for y in range(floori(a.y), floori(b.y) + 1):
			var k := y * SUP_Y + z * SUP_Z
			m |= int(R.get(k + x0, 0))
			if x1 != x0:
				m |= int(R.get(k + x1, 0))
	return m


## Contacts serrés des triangles ts (vide : tous) avec chaque cible, ajoutés à c ; un point tous les 4 cm. first : s'arrête au
## premier contact ; own : bit ignoré.
static func _sup_near(R: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, ts: PackedInt32Array, c0: PackedInt32Array, own: int, first: bool) -> PackedInt32Array:
	var c := c0.duplicate()
	var nb := c.size()
	var n := I.size() / 3 if ts.is_empty() else ts.size()
	var seen := {}
	for w in n:
		var t := (w if ts.is_empty() else ts[w]) * 3
		var a := P[I[t]]
		var u := P[I[t + 1]] - a
		var v := P[I[t + 2]] - a
		var l := maxf(maxf(maxf(absf(u.x), absf(u.y)), absf(u.z)), maxf(maxf(absf(v.x), absf(v.y)), absf(v.z)))
		var q := clampi(ceili(l / 0.04), 1, 40)
		if q == 1:
			for e in 3:
				var i := I[t + e]
				if seen.has(i):
					continue
				seen[i] = true
				var m := _sup_atn(R, o, P[i]) & ~own
				if m != 0:
					for b in nb:
						if (m >> b) & 1:
							c[b] += 1
					if first:
						return c
			continue
		for i in q + 1:
			for j in q + 1 - i:
				var m := _sup_atn(R, o, a + u * (float(i) / q) + v * (float(j) / q)) & ~own
				if m != 0:
					for b in nb:
						if (m >> b) & 1:
							c[b] += 1
					if first:
						return c
	return c


## Cible permise la plus touchée de près par les triangles ts ; 0 dès qu'ils touchent la caisse.
static func _sup_tight(R: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, ts: PackedInt32Array, nt: int, allow: int) -> int:
	var s := PackedInt32Array()
	s.resize(nt + 1)
	var step := 24
	var n := I.size() / 3 if ts.is_empty() else ts.size()
	for i in range(0, n, step):
		var part := ts.slice(i, i + step) if not ts.is_empty() else PackedInt32Array(range(i, mini(n, i + step)))
		s = _sup_near(R, o, P, I, part, s, 0, false)
		if s[0] != 0:
			return 0
	return _sup_best(s, allow)


## Morceaux d'un seul tenant (sommets soudés au mm) : {wd : sommet soudé de chaque sommet, c : [[triangles, boîte, sommets]…]}.
static func _sup_pieces(P: PackedVector3Array, I: PackedInt32Array) -> Dictionary:
	var nv := P.size()
	var par := PackedInt32Array()
	par.resize(nv)
	var pk := {}
	for i in nv:
		var key := Vector3i((P[i] * 1000.0).round())
		var j: int = pk.get(key, -1)
		if j < 0:
			pk[key] = i
			par[i] = i
		else:
			par[i] = j
	var wd := par.duplicate()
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
	var ci := {}
	var ct: Array[PackedInt32Array] = []
	var cv: Array[PackedInt32Array] = []
	var used := PackedByteArray()
	used.resize(nv)
	for t in I.size() / 3:
		var r := I[t * 3]
		while par[r] != r:
			r = par[r]
		var c: int = ci.get(r, -1)
		if c < 0:
			c = ct.size()
			ci[r] = c
			ct.append(PackedInt32Array())
			cv.append(PackedInt32Array())
		ct[c].append(t)
		for q in 3:
			var v := I[t * 3 + q]
			if used[v] == 0:
				used[v] = 1
				cv[c].append(v)
	var out := []
	for c in ct.size():
		var b := AABB(P[cv[c][0]], Vector3.ZERO)
		for v in cv[c]:
			b = b.expand(P[v])
		out.append([ct[c], b, cv[c]])
	return {"wd": wd, "c": out}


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
	if not is_instance_valid(mi):
		return
	var G: Dictionary = S["g"]
	if (S["sm"] as Dictionary).has(k):
		# Petits morceaux de bout de voiture : marqués dans UV2.x (car_part.gdshader).
		if not G.has("sm:" + k):
			var a := mi.mesh.surface_get_arrays(0)
			var u2 := PackedVector2Array()
			var old: Variant = a[Mesh.ARRAY_TEX_UV2]      # habitacle : la tôle qui le couvre (_walled) reste marquée
			for v: int in S["sm"][k]:
				u2.append(Vector2(v, 0.0) if v > 0 or old == null else (old as PackedVector2Array)[u2.size()])
			a[Mesh.ARRAY_TEX_UV2] = u2
			a[Mesh.ARRAY_TANGENT] = null
			var am := ArrayMesh.new()
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			G["sm:" + k] = am
		mi.mesh = G["sm:" + k]
	var tl: PackedByteArray = (S["m"] as Dictionary).get(k, PackedByteArray())
	if tl.is_empty():
		return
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
		s.name = ("int__%s_%d" if k.begins_with("int__") else "porte_%s_%d") % [k.validate_node_name(), i]      # int : habitacle (Car.interior)
		i += 1
		s.mesh = e[1]
		s.visible = mi.visible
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
		elif mat is ShaderMaterial and _glass_mats.has(mat):
			# Vitre posée sur un ouvrant : même verre, au pivot et au pli de l'ouvrant.
			var gl := mat.duplicate() as ShaderMaterial
			gl.set_shader_parameter("lpos_off", e[2])
			gl.set_shader_parameter("dent_k", 1.0 if pan else 0.0)
			_mats.append(gl)
			_glass_mats.append(gl)
			mat = gl
		s.material_override = mat
		(t["m"] as Node3D).add_child(s)
		if mat == paint:
			s.set_instance_shader_parameter("lpos_off", e[2])
			s.set_instance_shader_parameter("dent_k", (1.0 if pan else 0.0) + (4.0 if _own_of(k) != null else 0.0))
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
				# Pliée au même choc (_bend_part) : son décalage n'est pas encore appliqué (_push), sans lui elle quitterait l'ouvrant.
				if q.has("dp") and q.has("p0") and not q.get("hosted", false):
					nd.position = (q["h0"] if q.has("hinge") else q["p0"]) + (q.get("da", Vector3.ZERO) as Vector3) + (q["dp"] as Vector3)
				nd.reparent(h, true)
			q["hosted"] = true
			if p.has("pid"):
				q["hb"] = nd.position          # l'ouvrant se creuse encore après : _push
				q["hd"] = q.get("da", Vector3.ZERO)
	for l in _lights:
		# Un feu déjà arraché laisse son logement et ses fils sur la pièce.
		if l.get("sup") == h and not l.has("host") and is_instance_valid(l["mi"]):
			var mi: MeshInstance3D = l["mi"]
			mi.reparent(h, true)
			l["host"] = h
			l["hp"] = mi.position
			l["hp0"] = mi.position
			if p.has("pid"):
				l["hd"] = l.get("da", Vector3.ZERO)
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
			elif mat and (mat.shader == preload("res://shaders/car_part.gdshader") or _glass_mats.has(mat)):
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
static func _sg_mark(R: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, bit: int, lab := PackedInt32Array(), small := false, ts := PackedInt32Array()) -> void:
	var vb := PackedInt32Array()
	vb.resize(P.size())
	var h2 := SUP_H * SUP_H
	if small:
		for t in I.size() / 3:
			var bt := bit if lab.is_empty() else lab[t]
			vb[I[t * 3]] |= bt
			vb[I[t * 3 + 1]] |= bt
			vb[I[t * 3 + 2]] |= bt
	for w in (0 if small else (I.size() / 3 if ts.is_empty() else ts.size())):
		var t := w if ts.is_empty() else ts[w]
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


## Contacts serrés des sommets vs avec chaque cible (c[0] : la caisse).
static func _sup_tv(R: Dictionary, o: Vector3, P: PackedVector3Array, vs: Array, nt: int) -> PackedInt32Array:
	var c := PackedInt32Array()
	c.resize(nt + 1)
	for v: int in vs:
		var m := _sup_atn(R, o, P[v])
		if m != 0:
			for b in nt + 1:
				if (m >> b) & 1:
					c[b] += 1
	return c


## Cible de chaque triangle d'un maillage fixe (sommets P dans le repère du véhicule) : un morceau d'un seul tenant (sommets
## soudés au mm) part entier s'il tient dans la boîte de sa cible (ou si whole) ; une longue baguette qui court sur plusieurs
## ouvrants est coupée en tranches (_sup_slice). Vide si rien ne part.
## Un morceau que la règle générale laisse sur la caisse sans qu'il la touche de près tient à ce qu'il touche (_sup_tight) ; s'il
## touche d'autres garnitures (al), il attend de savoir ce qu'elles suivent (df, étape _sup_chain).
static func _sup_mesh(D: Dictionary, R: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, pc: Dictionary, nt: int, allow: int, boxes: Array, whole: bool, minf: float, al: Array[AABB] = [], df := [], side := -1, hw := 0.0, pnl := -1) -> PackedByteArray:
	var nv := P.size()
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
	var out := PackedByteArray()
	out.resize(I.size() / 3)
	var hit := false
	var allow0 := allow
	for e: Array in pc["c"]:
		var ts: PackedInt32Array = e[0]
		var box: AABB = e[1]
		allow = (allow0 if side < 0 or _sup_mid(box, hw) else side) & ~_sup_far(boxes, box, pnl)
		var a := PackedInt32Array()
		a.resize(nt + 1)
		for v: int in e[2]:
			var m := vm[v]
			if m != 0:
				for b in nt + 1:
					if (m >> b) & 1:
						a[b] += 1
		var sb := 0
		for i in range(1, nt + 1):
			if a[i] > 0:
				sb |= 1 << i
		sb &= _sup_big(boxes, box, pnl) & allow
		if sb != 0:
			var zs := PackedInt32Array()
			zs.resize(nt + 1)
			if a[0] == 0:
				zs = _sup_near(R, o, P, I, ts, zs, 0, false)
			for i in range(1, nt + 1):
				if (sb >> i) & 1 and zs[i] == 0:
					allow &= ~(1 << i)
		var bi := 0
		var bc := 0
		var nz := 0
		for i in nt + 1:
			if a[i] > 0:
				nz += 1
			if i > 0 and (allow >> i) & 1 and a[i] > bc:
				bc = a[i]
				bi = i
		if bi == 0:
			continue
		if whole or (boxes[bi] as AABB).grow(0.15).encloses(box) or maxf(box.size.x, maxf(box.size.y, box.size.z)) < 1.3:
			var L := _sup_pick(a, allow, (e[2] as PackedInt32Array).size(), minf)
			# À côté de cette cible plus qu'il ne la touche : ses voisins passent d'abord (_sup_chain).
			if L > 0 and not al.is_empty() and ts.size() < 600 and _sup_next(al, box):
				var nn := 0
				for v: int in e[2]:
					if (_sup_atn(R, o, P[v]) >> L) & 1:
						nn += 1
				if nn * 2 < (e[2] as PackedInt32Array).size():
					df.append(ts[0])
			# Contacts partagés entre la caisse et un ouvrant (insigne en haut d'une aile) : le contact serré décide.
			var sv := PackedInt32Array()
			var ns := (e[2] as PackedInt32Array).size()
			if L == 0 and a[0] > 0 and ts.size() < 600:
				sv = _sup_tv(R, o, P, e[2], nt)
				L = _sup_pick(sv, allow, ns, 0.5)
			if L == 0:
				L = _sup_tight(R, o, P, I, ts, nt, allow)
				if L == 0 and a[0] == 0 and nz == 1:
					L = bi
				if L > 0 and _sup_next(al, box):
					df.append(ts[0])
					L = 0
				elif L == 0 and ts.size() < 600 and _sup_next(al, box):
					# Même règle pour un petit morceau laissé à la caisse sans vraiment la toucher, ou collé autant à un ouvrant
					# qu'à elle (lettre d'un insigne).
					if sv.is_empty():
						sv = _sup_tv(R, o, P, e[2], nt)
					if sv[0] * 2 < ns or sv[_sup_best(sv, allow)] * 2 >= ns:
						df.append(ts[0])
			if L > 0:
				hit = true
				for t in ts:
					out[t] = L
			continue
		if _sup_slice(R, o, ts, out, P, I, pc["wd"], vm, box, boxes, a, nt, allow, pnl):
			hit = true
		out = _sup_isle(ts, out, I, pc["wd"], vm)
	return out if hit else PackedByteArray()


## Cadre d'une vitre qu'une porte emporte (frames : [rang de la porte, vitre]) : un morceau d'un seul tenant resté tout entier à
## la caisse, contenu dans le plan de la vitre (8 cm) et son pourtour (12 cm, comme _takes_pane) et qui touche la porte, part avec
## elle. N'ajoute que des étiquettes à des morceaux restés à la caisse (web : supFrame).
static func _sup_frame(D: Dictionary, o: Vector3, P: PackedVector3Array, I: PackedInt32Array, pc: Dictionary, out: PackedByteArray, frames: Array) -> PackedByteArray:
	if frames.is_empty():
		return out
	for e: Array in pc["c"]:
		var ts: PackedInt32Array = e[0]
		var pris := false
		if not out.is_empty():
			for t in ts:
				if out[t] != 0:
					pris = true
					break
		if pris:
			continue
		for f: Array in frames:
			var j: int = f[0]
			var w: Dictionary = f[1]
			var c: Vector3 = w["c"]
			var n: Vector3 = w["n"]
			var u: Vector3 = w["u"]
			var v: Vector3 = w["v"]
			var h: Vector2 = w["h"]
			var dans := true
			var touche := false
			for q: int in e[2]:
				var d := P[q] - c
				if absf(d.dot(n)) >= 0.08 or absf(d.dot(u)) >= h.x + 0.12 or absf(d.dot(v)) >= h.y + 0.12:
					dans = false
					break
				var k := _sg_key(o, P[q])
				if not touche and k >= 0 and (int(D.get(k, 0)) >> j) & 1:
					touche = true
			if dans and touche:
				if out.is_empty():
					out.resize(I.size() / 3)
				for t in ts:
					out[t] = j
				break
	return out


## Baguette ts (boîte box, contacts a) qui court sur plusieurs ouvrants : coupée en tranches entières dans sa longueur (25 cm au
## plus, arrêtées au bord des ouvrants), chacune suit ce qu'elle touche le plus ; une pièce rigide n'emporte que les tranches
## qu'elle touche de près. Triangle par triangle, la part de la caisse et celle de l'ouvrant se séparaient en dents de peigne
## (web : supSlice). Remplit out ; vrai si une tranche part.
static func _sup_slice(R: Dictionary, o: Vector3, ts: PackedInt32Array, out: PackedByteArray, P: PackedVector3Array, I: PackedInt32Array, wd: PackedInt32Array, vm: PackedInt32Array, box: AABB, boxes: Array, a: PackedInt32Array, nt: int, allow: int, pnl: int) -> bool:
	var ax := box.get_longest_axis_index()
	# Longeron : tenu par la caisse, son bout ne part pas avec un pare-chocs.
	if ax == Vector3.AXIS_Z and box.size.z > 1.5:
		allow &= pnl
		if allow == 0:
			return false
	var lo := box.position[ax]
	var hi := box.end[ax]
	var ed: Array[float] = [lo, hi]
	for i in range(1, nt + 1):
		if (allow >> i) & 1 == 0 or a[i] == 0:
			continue
		var b: AABB = boxes[i]
		for x: float in [b.position[ax], b.end[ax]]:
			if x > lo + 0.03 and x < hi - 0.03 and not ed.any(func(y: float) -> bool: return absf(x - y) < 0.03):
				ed.append(x)
	ed.sort()
	var cuts := PackedFloat32Array()
	for i in ed.size() - 1:
		var n := maxi(1, ceili((ed[i + 1] - ed[i]) / 0.25))
		for k in range(1, n + 1):
			cuts.append(lerpf(ed[i], ed[i + 1], float(k) / n))
	var nb := cuts.size()
	# Morceaux d'un seul tenant de chaque tranche (sommet soudé, tranche).
	var par := {}
	var root := PackedInt32Array()
	for t in ts:
		var b := mini(cuts.bsearch((P[I[t * 3]][ax] + P[I[t * 3 + 1]][ax] + P[I[t * 3 + 2]][ax]) / 3.0), nb - 1)
		var r := -1
		for q in 3:
			var k := wd[I[t * 3 + q]] * nb + b
			var g: int = par.get_or_add(k, k)
			while g != k:
				k = g
				g = par[k]
			if r < 0:
				r = k
			elif k != r:
				par[k] = r
		root.append(r)
	var grp := {}
	for j in ts.size():
		var r := root[j]
		while int(par[r]) != r:
			r = par[r]
		root[j] = r
		if not grp.has(r):
			var z := PackedInt32Array()
			z.resize(nt + 1)
			grp[r] = [z, {}, 0]
		var c: PackedInt32Array = grp[r][0]
		var seen: Dictionary = grp[r][1]
		for q in 3:
			var v := I[ts[j] * 3 + q]
			if seen.has(v):
				continue
			seen[v] = true
			var m := vm[v]
			if m != 0:
				for e in nt + 1:
					if (m >> e) & 1:
						c[e] += 1
	var hit := false
	for r: int in grp:
		var vs: Array = (grp[r][1] as Dictionary).keys()
		var L := _sup_pick(grp[r][0], allow, vs.size(), 0.1)
		if L > 0 and (pnl >> L) & 1 == 0:
			L = _sup_pick(_sup_tv(R, o, P, vs, nt), allow & ~pnl, vs.size(), 0.5)
			if L == 0:
				L = _sup_pick(grp[r][0], allow & pnl, vs.size(), 0.1)
		grp[r][2] = L
		hit = hit or L > 0
	if hit:
		for j in ts.size():
			var L: int = grp[root[j]][2]
			if L > 0:
				out[ts[j]] = L
	return hit


## Cibles rigides plus petites que le morceau de boîte b : elles ne le portent que s'il les touche vraiment, sans toucher la caisse.
static func _sup_big(boxes: Array, b: AABB, pnl: int) -> int:
	var s := b.get_longest_axis_size() / 1.1
	var m := 0
	for i in range(1, boxes.size()):
		if (pnl >> i) & 1 == 0 and (boxes[i] as AABB).get_longest_axis_size() < s:
			m |= 1 << i
	return m


## Morceaux d'une pièce qui reste, donnés à un ouvrant dont la tôle visible (pt) est à plus de 5 cm : ils ne touchaient que
## la tôle qui recule avec lui (lamelles de la calandre d'o7), la pièce les garde (web : supAway).
static func _sup_away(out: PackedByteArray, P: PackedVector3Array, I: PackedInt32Array, pc: Dictionary, tg: Array[Dictionary], BP: PackedVector3Array, BI: PackedInt32Array) -> PackedByteArray:
	if out.is_empty():
		return out
	var any := false
	for e: Array in pc["c"]:
		var by := {}
		for t: int in e[0]:
			var L: int = out[t]
			if L == 0:
				continue
			var b: AABB = by.get(L, AABB(P[I[t * 3]], Vector3.ZERO))
			by[L] = b.expand(P[I[t * 3]]).expand(P[I[t * 3 + 1]]).expand(P[I[t * 3 + 2]])
		for L: int in by:
			var b: AABB = (by[L] as AABB).grow(0.05)
			var near := not tg[L - 1].has("pt")
			if not near:
				for u: int in tg[L - 1]["pt"]:
					var x := BP[BI[u * 3]]
					var y := BP[BI[u * 3 + 1]]
					var z := BP[BI[u * 3 + 2]]
					var hi := x.max(y).max(z)
					var lo := x.min(y).min(z)
					if hi.x < b.position.x or hi.y < b.position.y or hi.z < b.position.z or lo.x > b.end.x or lo.y > b.end.y or lo.z > b.end.z:
						continue
					# Un point du triangle, tous les 4 cm, dans la boîte.
					var n := maxi(1, ceili(AABB(lo, hi - lo).get_longest_axis_size() / 0.04))
					for i in n + 1:
						for j in n + 1 - i:
							if b.has_point((x * float(n - i - j) + y * float(i) + z * float(j)) / float(n)):
								near = true
								break
						if near:
							break
					if near:
						break
			if near:
				any = true
			else:
				for t: int in e[0]:
					if out[t] == L:
						out[t] = 0
	return out if any else PackedByteArray()


## Cibles rigides qui ne portent jamais un morceau de boîte b : trois fois plus petites que lui (une bavette ne tient pas
## la benne) ou à plus de 30 cm (web : supFar).
static func _sup_far(boxes: Array, b: AABB, pnl: int) -> int:
	var s := b.get_longest_axis_size() / 3.0
	var g := b.grow(0.3)
	var m := 0
	for i in range(1, boxes.size()):
		if (pnl >> i) & 1 == 0 and ((boxes[i] as AABB).get_longest_axis_size() < s or not g.intersects(boxes[i])):
			m |= 1 << i
	return m


## Un autre morceau de garniture à moins de 3 cm de la boîte b.
static func _sup_next(al: Array[AABB], b: AABB) -> bool:
	var bg := b.grow(0.03)
	for q in al:
		if bg.intersects(q) and not q.is_equal_approx(b):
			return true
	return false


## Morceau entièrement au milieu de la voiture (entre les passages de roue).
static func _sup_mid(b: AABB, hw: float) -> bool:
	return b.position.x > -hw and b.end.x < hw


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
				if is_instance_valid(q["m"]):
					_carry_off(q, q["m"])      # et ce qui y tient (feu de la roue de secours)
		# tw : les gyrophares tiennent aussi à l'arceau.
		if car.type_id == "tw" and p["key"] == "arceau":
			for q in _parts:
				if q["key"] == "beacons" and not q["done"]:
					_drop_part(q)
		for l in _lights:
			if l.get("host") != m:
				continue
			if int(l["st"]) < 3:
				_light_carry(l, m)
			elif l.has("wires"):
				for w in l["wires"]:
					if is_instance_valid(w):
						(w as Node).queue_free()
				l.erase("wires")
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


## Premier stade d'une pièce fixée : elle se tord ou se rabat.
func _bend_part(p: Dictionary) -> void:
	Diag.car(car, "pièce pliée")
	var m: Node3D = p["m"]
	_shadow_on(m)
	var key: String = p["key"]
	var sx := signf((p["p0"] as Vector3).x + 1e-4)
	if key.begins_with("mir"):
		m.rotation = Vector3(randf_range(-0.15, 0.15), sx * randf_range(0.7, 1.1), -sx * randf_range(0.1, 0.35))
	elif key.begins_with("exh"):
		m.rotation.x = randf_range(0.25, 0.45)
		p["dp"] = Vector3(0.0, -0.05, 0.0)
		p["drag"] = Vector3(0.0, 0.0, -0.12)
		_drag.append(p)
	elif key == "ant":
		m.rotation = Vector3(randf_range(-0.7, 0.7), 0.0, randf_range(-0.6, 0.6))
	elif key == "grille":
		m.rotation = Vector3(randf_range(0.08, 0.2), 0.0, randf_range(-0.08, 0.08))
		p["dp"] = Vector3(0.0, -0.02, -0.03)
	elif not key.contains("~"):
		# Pièce longue : elle bouge à peine, ses bouts restent contre la caisse.
		var bb: AABB = p.get("bb", AABB())
		var am := minf(0.08, 0.03 / maxf(0.1, bb.get_longest_axis_size()))
		m.rotation = Vector3(randf_range(-am, am), randf_range(-am, am), randf_range(-am, am))
	if p.has("an") and not key.begins_with("exh"):
		# Elle tourne autour de son accroche (la plus proche de la caisse pour un rétroviseur), pas de son pivot.
		var an: PackedVector3Array = p["an"]
		var k := Vector3.ZERO
		if key.begins_with("mir"):
			var x0 := 1e9
			for a in an:
				x0 = minf(x0, absf(a.x))
			var nk := 0
			for a in an:
				if absf(a.x) < x0 + 0.015:
					k += a
					nk += 1
			k /= nk
		else:
			for a in an:
				k += a / an.size()
			# Accroche prise sur une grande pièce voisine (marchepied tenu par le pare-chocs) : pas de bras de levier.
			if p.has("box") and not (p["box"] as AABB).grow(0.2).has_point(k):
				k = p["p0"]
		k -= p["p0"] as Vector3
		var d := k - m.basis * k
		if key.begins_with("mir"):
			d.x -= sx * 0.02          # rabattu, il s'appuie contre la porte
		if p.get("hosted", false):
			m.position += d
			if p.has("hb"):
				p["hb"] += d
		else:
			p["dp"] = d + (p["dp"] if p.has("dp") else Vector3.ZERO)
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
	if sz.z > 0.6:
		# Pare-chocs qui revient sur les flancs : la poutre est au bout.
		c.z = (p["p0"] as Vector3).z + (bb.end.z if sg > 0.0 else bb.position.z) - sg * 0.25
		sz.z = 0.5
	var fs := Vector3(sz.x * 0.86, maxf(0.06, sz.y * 0.5), minf(0.16, maxf(0.06, sz.z * 0.3)))
	var mf := MeshInstance3D.new()
	mf.mesh = _box_at(c + Vector3(0.0, sz.y * 0.04, -sg * sz.z * 0.12), fs)
	mf.material_override = _part_mat(_core_mat(true))
	core.add_child(mf)
	var mb := MeshInstance3D.new()
	mb.mesh = _box_at(c + Vector3(0.0, 0.0, -sg * (sz.z * 0.12 + fs.z * 0.5 + 0.03)), Vector3(sz.x * 0.94, maxf(0.05, sz.y * 0.22), 0.06))
	mb.material_override = _part_mat(_core_mat(false))
	core.add_child(mb)
	# La poutre tient à la caisse par deux absorbeurs (tubes) qui vont jusqu'à la tôle, mesurée dans la grille de contact.
	var bk := c.z - sg * (sz.z * 0.12 + fs.z * 0.5 + 0.06)
	var best := _sup_gap(Vector3(c.x - sz.x * 0.3, c.y, bk), -sg, minf(1.2, _sup_gap(Vector3(c.x + sz.x * 0.3, c.y, bk), -sg, 1.2)))
	if best >= 1.2:
		mf.queue_free()
		mb.queue_free()
	else:
		var ln := best + 0.06
		for fx: float in [-0.3, 0.3]:
			var st := MeshInstance3D.new()
			st.mesh = _box_at(Vector3(c.x + fx * sz.x, c.y, bk + sg * 0.02 - sg * ln * 0.5), Vector3(maxf(0.05, sz.x * 0.035), clampf(sz.y * 0.3, 0.06, 0.16), ln))
			st.material_override = mb.material_override
			core.add_child(st)
	# Pliées par le shader, loin de leur boîte de départ : sans marge, leur ombre disparaissait hors du lot.
	for mi: MeshInstance3D in core.get_children():
		mi.extra_cull_margin = 0.6
	p["core"] = core


## Distance (m, max au plus) de q à la première tôle encore là, le long de z dans le sens sg.
func _sup_gap(q: Vector3, sg: float, mx: float) -> float:
	if _sup.is_empty():
		return mx
	var ok := 1
	for i in int(_sup["np"]):
		if not _sup_tg[i]["done"]:
			ok |= 1 << (i + 1)
	var o: Vector3 = _sup["o"]
	var gr: Dictionary = _sup["gr"]
	var t := 0.0
	while t < mx:
		var k := _sg_key(o, q + Vector3(0.0, 0.0, sg * t))
		if k >= 0:
			for dy in [-SUP_Y, 0, SUP_Y]:
				for dx in [-1, 0, 1]:
					if int(gr.get(k + dx + dy, 0)) & ok:
						return t
		t += 0.02
	return mx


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
	var stiff := false                                  # malle raidie par son aileron (w2)
	for q in _parts:
		stiff = stiff or (q.get("sup") == p["m"] and float(q["th"]) > 900.0)
	_panel_event(p, "pop" if (randf() < 0.5 or float(p["len"]) < 0.4 or stiff) else "fold")   # une trappe verticale ne se plie pas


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
	# Une roue par essieu s'envole avec son disque ou son tambour (roues jumelées : les deux ensemble) ; le moyeu nu
	# reste (car_corners.gd).
	var gone := {}
	for piv: Node3D in nodes:
		var z0 := float(piv.get_meta("z0", w["z"]))
		var spn := piv.get_child(0) as Node3D
		if gone.has(z0):
			var mate: Node3D = gone[z0]
			spn.reparent(mate, false)
			spn.position.x = float(piv.get_meta("x0", 0.0)) - float(mate.get_meta("x0", 0.0))
			piv.queue_free()
			continue
		gone[z0] = piv
		var disc := CarCorners.wheel_disc(car, k < 2)
		if disc:
			disc.position.x *= -float(w["side"])
			spn.add_child(disc)
	nodes.clear()
	for z0: float in gone:
		var piv: Node3D = gone[z0]
		var kick := Vector3.ZERO
		if dv > 0.0:
			var pos := piv.global_position
			var nw := car.global_basis * n
			var out := Vector3(-nw.x, 0.0, -nw.z).normalized() if Vector2(nw.x, nw.z).length() > 0.1 else Vector3.UP
			kick = _kick(n, dv, 1.1)
			Fx.inst.tear(pos, out, 1.1, Color(0.1, 0.1, 0.1))
		Fx.inst.add_debris(piv, car.wr, car.linear_velocity, true, kick)
	# Le marchepied posé contre la roue part avec elle.
	var wx := float(w["x"])
	var wz := float(w["z"])
	for p in _parts:
		var b: AABB = p["box"]
		if not p["done"] and String(p["key"]).begins_with("step") and b.get_center().x * wx > 0.0 and b.position.z < wz + car.wr and b.end.z > wz - car.wr * 0.6:
			_drop_part(p)


## Pneu qui éclate (lv 1) ou se déchire et quitte la jante (lv 2) : lambeaux de caoutchouc ;
## il reste des bouts de pneu accrochés à la jante, qui tournent avec elle.
func on_tire(k: int, lv: int) -> void:
	Diag.car(car, "pneu")
	if car.lot:
		car.lot.poke()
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
	snow_melt(34.0)
	_dead_t = Car.sim_t
	if not car.drowned:                # sous la glace, rien ne brûle ni n'éclate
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
	if l.get("multi", false) and not l["bar"]:
		_light_torn(l)      # barrettes séparées : rien pour les tenir au bout des fils
		return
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
	l["lo"] = Vector3(randf_range(-0.03, 0.03), -minf(hs.y * 1.8, 0.2) - 0.04, fz * (minf(hs.z, 0.1) + 0.03))   # un grand feu ne sort qu'à moitié
	# Un bandeau de feux de toute la largeur pend presque droit : ses bouts ne s'écartent pas de la caisse.
	var rx := minf(0.7, 0.1 / maxf(0.01, maxf(hs.y, hs.z)))
	var rz := minf(0.35, 0.08 / maxf(0.01, hs.x))
	l["rx"] = fz * randf_range(rx * 0.5, rx)
	l["rz"] = randf_range(-rz, rz)
	l["sw"] = Vector2(0.15 * rx / 0.7, 0.1 * rz / 0.35)      # balancement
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
	if DebrisShape.size_of(DebrisShape.box(lens)) < DebrisShape.SMALL_LAMP:
		lens.get_parent().remove_child(lens)      # petit feu : seulement ses éclats
		lens.queue_free()
	else:
		Fx.inst.add_debris(lens, 0.2, car.linear_velocity, false, _kick(_last_n, _last_dv, 0.8) if _last_dv > 0.0 else Vector3.ZERO, self)
	# Barre ou barrettes : ni douille ni fils, le boîtier du modèle reste seul.
	var bare: bool = l["bar"] or l.get("multi", false)
	if bare:
		mi.visible = false
	elif st < 2:
		_socket(l)
	if not bare and not l.has("wires"):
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
	for s in mi.get_children():
		if String(s.name).begins_with("lsub__"):
			s.reparent(c, false)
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
		_glass_hit(Vector3.ZERO, 0.0, 1.0)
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
				"door", "leaf":
					m.rotation.y = -s * g
				"slide":
					m.rotation.z = s * g * 0.6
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
			"door", "leaf":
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
			var sw: Vector2 = l.get("sw", Vector2(0.15, 0.1))
			ln.rotation.x = float(l["rx"]) + sw.x * sin(Car.sim_t * 9.0 + float(l["rz"]) * 7.0) * kk
			ln.rotation.z = float(l["rz"]) + sw.y * sin(Car.sim_t * 7.0) * kk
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
	# Roue partie : le moyeu et l'arbre raclent.
	if car.corners:
		for wp: Vector3 in car.corners.scraping():
			if car.is_player:
				Sound.scrape(sp * 0.7)
			if randf() < dt * sp * 2.2:
				Fx.inst.scrape(wp, -lv / sp, sp, true)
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


func _emit(dt: float, t: float) -> void:
	if car.cold:
		return                     # épave éteinte : plus rien n'en sort
	var fx := Fx.inst
	var xf := car.global_transform
	var vel := car.linear_velocity
	var alive := car.alive
	var hp := car.hp
	var td := t - _dead_t
	var fk := 1.0            # au fond du gouffre, le feu et la fumée s'éteignent en FELL_T secondes
	if car.fell_t >= 0.0:
		fk = clampf((car.fell_t + Car.FELL_T - t) / 1.5, 0.0, 1.0)
	var k60 := dt * 60.0     # le jeu web tire au sort une fois par image (60 i/s)
	if car.drowned:          # Alaska, sous la glace : le feu s'éteint
		if _fire_on or _burn_g > 0.0:
			paint.set_shader_parameter("glow", 0.0)
		_fire_on = false
		_burn_g = 0.0
		return

	# Petites flammes sous le capot, et en HQ des braises qui s'envolent.
	_fire_on = (hp < 12.0) if alive else (td < 9.0 and fk > 0.3)
	if _fire_on:
		var fr := (12.0 - hp) / 12.0 * 0.55 if alive else 0.45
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
	var qf := Quality.particles * fk      # réglage Particules, compris dans le débit d'une épave
	var sm := 6.0 * qf * clampf((55.0 - td) / 3.0, 0.0, 1.0) if not alive else ((55.0 - hp) / 55.0 * 14.0 if hp < 55.0 else (4.0 if float(car.zd[0]) > 60.0 else 0.0))
	_s_acc += sm * dt
	var n := 0
	while _s_acc >= 1.0 and n < 6:
		n += 1
		_s_acc -= 1.0
		var steam := alive and hp >= 55.0
		var dk := 0.07 if not alive else (0.85 if steam else lerpf(0.7, 0.12, (55.0 - hp) / 55.0))
		fx.smoke.emit(xf * (_eng + Vector3(randf_range(-0.3, 0.3), 0.0, randf_range(-0.3, 0.3))),
			Vector3(vel.x * 0.3 + randf_range(-0.3, 0.3), randf_range(1.0, 2.2), vel.z * 0.3 + randf_range(-0.3, 0.3)),
			randf_range(1.6, 2.8), 0.5, 2.4, Color(dk, dk, dk * 0.96, 0.35 if steam else 0.6), -0.35, not alive)

	# Feu moteur : moteur presque mort, gros choc de face, ou épave (45 s).
	if (not alive and td < 45.0) or (alive and (hp < 10.0 or t < _ef_t)):
		_soot = minf(1.0, _soot + dt * (0.06 if alive else 0.1))
		_f_acc += (((10.0 - hp) * 1.05 + 2.5 if hp < 10.0 else 9.0) if alive else 14.0 * qf) * dt
		n = 0
		while _f_acc >= 1.0 and n < 6:
			n += 1
			_f_acc -= 1.0
			fx.fire.emit(xf * (_eng + Vector3(randf_range(-0.5, 0.5), -0.1, randf_range(-0.4, 0.4))),
				Vector3(randf_range(-0.3, 0.3), randf_range(1.5, 3.0), randf_range(-0.3, 0.3)),
				randf_range(0.35, 0.7), 0.65, -0.45, Color(1.0, 0.42 + randf() * 0.25, 0.1, 0.9), -2.0, not alive)
	else:
		_f_acc = 0.0

	# L'épave brûle tout entière pendant 52 s, puis s'éteint (plus de flammes en HQ).
	_burn_g = 0.0
	if not alive and _dead_t >= 0.0:
		if td < 52.0:
			var sp := clampf((td - 0.3) / 3.2, 0.0, 1.0)
			var fd := (1.0 - (td - 40.0) / 12.0 if td > 40.0 else 1.0) * fk
			var cl := smoothstep(6.0, 16.0, td)     # passé l'embrasement, le feu se calme
			var hc := car.hc
			var big := 1.25 if _t["cat"] == "truck" else 1.0
			_fb_acc += (52.0 if _hq else 42.0) * qf * sp * fd * (1.0 - 0.4 * cl) * dt
			n = 0
			while _fb_acc >= 1.0 and n < 12:
				n += 1
				_fb_acc -= 1.0
				var p := _burn_pts[randi() % _burn_pts.size()]
				var k := randf_range(0.35, 0.92)
				var lp := Vector3(p.x * k, hc + (p.y - hc) * k + 0.12, p.z * k * minf(1.0, 0.25 + sp))
				fx.fire.emit(xf * lp + Vector3(randf_range(-0.25, 0.25), 0.0, randf_range(-0.25, 0.25)),
					Vector3(randf_range(-0.45, 0.45), randf_range(2.0, 4.2), randf_range(-0.45, 0.45)),
					randf_range(0.55, 1.05), randf_range(0.9, 1.6) * big, -0.55, Color(1.0, 0.34 + randf() * 0.32, 0.07, 0.95), -2.4, true)
			_sb_acc += (9.0 if _hq else 8.0) * qf * maxf(sp, 0.3) * ((fd * 0.6 + 0.4) if td > 40.0 else 1.0) * (1.0 - 0.25 * cl) * dt
			n = 0
			var wind := fx.wind() * 0.6
			while _sb_acc >= 1.0 and n < 4:
				n += 1
				_sb_acc -= 1.0
				fx.smoke.emit(xf * Vector3(randf_range(-0.4, 0.4), _top + 0.3, randf_range(-0.8, 0.8)),
					Vector3(randf_range(-0.4, 0.4) + wind, randf_range(2.4, 3.6), randf_range(-0.4, 0.4)),
					randf_range(2.6, 3.8), randf_range(1.1, 1.6), 3.4, Color(0.05, 0.045, 0.04, 0.78), -0.5, true)
			if _hq and randf() < dt * 6.0 * sp * fd:
				fx.spark.emit(xf * Vector3(randf_range(-0.5, 0.5), car.hc + 0.4, randf_range(-1.0, 1.0)),
					Vector3(randf_range(-1.0, 1.0), randf_range(3.0, 6.0), randf_range(-1.0, 1.0)),
					randf_range(1.0, 2.2), randf_range(0.04, 0.07), 0.0, Color(1.0, 0.55, 0.15, 1.0), -0.4)
			var e := sp * fd * (0.55 + 0.25 * sin(t * 17.0 + _seed) + 0.2 * sin(t * 29.0))
			paint.set_shader_parameter("glow", e * 0.2)
			var bu := minf(1.0, td / (4.0 if car.fell_t >= 0.0 else 7.0))
			paint.set_shader_parameter("burn", bu)
			glass_set("burn", bu)
			for m: ShaderMaterial in _pmats.values():
				m.set_shader_parameter("burn", bu * 0.85)
			for trim in _moving_trim:
				trim.set_shader_parameter("burn", bu * 0.85)
			_burn_g = sp * fd
		elif td < 53.0:
			paint.set_shader_parameter("glow", 0.0)
		elif td > 55.0:
			paint.set_shader_parameter("glow", 0.0)
			car.cool()
		if car.fell_t >= 0.0 and t - car.fell_t > Car.FELL_T:
			_burn_g = 0.0
			paint.set_shader_parameter("glow", 0.0)
			car.cool()
