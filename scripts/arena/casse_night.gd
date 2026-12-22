class_name CasseNight
extends Node3D
## Casse auto de nuit, variante « après la pluie » (Arena.after_rain) : un atelier est resté éclairé.
## - Hangar ouvert sur la piste, à la place de 26 m de tribune est (ArenaDecor ouvre la tribune) : dalle de
##   béton taché, murs de tôle mouillée, auvent qui goutte, tubes, baladeuse, bureau avec une lampe allumée
##   derrière sa vitre, servante à outils laissée ouverte, carrosserie à moitié démontée, fûts, établi.
## - Lumières, chacune avec sa fonction : projecteur ambré (découpe la zone du hangar sur la piste), lune
##   (Weather : détache les silhouettes), lumière d'atelier (intérieur), rebond chaud au sol devant la
##   baie, phares des voitures (Weather). Pas de halo sur toute la carte.
## - Mouvements discrets et désynchronisés : gouttes de l'auvent et leurs ronds dans l'eau, baladeuse qui
##   se balance, un tube qui hoquette. Rien d'autre ne bouge.
## - Matières : shaders/casse_wet.gdshader (tôle mouillée, rouille mate, béton taché) et tôle de toit du jeu.
## Tout est visuel : aucune collision, aucun changement de tracé, d'adhérence, de dégâts ni de son.
## Qualité : Low garde la composition, les couleurs et l'humidité avec une lumière d'appoint et 2 gouttes ;
## High ajoute l'ombre du projecteur ; xHigh, 4 gouttes avec leurs ronds animés.

## Demi-largeur de la baie (m) : la tribune est ouverte sur 2 × HZ le long de la ligne droite est.
const HZ := 13.0
const WET := preload("res://shaders/casse_wet.gdshader")

var decor: ArenaDecor
var fx := 0.0                   # plan de la façade (début des gradins)
var bx := 0.0                   # fond du hangar
var gy := 1.43                  # dessus de la dalle
var _tube_mat: StandardMaterial3D
var _tube_t := 4.0
var _swing: Node3D
var _drips: Array = []
var _t := 0.0
## Hasard propre à la variante : ne consomme pas celui du jeu (les voitures restent les mêmes avec ou sans elle).
var _rng := RandomNumberGenerator.new()


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	name = "CasseNuit"
	_rng.seed = 20261221
	fx = decor.AX + decor.D0
	bx = decor.AX + decor.DB + 0.5


## Matière « casse_wet » : mode 0 tôle mouillée, 1 rouille mate, 2 béton taché.
static func wet_mat(hex: int, mode: int, rough: float, metal := 0.0, vcol := false, var_amt := 0.35) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = WET
	m.set_shader_parameter("albedo", Color.hex((hex << 8) | 0xff))
	m.set_shader_parameter("mode", mode)
	m.set_shader_parameter("rough", rough)
	m.set_shader_parameter("metal", metal)
	m.set_shader_parameter("vcol", vcol)
	m.set_shader_parameter("var_amt", var_amt)
	return m


## Épaves empilées : couleur de chaque instance (peinture passée), rouille mate par-dessus.
static func stack_mat() -> ShaderMaterial:
	return wet_mat(0xffffff, 1, 0.93, 0.0, true, 0.45)


## Tôle ondulée du toit du jeu, mouillée : lisse par endroits, jamais un miroir.
static func cladding_mat(hex := 0x3e3b37) -> StandardMaterial3D:
	var m := ArenaDecor.std()
	m.albedo_texture = preload("res://assets/textures/roof_a.jpg")
	m.albedo_color = Color.hex((hex << 8) | 0xff)
	m.normal_enabled = true
	m.normal_texture = preload("res://assets/textures/roof_n.jpg")
	m.normal_scale = 1.6
	m.roughness = 0.42
	m.metallic = 0.32
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3(0.3, 0.3, 0.3)
	return m


func _ready() -> void:
	_build_shell()
	_build_interior()
	_build_exterior()
	_build_lights()
	set_process(true)


# ---------------------------------------------------------------- construction

func _bx(pos: Vector3, size: Vector3, m: Material, rot := Basis(), shadow := true) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.transform = Transform3D(rot, pos)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


func _cy(pos: Vector3, r: float, h: float, m: Material, rot := Basis(), seg := 10) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = r
	mesh.bottom_radius = r
	mesh.height = h
	mesh.radial_segments = seg
	mesh.rings = 1
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.transform = Transform3D(rot, pos)
	add_child(mi)
	return mi


func _emit(hex: int, energy: float) -> StandardMaterial3D:
	var m := ArenaDecor.emissive_mat(hex, energy)
	m.albedo_color = Color.hex((hex << 8) | 0xff)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## Dalle, murs, toit, façade et auvent.
func _build_shell() -> void:
	var h := 9.0                                     # hauteur sous le toit côté façade
	var depth := bx - fx
	var concrete := wet_mat(0x6c6a66, 2, 0.8)
	var dark := wet_mat(0x7a756e, 2, 0.85)
	var tole := cladding_mat()
	# Dalle de béton taché, de la barrière au fond.
	_bx(Vector3((decor.AX + 0.72 + bx) * 0.5, gy - 0.4, 0.0), Vector3(bx - decor.AX - 0.72, 0.8, HZ * 2.0), concrete, Basis(), false)
	# Murs latéraux (tôle) et fond (béton).
	for s in [-1.0, 1.0]:
		_bx(Vector3(fx + depth * 0.5, gy + h * 0.5, s * (HZ + 0.2)), Vector3(depth, h, 0.4), tole)
	_bx(Vector3(bx - 0.2, gy + h * 0.5 + 0.6, 0.0), Vector3(0.4, h + 1.2, HZ * 2.0 + 0.8), dark)
	# Toit en pente douce vers le fond (tôle), avec une rive.
	var slope := atan2(1.4, depth)
	_bx(Vector3(fx + depth * 0.5, gy + h + 0.7, 0.0), Vector3(depth / cos(slope) + 0.6, 0.22, HZ * 2.0 + 1.0), tole, Basis(Vector3.BACK, -slope))
	# Façade : linteau plein au-dessus de la baie, deux piliers de béton.
	_bx(Vector3(fx + 0.2, gy + 6.9, 0.0), Vector3(0.5, 4.2, HZ * 2.0 + 0.8), tole)
	for s in [-1.0, 1.0]:
		_bx(Vector3(fx + 0.2, gy + 2.5, s * (HZ - 0.9)), Vector3(0.7, 5.0, 1.8), concrete)
	# Poutre de rive et tambour du rideau métallique remonté.
	_bx(Vector3(fx - 0.15, gy + 4.85, 0.0), Vector3(0.35, 0.3, HZ * 2.0 - 3.0), wet_mat(0x3a3836, 0, 0.5, 0.6))
	_cy(Vector3(fx - 0.45, gy + 4.55, 0.0), 0.28, HZ * 2.0 - 3.4, wet_mat(0x55504b, 1, 0.8), Basis(Vector3.RIGHT, PI * 0.5), 12)
	# Auvent incliné au-dessus de la bande de béton : l'eau y goutte encore.
	var aw := cladding_mat(0x4a4640)
	_bx(Vector3(fx - 1.4, gy + 4.05, 0.0), Vector3(2.9, 0.1, HZ * 2.0 - 2.0), aw, Basis(Vector3.BACK, 0.13))
	_bx(Vector3(fx - 2.8, gy + 3.78, 0.0), Vector3(0.1, 0.22, HZ * 2.0 - 2.0), wet_mat(0x4a4540, 1, 0.85), Basis(), false)   # gouttière


func _build_interior() -> void:
	var paint_teal := wet_mat(0x2e5a60, 0, 0.42, 0.35)
	var primer := wet_mat(0x8d8f86, 0, 0.5, 0.3, false, 0.45)
	var oxide := wet_mat(0x7c3a22, 1, 0.9)
	var steel := wet_mat(0x30343a, 0, 0.4, 0.6)
	var wood := wet_mat(0x5a4630, 1, 0.8, 0.0, false, 0.5)
	var black := wet_mat(0x121314, 0, 0.6, 0.0)
	# --- Servante à outils laissée ouverte (tiroir sorti, couvercle relevé), près de la baie, à gauche.
	var sx := fx + 4.6
	var sz := -8.6
	var yaw := Basis(Vector3.UP, 0.32)
	_bx(Vector3(sx, gy + 0.55, sz), Vector3(1.0, 1.1, 0.62), paint_teal, yaw)
	for k in 4:      # joints de tiroirs
		_bx(Vector3(sx, gy + 0.2 + k * 0.24, sz) + yaw * Vector3(-0.5, 0.0, 0.0), Vector3(0.02, 0.03, 0.56), black, yaw, false)
	_bx(Vector3(sx, gy + 0.62, sz) + yaw * Vector3(-0.78, 0.0, 0.0), Vector3(0.62, 0.16, 0.54), steel, yaw)    # tiroir sorti
	_bx(Vector3(sx, gy + 0.72, sz) + yaw * Vector3(-0.78, 0.0, 0.1), Vector3(0.4, 0.04, 0.05), wet_mat(0xb0b3b6, 0, 0.3, 0.9), yaw, false)   # clé plate
	_bx(Vector3(sx, gy + 0.73, sz) + yaw * Vector3(-0.84, 0.0, -0.12), Vector3(0.18, 0.06, 0.14), black, yaw, false)   # boîte de douilles
	_bx(Vector3(sx, gy + 1.5, sz) + yaw * Vector3(0.28, 0.0, 0.0), Vector3(0.05, 0.86, 0.6), paint_teal, yaw * Basis(Vector3.BACK, -0.55))    # couvercle relevé
	_cy(Vector3(sx + 0.1, gy + 1.22, sz + 0.1), 0.07, 0.2, wet_mat(0xa03a24, 0, 0.45, 0.4), Basis(), 8)      # burette d'huile
	# --- Carrosserie à moitié démontée sur chandelles : sans capot, sans portes, sans roues.
	var cx := fx + 9.8
	var cz := 3.2
	var cr := Basis(Vector3.UP, 0.5)
	_bx(Vector3(cx, gy + 0.78, cz), Vector3(1.8, 0.5, 4.3), primer, cr)                             # caisse
	_bx(Vector3(cx, gy + 1.28, cz) + cr * Vector3(0.0, 0.0, -0.45), Vector3(1.56, 0.5, 2.1), primer, cr)   # habitacle
	_bx(Vector3(cx, gy + 1.55, cz) + cr * Vector3(0.0, 0.0, -0.45), Vector3(1.4, 0.06, 1.9), oxide, cr)   # pavillon décapé
	_bx(Vector3(cx, gy + 1.08, cz) + cr * Vector3(0.0, 0.0, 1.55), Vector3(1.5, 0.24, 1.1), black, cr)   # compartiment moteur vide
	for ax in [-0.7, 0.7]:
		for az in [-1.4, 1.4]:
			var o := cr * Vector3(ax, 0.0, az)
			_bx(Vector3(cx, gy + 0.25, cz) + o, Vector3(0.3, 0.5, 0.3), steel, cr)                   # chandelle
	# capot et portes appuyés au mur latéral, culasse sur une palette
	_bx(Vector3(fx + 11.0, gy + 0.95, 12.35), Vector3(1.5, 0.06, 1.7), wet_mat(0x8d8f86, 0, 0.45, 0.3, false, 0.5), Basis(Vector3.RIGHT, -0.32))
	_bx(Vector3(fx + 8.6, gy + 0.75, 12.4), Vector3(1.15, 0.06, 1.3), primer, Basis(Vector3.RIGHT, -0.28))
	_bx(Vector3(fx + 14.0, gy + 0.12, 7.4), Vector3(1.2, 0.14, 1.2), wood)                           # palette
	_bx(Vector3(fx + 14.0, gy + 0.55, 7.4), Vector3(0.75, 0.7, 0.85), steel)                         # bloc moteur
	# --- Rayonnages du fond : trois lisses, bidons et pièces posées, gaines au plafond.
	for k in 3:
		_bx(Vector3(bx - 0.6, gy + 2.2 + k * 1.9, 0.0), Vector3(0.4, 0.12, HZ * 2.0 - 3.0), steel)
		for q in 7:
			var qz := -10.5 + q * 3.4 + sin(q * 2.3 + k) * 0.5
			_bx(Vector3(bx - 0.65, gy + 2.45 + k * 1.9, qz), Vector3(0.45, 0.4 + 0.25 * fposmod(sin(q * 5.1 + k), 1.0), 0.7), [oxide, primer, paint_teal, black][(q + k) % 4])
	_bx(Vector3(bx - 0.5, gy + 7.4, 0.0), Vector3(0.3, 0.3, HZ * 2.0 - 1.0), steel)
	# --- Établi, fûts, pneus (fond du hangar).
	_bx(Vector3(bx - 1.1, gy + 0.46, -6.4), Vector3(0.9, 0.08, 3.6), wood)
	for k in 3:
		_bx(Vector3(bx - 1.1, gy + 0.2, -7.9 + k * 1.5), Vector3(0.8, 0.4, 0.12), steel, Basis(), false)
	for k in 3:
		_cy(Vector3(bx - 1.2, gy + 0.46, -11.0 + k * 0.78), 0.3, 0.92, wet_mat([0x6a3a24, 0x2f4a5a, 0x55503a][k], 1, 0.85), Basis(), 12)
	for k in 3:      # pile de pneus
		var tm := TorusMesh.new()
		tm.inner_radius = 0.2
		tm.outer_radius = 0.55
		tm.rings = 14
		tm.ring_segments = 8
		var ti := MeshInstance3D.new()
		ti.mesh = tm
		ti.material_override = wet_mat(0x181716, 0, 0.7)
		ti.position = Vector3(fx + 15.0, gy + 0.2 + k * 0.34, -5.0)
		add_child(ti)
	# --- Bureau du fond, côté droit : une lampe est restée allumée derrière la vitre.
	var ox := bx - 4.4
	var office := wet_mat(0x5b5e5c, 2, 0.8)
	_bx(Vector3(ox + 2.0, gy + 1.5, 8.6), Vector3(4.0, 3.0, 6.0), office)
	var wz := 8.4
	var wy := gy + 1.75
	_bx(Vector3(ox - 0.015, wy, wz), Vector3(0.04, 1.2, 2.2), _emit(0xffb85a, 3.2), Basis(), false)      # vitre allumée
	_bx(Vector3(ox - 0.06, wy, wz), Vector3(0.1, 0.07, 2.4), black, Basis(), false)                       # montants
	_bx(Vector3(ox - 0.06, wy + 0.64, wz), Vector3(0.1, 0.07, 2.4), black, Basis(), false)
	_bx(Vector3(ox - 0.06, wy - 0.64, wz), Vector3(0.1, 0.07, 2.4), black, Basis(), false)
	for k in [-1.15, 0.0, 1.15]:
		_bx(Vector3(ox - 0.06, wy, wz + k), Vector3(0.1, 1.3, 0.07), black, Basis(), false)
	_bx(Vector3(ox - 0.2, wy - 0.42, wz - 0.35), Vector3(0.34, 0.05, 0.34), black, Basis(), false)        # pied de lampe
	_bx(Vector3(ox - 0.2, wy - 0.12, wz - 0.35), Vector3(0.05, 0.6, 0.05), black, Basis(Vector3.RIGHT, 0.0), false)   # bras
	_bx(Vector3(ox - 0.26, wy + 0.2, wz - 0.18), Vector3(0.3, 0.14, 0.3), black, Basis(Vector3.UP, 0.5), false)      # abat-jour
	_bx(Vector3(ox - 0.03, gy + 0.9, 5.2), Vector3(0.06, 1.8, 0.95), black)                              # porte du bureau
	# --- Baladeuse suspendue au toit : se balance très légèrement.
	_swing = Node3D.new()
	_swing.position = Vector3(fx + 8.0, gy + 9.4, -4.5)
	add_child(_swing)
	var cab := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.012
	cm.bottom_radius = 0.012
	cm.height = 2.4
	cab.mesh = cm
	cab.material_override = black
	cab.position = Vector3(0.0, -1.2, 0.0)
	_swing.add_child(cab)
	var bulb := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.1
	sm.height = 0.2
	bulb.mesh = sm
	bulb.material_override = _emit(0xffcf8a, 5.0)
	bulb.position = Vector3(0.0, -2.5, 0.0)
	_swing.add_child(bulb)
	var cage := MeshInstance3D.new()
	var cgm := CylinderMesh.new()
	cgm.top_radius = 0.16
	cgm.bottom_radius = 0.16
	cgm.height = 0.3
	cgm.radial_segments = 6
	cgm.rings = 1
	cage.mesh = cgm
	var cgmat := wet_mat(0x222222, 0, 0.6, 0.6)
	cage.material_override = cgmat
	cage.position = Vector3(0.0, -2.5, 0.0)
	cage.transparency = 0.7
	_swing.add_child(cage)
	if Quality.level() >= 1:               # Low : la cage reste émissive, sans lumière dynamique en plus
		var bl := OmniLight3D.new()
		bl.light_color = Color.hex(0xffb25eff)
		bl.light_energy = 1.1
		bl.omni_range = 9.0
		bl.omni_attenuation = 1.2
		bl.position = Vector3(0.0, -2.5, 0.0)
		bl.shadow_enabled = false
		_swing.add_child(bl)
	# --- Tubes du plafond (un seul hoquette de temps en temps).
	_tube_mat = _emit(0xffd9a0, 3.0)
	for ux in [4.5, 9.5, 14.5]:
		for tz in [-7.0, 7.0]:
			var tube := _bx(Vector3(fx + ux, gy + 8.35, tz), Vector3(0.1, 0.07, 2.4), _tube_mat, Basis(), false)
			tube.name = "Tube"


## Projecteur sur potence, éclairage de la dalle devant la baie.
func _build_exterior() -> void:
	var steel := wet_mat(0x2a2c30, 0, 0.45, 0.6)
	# Potence au linteau, tête orientée vers la piste.
	var head := Vector3(fx - 0.9, gy + 8.3, 8.5)
	_bx(Vector3(fx + 0.1, gy + 8.0, 8.5), Vector3(0.8, 0.12, 0.12), steel)
	_bx(Vector3(fx - 0.5, gy + 8.15, 8.5), Vector3(0.1, 0.7, 0.1), steel, Basis(Vector3.BACK, -0.6))
	var lamp := _bx(head, Vector3(0.7, 0.4, 0.55), steel, Basis(Vector3.UP, 0.0) * Basis(Vector3.BACK, -0.45))
	lamp.name = "Projecteur"
	_bx(head + Vector3(-0.22, -0.1, 0.0), Vector3(0.05, 0.3, 0.45), _emit(0xffb460, 6.0), Basis(Vector3.BACK, -0.45), false)


func _build_lights() -> void:
	# Projecteur ambré : cône net qui découpe la zone du hangar sur la piste (High : avec ombres).
	var sp := SpotLight3D.new()
	sp.name = "ProjecteurAmbre"
	sp.light_color = Color.hex(0xffa648ff)
	sp.light_energy = 24.0
	sp.spot_range = 70.0
	sp.spot_attenuation = 0.8
	sp.spot_angle = 27.0
	sp.spot_angle_attenuation = 2.2
	sp.shadow_enabled = Quality.hq()
	if sp.shadow_enabled and Quality.compat():
		sp.light_energy *= Weather.COMPAT_SHADOW_SUN
	sp.shadow_bias = 0.06
	sp.light_specular = 1.0
	add_child(sp)
	sp.look_at_from_position(Vector3(fx - 1.2, gy + 8.4, 8.5), Vector3(decor.AX - 17.0, 0.0, 3.0), Vector3.UP)
	# Lumière d'atelier : l'intérieur du hangar, chaude et un peu verte (tubes), sans déborder sur toute la piste.
	# Low : une seule source d'atelier (somme des deux), même teinte ; les deux dès Standard.
	var shop: Array = [[Vector3(fx + 6.0, gy + 6.0, -3.0), 11.0, 26.0], [Vector3(fx + 13.5, gy + 5.8, 6.0), 8.0, 22.0]]
	if Quality.level() < 1:
		shop = [[Vector3(fx + 9.0, gy + 6.0, 0.5), 17.0, 28.0]]
	for cfg: Array in shop:
		var o := OmniLight3D.new()
		o.light_color = Color.hex(0xffc47aff)
		o.light_energy = cfg[1]
		o.omni_range = cfg[2]
		o.omni_attenuation = 1.3
		o.shadow_enabled = false
		o.position = cfg[0]
		add_child(o)
	# Lumière réfléchie : le sol mouillé devant la baie renvoie un peu de chaud, sans halo ni cône.
	# Low : le reflet au sol vient du shader du terrain (paramètre spill), sans lumière dynamique.
	var rb := OmniLight3D.new()
	rb.name = "ReboundSol"
	rb.light_color = Color.hex(0xff9a40ff)
	rb.light_energy = 1.4
	rb.omni_range = 15.0
	rb.omni_attenuation = 1.6
	rb.shadow_enabled = false
	rb.position = Vector3(decor.AX - 3.5, 1.1, 0.0)
	if Quality.level() >= 1:
		add_child(rb)
	else:
		rb.free()
	# Gouttes de l'auvent : un point toutes les quelques secondes, jamais en phase.
	var n_drips := 4 if Quality.xq() else 2
	var dm := _emit(0xdfe9ff, 1.0)
	dm.albedo_color = Color(0.85, 0.92, 1.0, 0.7)
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for i in n_drips:
		var q := QuadMesh.new()
		q.size = Vector2(0.025, 0.2)
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.material_override = dm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
		var z := -9.0 + i * (18.0 / maxi(1, n_drips - 1)) + sin(i * 2.7) * 1.3
		_drips.append({"mi": mi, "x": fx - 2.8, "z": z, "t": _rng.randf() * 3.0, "period": 1.9 + 0.8 * i + 0.37 * sin(i * 4.1)})


func _process(dt: float) -> void:
	_t += dt
	if _swing:
		_swing.rotation.z = sin(_t * 0.85) * 0.055
		_swing.rotation.x = sin(_t * 0.61 + 1.3) * 0.035
	# Un tube du plafond hoquette : coupé 0,12 s toutes les 6 à 14 s.
	_tube_t -= dt
	if _tube_t < 0.0:
		_tube_mat.emission_energy_multiplier = 0.4
		if _tube_t < -0.12:
			_tube_mat.emission_energy_multiplier = 3.0
			_tube_t = _rng.randf_range(6.0, 14.0)
	var y0 := gy + 3.7
	for d: Dictionary in _drips:
		d["t"] = float(d["t"]) + dt
		var t: float = d["t"]
		var mi: MeshInstance3D = d["mi"]
		var fall := 0.42
		if t < fall:
			mi.visible = true
			var yy := lerpf(y0, gy + 0.05, (t / fall) * (t / fall))
			mi.global_position = Vector3(d["x"], yy, d["z"])
			var cam := get_viewport().get_camera_3d()
			if cam:
				mi.look_at(Vector3(cam.global_position.x, yy, cam.global_position.z), Vector3.UP)
		else:
			mi.visible = false
		if t > float(d["period"]):
			d["t"] = 0.0
