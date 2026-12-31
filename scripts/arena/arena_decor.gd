class_name ArenaDecor
extends Node3D
## Décor autour de l'arène, repris du jeu web (« arena dressing » dans reference/web/index.html) :
## tribunes en gradins avec bandeau publicitaire, toit, poteaux, public animé (MultiMesh),
## pancartes, drapeaux, projecteurs, grands panneaux, pneus empilés, puis les alentours :
## route, parkings pleins de voitures, ville / banlieue / village, arbres et forêt (Clairière).
## Dôme : murs, plafond, rampes de lampes et écran géant. Skatepark : toit translucide.
##
## Tout est généré au lancement, avec un tirage aléatoire fixe pour chaque arène.
## Le public est en MultiMesh (une seule commande de dessin pour des milliers de spectateurs).
## Béton et peintures : matériau « grime » du jeu web (shaders/grime.gdshaderinc).
## HQ (Matériaux High / xHigh) : drapeaux, dirigeable, sapins bruités qui se balancent, cheminées,
## flashs et confettis du public (pyrotechnie : scripts/fx/pyro.gd).

const Structures := preload("res://scripts/arena/structures.gd")
const NC := 16              # points par quart de virage dans les anneaux des tribunes
var D0 := 3.2               # distance entre le bord de l'arène et le pied des gradins (m)
var TD := 1.4               # profondeur d'un gradin (m)
const AW := 1.3             # largeur d'un escalier entre deux blocs de sièges (m)
const VW := 2.6             # largeur d'un vomitoire (bouche d'accès au milieu des gradins)

var arena: Arena
var d: ArenaData
var kind := 0
var rng := RandomNumberGenerator.new()
## Tirage séparé pour les réglages Public / Décors (étape 7) : le placement reste le même.
var qrng := RandomNumberGenerator.new()
var k_crowd := 1.0
var k_decor := 1.0

# Dimensions des tribunes (calculées comme dans le jeu web)
var AX := 75.0
var AZ := 50.0
var AR := 21.0
var BANK := 2.6
var AS := 1.0
var NT := 13
var TR := 0.8
var TR2 := 0.8             # contremarche des rangs du haut, à partir du rang KS (Dôme : plus raide)
var KS := 13
var H0 := 4.3
var DB := 21.4
var HB := 13.9
var RB := 18.5
var RF := 19.6
var RD := -10.2
## Niveau du sol autour de l'arène : plus bas au Skatepark pour ne pas recouvrir les cuvettes.
var OY := 0.0

var _rings := {}
## Zones occupées au sol (parkings, maisons) : [x, z, demi-largeur x, demi-largeur z].
var _occ: Array = []
var hq := false
## Casse auto, une nuit après la pluie (CasseNight) : tribune ouverte sur le hangar, terrasses
## de carcasses à la place du public, drapeaux et dirigeable supprimés.
var cn := false
## Parking : la zone d'activités (rangées, clôture, portail, hangars, éclairage public), null ailleurs.
var zone: ParkingZone
## Ferveur du public (HYPE du jeu web) : 0 à 1, retombe de 0,3 par seconde.
var hype := 0.0
## Têtes d'un spectateur sur 23 (flashs d'appareils photo, confettis).
var crowd_points := PackedVector3Array()
var pyro: Pyro
## Menu du garage affiché (pas de ola ni de flashs, comme le jeu web).
var in_garage := false
var _crowd_mats: Array[ShaderMaterial] = []
## Matériaux animés par le temps du public (t) et par le vent (wind).
var _time_mats: Array[ShaderMaterial] = []
var _wind_mats: Array[ShaderMaterial] = []
var _ut := 0.0
var _main: Main
## Têtes des projecteurs (pour les vraies lumières de nuit, weather.gd).
var flood_points: Array[Vector3] = []
var _glow_mat: ShaderMaterial
## Copie du halo dessinée avant les collines (weather.gd, HQ hors Dôme), et les 4 halos.
var _glow_far: ShaderMaterial
var _halos: Array[MeshInstance3D] = []
var _lamp_mats: Array[StandardMaterial3D] = []
var _sign_mat: StandardMaterial3D
var _fascia_mat: StandardMaterial3D
var _ads_mat: StandardMaterial3D
var _town_mats: Array[StandardMaterial3D] = []
var _blimp: Node3D
var city_decor: CityDecor       # quartier de l'arène City (null ailleurs)
var skate: SkateDecor           # festival du Skatepark (null ailleurs)
var mais: MaisDecor             # Champ de maïs : campagne, ferme, mare, feuilles
var cote: CoteDecor             # Pacific Fury : océan, falaises, cap, dunes, camp de course
var alaska: AlaskaDecor         # Alaska : vallée, montagnes, glacier, forêt, refuge, aurores
var bois: BoisDecor             # Une promenade dans les bois : futaie, falaises, rivière, cascade, pont, refuge
var volcan: VolcanDecor         # Le réveil du volcan : volcan, lave, falaises, tunnel, poste de contrôle
var _blimp_mat: StandardMaterial3D
## Pièces du toit qui s'effacent en vue aérienne : [matériau, opacité propre, nuanceur opaque].
var _roof: Array = []
var _roof_a := 1.0
var _roof_wait := 0      # images où le toit reste entier : photo de la sonde de reflets (roof_hold)
## Pièces qui reçoivent les reflets (envMap du jeu web) : toit et voitures garées.
var _reflect: Array[VisualInstance3D] = []
## Signes du public tenus par 1,5 % des spectateurs (HQ) : [position de la tête, nx, nz].
var _cfl: Array = []
## Stade, Stade XL, Clairière, Dôme : rangs continus de sièges et de spectateurs (Tribune), null ailleurs.
var trib: Tribune
## Forêt de la Clairière (Arbres), null ailleurs.
var arbres: Arbres
## Escaliers des gradins : [indice du segment d'anneau, fraction sur ce segment, avec vomitoire].
var _aisles: Array = []
## Premier rang d'un vomitoire : palier devant la porte, les deux rangs suivants sont sous le bloc.
var VT0 := 4
## Pièces en boîte des gradins (marches, nez de marche, vomitoires, poteaux) : [transformation, couleur].
var _det: Array = []


func _init(p_arena: Arena) -> void:
	arena = p_arena
	d = arena.data
	kind = arena.kind
	name = "Decor"
	rng.seed = 1234 + kind
	qrng.seed = 99 + kind
	k_crowd = Quality.amount("cr")
	k_decor = Quality.amount("dc")
	hq = Quality.hq()
	cn = arena.after_rain
	if not is_stadium() and kind != Arena.DOME:      # le Dôme a les mêmes rangs : ses images restent d'une partie à l'autre
		Tribune.cache.clear()
	AX = d.half_x
	AZ = d.half_z
	AR = d.corner_r
	BANK = d.bank
	AS = 1.6 if kind == Arena.STADE_XL else 1.0
	NT = 21 if AS > 1.0 else 15 if kind == Arena.DOME else 13      # Dôme : deux rangées de plus
	TR = 0.95 if kind == Arena.DOME else 0.8
	H0 = BANK + 1.7
	if kind == Arena.CITY or kind == Arena.SKATEPARK or kind == Arena.COTE or kind == Arena.ALASKA or kind == Arena.BOIS or kind == Arena.VOLCAN:
		# Pas de tribunes : les immeubles bordent la chaussée (CityDecor), sur 13 m de profondeur ; au Skatepark,
		# le quartier et le public sur ses plateformes sont dans SkateDecor ; en Alaska, la vallée est dans AlaskaDecor.
		D0 = 13.0
		TD = 1.1
		NT = 0
		TR = 0.0
		H0 = 0.0
	elif kind == Arena.MAIS or kind == Arena.PARKING:
		# Pas de tribunes : le public est debout dans l'herbe (Champ de maïs) ou sur le trottoir du parking,
		# derrière la barrière.
		D0 = 1.2
		TD = 1.1
		NT = 4
		TR = 0.0
		H0 = 0.15 if kind == Arena.PARKING else 0.02
	DB = D0 + NT * TD
	# Dôme : la moitié haute des gradins (au-dessus des vomitoires) monte 1,3 fois plus raide.
	VT0 = NT / 2 - 2
	KS = VT0 + 3 if kind == Arena.DOME else NT
	TR2 = TR * 1.3 if kind == Arena.DOME else TR
	HB = row_h(NT - 1)
	RB = HB + 4.6
	RF = RB + 1.1
	RD = -10.2
	OY = 0.0


## Stade, Stade XL ou Clairière : tribunes, enrobé, muret et mâts refaits (TB du jeu web).
func is_stadium() -> bool:
	return kind in Tribune.KINDS


func _ready() -> void:
	var field := kind == Arena.MAIS
	var pk := kind == Arena.PARKING             # zone d'activités : ni tribunes, ni toit (ParkingZone)
	var city := kind == Arena.CITY or pk     # ni toit, ni drapeaux, ni panneaux, ni pneus
	if kind == Arena.CITY:
		# Quartier bâti : ni gradins, ni public, ni projecteurs de stade.
		city_decor = CityDecor.new(self)
		add_child(city_decor)
		_build_outskirts()
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	if kind == Arena.SKATEPARK:
		# Festival en pleine ville : ni enceinte de stade, ni toit ; tout est dans SkateDecor.
		skate = SkateDecor.new(self)
		add_child(skate)
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	if kind == Arena.COTE:
		# Baie sauvage : ni enceinte, ni tribunes ; l'océan, les falaises, le camp et l'arche sont dans CoteDecor.
		cote = CoteDecor.new(self)
		add_child(cote)
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	if kind == Arena.ALASKA:
		# Vallée glaciaire : ni gradins, ni toit, ni public ; montagnes, glacier, forêt, refuge et aurores sont
		# dans AlaskaDecor.
		alaska = AlaskaDecor.new(self)
		add_child(alaska)
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	if kind == Arena.BOIS:
		# Forêt primitive : ni gradins, ni toit, ni public ; tout est dans BoisDecor.
		bois = BoisDecor.new(self)
		add_child(bois)
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	if kind == Arena.VOLCAN:
		# Ancienne carrière au pied du volcan : ni gradins, ni toit ; tout est dans VolcanDecor.
		volcan = VolcanDecor.new(self)
		add_child(volcan)
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	if field:
		# Plein champ : ni gradins, ni maisons, ni sapins ; la campagne et la ferme sont dans MaisDecor.
		mais = MaisDecor.new(self)
		add_child(mais)
		_build_crowd()
		_build_lights()
		pyro = Pyro.new(self)
		add_child(pyro)
		return
	Structures.relief = kind != Arena.DOME
	_build_stands()
	if not pk:
		_build_roof()
	if kind == Arena.DOME:
		_build_dome()
	if kind == Arena.STADE:
		_build_screen()
	if cn:
		_build_terraces()
	else:
		_build_crowd()
	if hq and not city and not cn:
		_build_flags()
	_build_lights()
	if not city:
		_build_signs()
		_build_tires()
	if kind == Arena.CLAIRIERE:
		_build_tower()
	if pk:
		zone = ParkingZone.new(self)
		add_child(zone)
	elif kind != Arena.DOME:      # Dôme : la salle seule, rien dehors (ni sol, ni route, ni parkings, ni ville)
		_build_outskirts()
	if not pk and kind != Arena.CLAIRIERE and kind != Arena.DOME:
		_build_trees()      # Parking : pas de sapins, la zone d'activités et ses hangars (ParkingZone)
	if kind == Arena.CLAIRIERE:
		_build_forest()
	if hq and kind != Arena.DOME and not cn and not pk:
		_build_blimp()
	if kind == Arena.DOME:
		# « Pleins feux » : la rampe de projecteurs est sous le toit ; la charpente, l'écran et les
		# lampes (tout ce qui commence à plus de 8 m) ne projettent donc pas d'ombre sur le sable.
		for n: Node in find_children("*", "GeometryInstance3D", true, false):
			var gi := n as GeometryInstance3D
			if (gi.global_transform * gi.get_aabb()).position.y > 8.0:
				gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pyro = Pyro.new(self)
	add_child(pyro)
	if cn:
		add_child(CasseNight.new(self))


## Le public s'enflamme (cheer du jeu web) : élimination, victoire, gros choc. Les petits chocs
## (moins de 0,69 : main.gd plafonne les chocs entre voitures à 0,7) ne le font pas réagir.
func cheer(amount: float) -> void:
	if amount >= 0.69:
		hype = maxf(hype, minf(1.0, amount))


func _process(dt: float) -> void:
	if dt <= 0.0:
		return
	if _main == null:
		_main = arena.get_parent() as Main
	var garage := _main != null and _main.state == Main.State.MENU and _main.menu != null and _main.menu.shows_car()
	in_garage = garage
	_ut += dt
	hype = maxf(0.0, hype - dt * 0.3)
	# Saut du public (uJ) et ola automatique toutes les 34 s, de 21 à 33 s (jamais au garage).
	var jump := 0.035 + hype * 0.32 if hq else 0.02 + hype * 0.2
	var oc := fmod(_ut, 34.0)
	var wave := 0.0 if garage else clampf(minf(oc - 21.0, 33.0 - oc), 0.0, 1.0)
	for m in _crowd_mats:
		m.set_shader_parameter("jump", jump)
		m.set_shader_parameter("wave", wave)
	for m in _time_mats:
		m.set_shader_parameter("t", _ut)
	# Aube de la Clairière : rayons et brume s'effacent quand le ciel se couvre (HQ).
	if hq and not _dawn_mats.is_empty() and _main != null and _main.weather != null:
		for m in _dawn_mats:
			m.set_shader_parameter("k", 1.0 - _main.weather.c)
	# Vent des drapeaux et des arbres (uWd = 0,3 + nuages x 0,5 + pluie x 0,4).
	if hq and not _wind_mats.is_empty() and _main != null and _main.weather != null:
		var wd := 0.3 + _main.weather.c * 0.5 + _main.weather.r * 0.4
		for m in _wind_mats:
			m.set_shader_parameter("wind", wd)
	# Bandeau publicitaire qui défile (HQ).
	if hq and _ads_mat:
		_ads_mat.uv1_offset.x = fmod(_ads_mat.uv1_offset.x + dt * 0.025, 1.0)
	# Dirigeable : tour du stade à 58 m, léger roulis.
	if _blimp:
		var st := _ut if (_main == null or _main.state == Main.State.MENU) else Car.sim_t
		var a := st * 0.025 + 1.0
		_blimp.position = Vector3(cos(a) * (AX + 60.0), 58.0, sin(a) * (AZ + 55.0))
		_blimp.rotation = Vector3(0.0, -a, sin(st * 0.3) * 0.03)
	_roof_fade(dt, garage)
	_halo_order()
	# Toit et voitures garées ont un envMap dans le jeu web : ils reçoivent les reflets de la sonde
	# (calque 1), alors que Reflections.tag range tout le décor sur le calque 4 (sans reflets).
	for n in _reflect:
		if n.layers != 1:
			n.layers = 1


## Nuit (étape 7) : lampes, panneaux, bandeau du toit, dirigeable et fenêtres des alentours
## allumés, halos des projecteurs plus grands (setTod du jeu web).
func set_night(on: bool) -> void:
	if skate:      # une seule lumière, réglée par SkateDecor
		return
	if cote or volcan:
		return                 # Pacific Fury : toujours de jour ; volcan : toujours au crépuscule (Weather.SOLE)
	if bois:
		return                 # l'heure glisse : réglée à chaque image par Weather (_wood_step)
	if zone:
		zone.set_night(on)
		# Mâts d'éclairage du parking : éteints le jour (sans halo), sodium ambré la nuit, halo modeste.
		for m in _lamp_mats:
			m.emission_energy_multiplier = 3.5 if on else 0.15
		for sp in _halos:
			sp.visible = on
		for g in [_glow_mat, _glow_far]:
			if g:
				g.set_shader_parameter("size", 12.0)
				g.set_shader_parameter("night", 1.0 if on else 0.0)
		return
	# Clairière à l'aube : projecteurs éteints (pas de halo), rayons et brume dans la forêt.
	var dawn := (kind == Arena.CLAIRIERE or kind == Arena.MAIS) and not on     # et soir d'orage du Champ de maïs
	if cn and on:
		# Le stade est éteint, seul l'atelier est resté allumé (CasseNight) : mâts en silhouette sur la braise du
		# couchant, toit à peine bordé de lumière, panneaux presque noirs.
		for m in _lamp_mats:
			m.emission_energy_multiplier = 0.12
		if _sign_mat:
			_sign_mat.emission_energy_multiplier = 0.06
		if _fascia_mat:
			_fascia_mat.emission_energy_multiplier = 0.18
		for sp in _halos:
			sp.visible = false
		for m in _town_mats:
			m.emission_energy_multiplier = 1.1
		return
	var tb := is_stadium()          # de jour les feux sont éteints : l'optique se lit par ses reflets
	for m in _lamp_mats:
		m.emission_energy_multiplier = 4.0 if on else (0.12 if tb else 0.3 if dawn else 2.0)
	for sp in _halos:
		sp.visible = not dawn and (on or not tb)
	for nd in _dawn_nodes:
		nd.visible = not on
	if _sign_mat:
		_sign_mat.emission_energy_multiplier = 0.95 if on else 0.35
	if _fascia_mat:
		_fascia_mat.emission_energy_multiplier = 3.0 if on else 0.12 if tb else 1.8
	if _blimp_mat:
		_blimp_mat.emission_energy_multiplier = 0.9 if on else 0.05
	for m in _town_mats:
		m.emission_energy_multiplier = 1.1 if on else 0.0
	for g in [_glow_mat, _glow_far]:
		if g:
			g.set_shader_parameter("size", 26.0 if on else 13.0)
			g.set_shader_parameter("night", 1.0 if on else 0.0)


## Matériaux des halos, qui recalculent le ciel derrière eux : Weather leur donne les photos du ciel.
func sky_materials() -> Array[ShaderMaterial]:
	var r: Array[ShaderMaterial] = []
	for g in [_glow_mat, _glow_far]:
		if g:
			r.append(g)
	if mais:
		r.append_array(mais.sky_materials())
	if cote:
		r.append_array(cote.sky_materials())
	if bois:
		r.append_array(bois.sky_materials())
	return r


## Halos plus loin que le centre des collines (0, 30, 0) : dans le jeu web, les objets transparents
## sont triés du plus loin au plus proche, donc les collines (opaques sur leur relief) sont dessinées
## après ces halos et les effacent, sauf devant les immeubles. On les fait passer avant les collines
## (priorité −100 de backdrop.gd), les autres restent triés avec le reste.
func _halo_order() -> void:
	if _glow_far == null:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var c := cam.global_position
	var dh := c.distance_squared_to(Vector3(0.0, 30.0, 0.0))
	for sp in _halos:
		var m := _glow_far if c.distance_squared_to(sp.global_position) > dh else _glow_mat
		if sp.material_override != m:
			sp.material_override = m


## Toit : s'efface à 8 % en vue aérienne (roofFade du jeu web), en 1/7 s environ. Dôme : aussi sous la
## caméra des menus, posée au-dessus de lui ; effacé, il laisse voir la salle.
func _roof_fade(dt: float, garage: bool) -> void:
	if _roof_wait > 0:
		_roof_wait -= 1
		return
	var menu := kind == Arena.DOME and _main != null and _main.state == Main.State.MENU
	# Dôme en rendu Mobile ou Forward+ : le mélange se fait avant la courbe de l'image ; à 8 %, le dessus du toit en
	# pleine lumière et ses lampes restaient bien visibles d'en haut (rayures, dalles blanches), et encore un peu à 1,5 %.
	# Il s'y efface donc tout à fait.
	var low := 0.0 if kind == Arena.DOME and not Quality.compat() else 0.08
	var tgt := low if ((Quality.far or menu) and not garage) else 1.0
	if _roof_a == tgt:
		return
	_roof_a += (tgt - _roof_a) * minf(1.0, dt * 7.0)
	if absf(_roof_a - tgt) < 0.01:
		_roof_a = tgt
	_roof_apply()


## Sonde de reflets (re)créée (Reflections) : le toit redevient entier tout de suite et le reste le temps de sa
## photo, même effacé à l'écran (menu du Dôme, vue aérienne) ; sinon les voitures reflètent une salle sans plafond.
## Jeu web : envCap et cenvShot le remettent entier le temps de la prise (roofSet).
func roof_hold() -> void:
	_roof_wait = 40
	if _roof_a != 1.0:
		_roof_a = 1.0
		_roof_apply()


func _roof_apply() -> void:
	for e in _roof:
		var m: Material = e[0]
		var op: float = e[1]
		var a := _roof_a * op
		if m is StandardMaterial3D:
			var stm := m as StandardMaterial3D
			stm.transparency = e[3] if a > 0.999 else BaseMaterial3D.TRANSPARENCY_ALPHA
			stm.albedo_color.a = a
		elif m is ShaderMaterial:
			var shm := m as ShaderMaterial
			shm.shader = e[2] if a > 0.999 else shm.get_meta("fondu", preload("res://shaders/grime_fade.gdshader"))
			shm.set_shader_parameter("opacity", a)
	if kind == Arena.DOME:
		for sp in _halos:      # les halos des projecteurs partent avec eux
			sp.visible = _roof_a > 0.5


## Skatepark : dans le jeu web, la verrière (transparente, sans écriture de profondeur) et les
## pièces du toit sont toutes triées comme transparentes à la même position (l'origine) ; la
## verrière, créée d'abord, est dessinée avant les poutres, le cadre et le bandeau, qui passent donc
## par-dessus elle même vus d'en haut (poutres brunes nettes sur la verrière). On les dessine de
## même après elle : passe transparente (profondeur écrite, ombres conservées par le pré-passage),
## un peu plus près dans le tri.
func _over_sheet(gi: GeometryInstance3D, m: Material) -> void:
	if kind != Arena.SKATEPARK:
		return
	if m is ShaderMaterial:
		var shm := m as ShaderMaterial
		shm.shader = preload("res://shaders/grime_over_ns.gdshader") if shm.shader == preload("res://shaders/grime_ns.gdshader") else preload("res://shaders/grime_over.gdshader")
	elif m is BaseMaterial3D:
		var bm := m as BaseMaterial3D
		bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
		bm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS
	gi.sorting_offset = 4.0


func _roof_add(m: Material, op := 1.0) -> void:
	var tr := (m as BaseMaterial3D).transparency if m is BaseMaterial3D else BaseMaterial3D.TRANSPARENCY_DISABLED
	_roof.append([m, op, (m as ShaderMaterial).shader if m is ShaderMaterial else null, tr])


# ---------------------------------------------------------------- outils

## Anneau décalé de d mètres vers l'extérieur du bord de l'arène (rectangle aux coins arrondis) :
## liste de [x, z, nx, nz, abscisse curviligne].
func ring(off: float) -> Array:
	if _rings.has(off):
		return _rings[off]
	var R := maxf(3.0, AR + off)
	var cx := maxf(0.0, AX + off - R)
	var cz := maxf(0.0, AZ + off - R)
	var out: Array = []
	var s := 0.0
	var px := 0.0
	var pz := 0.0
	for qd in 4:
		var sx := 1.0 if (qd == 0 or qd == 3) else -1.0
		var sz := 1.0 if qd < 2 else -1.0
		for i in NC + 1:
			var a := (qd + float(i) / NC) * PI * 0.5
			var nx := cos(a)
			var nz := sin(a)
			var x := sx * cx + nx * R
			var z := sz * cz + nz * R
			if not out.is_empty():
				s += Vector2(x - px, z - pz).length()
			px = x
			pz = z
			out.append([x, z, nx, nz, s])
	if cn:
		# Variante nocturne : deux points de plus sur la ligne droite est, aux bords de la baie du hangar,
		# pour pouvoir ouvrir la tribune sur 26 m (mêmes points sur tous les anneaux).
		for zz: float in [-CasseNight.HZ, CasseNight.HZ]:
			s += Vector2(cx + R - px, zz - pz).length()
			px = cx + R
			pz = zz
			out.append([px, pz, 1.0, 0.0, s])
	var f: Array = out[0]
	s += Vector2(f[0] - px, f[1] - pz).length()
	out.append([f[0], f[1], f[2], f[3], s])
	_rings[off] = out
	return out


## Point de l'anneau à l'abscisse s : [x, z, nx, nz]. j = indice de départ de la recherche
## (tableau d'un élément, mis à jour pour parcourir l'anneau dans l'ordre).
static func ring_at(r: Array, s: float, j: Array) -> Array:
	var k: int = j[0]
	while k < r.size() - 2 and float(r[k + 1][4]) < s:
		k += 1
	j[0] = k
	var A: Array = r[k]
	var B: Array = r[k + 1]
	var den := float(B[4]) - float(A[4])
	var f := clampf((s - float(A[4])) / den, 0.0, 1.0) if den > 0.0 else 0.0
	return [lerpf(A[0], B[0], f), lerpf(A[1], B[1], f), lerpf(A[2], B[2], f), lerpf(A[3], B[3], f)]


## Vrai pour un point de la tribune est que la baie du hangar remplace (Casse auto).
func _hcut(x: float, z: float) -> bool:
	return cn and x > 1.0 and absf(z) <= CasseNight.HZ + 0.01


## Dans la Clairière, il n'y a des tribunes que du côté sud (la forêt est au nord).
func _north_cut(nz: float) -> bool:
	return kind == Arena.CLAIRIERE and nz > 0.01


## Balaye des profils [[d0, y0], [d1, y1]] tout autour de l'arène (gradins, murs, toit).
## u_ref : u pris sur ce seul anneau (les rangs inclinés n'ont pas la même longueur, l'image partait en biais), v
## multiplié par v_m. cotes : béton à coulures ; u pris sur l'anneau du premier point de chaque segment, UV2 =
## distance sous le haut et au pied.
func sweep(segs: Array, mat: Material, u_scale: float, cast := false, u_ref := NAN, v_m := 1.0, cotes := false) -> MeshInstance3D:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	var base := 0
	for seg in segs:
		var a: Array = seg[0]
		var b: Array = seg[1]
		var ra := ring(a[0])
		var rb := ring(b[0])
		var n := ra.size()
		var rua: Array = ra if cotes or is_nan(u_ref) else ring(u_ref)
		var rub: Array = ra if cotes else rb if is_nan(u_ref) else rua
		for i in n:
			verts.append(Vector3(ra[i][0], a[1], ra[i][1]))
			uvs.append(Vector2(float(rua[i][4]) / u_scale, 0.0))
		for i in n:
			verts.append(Vector3(rb[i][0], b[1], rb[i][1]))
			uvs.append(Vector2(float(rub[i][4]) / u_scale, v_m))
		if cotes:
			var debout: bool = is_equal_approx(a[0], b[0])
			var haut := maxf(a[1], b[1])
			var pied := minf(a[1], b[1])
			var loin := maxf(a[0], b[0])
			for q: Array in [a, b]:
				for i in n:
					uv2.append(Vector2(haut - q[1] if debout else -1.0, q[1] - pied if debout else loin - q[0]))
		for i in n - 1:
			if _north_cut(ra[i][3]) or _north_cut(ra[i + 1][3]):
				continue
			# Gradins, murs et rambardes : ouverts sur la baie du hangar ; le toit reste (hauteurs > RB - 3).
			if cn and maxf(a[1], b[1]) < RB - 3.0 and _hcut(ra[i][0], ra[i][1]) and _hcut(ra[i + 1][0], ra[i + 1][1]):
				continue
			var p := base + i
			var w := p + n
			idx.append_array([p, w, p + 1, p + 1, w, w + 1])
		base += 2 * n
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in verts.size():
		st.set_uv(uvs[i])
		if cotes:
			st.set_uv2(uv2[i])
		st.add_vertex(verts[i])
	for i in idx:
		st.add_index(i)
	st.generate_normals()
	# Tangentes pour la carte de normales (tôle du toit) : sans elles, Godot prend une tangente
	# fixe et les ondulations s'éclairent en rayures sombres et claires selon le côté du stade.
	if mat is BaseMaterial3D and (mat as BaseMaterial3D).normal_enabled:
		st.generate_tangents()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	# Double face : en rendu Compatibility, la tôle ouverte du toit ne portait sinon aucune ombre (elle en porte une sur le web).
	var on := GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED if is_stadium() else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	mi.cast_shadow = on if cast else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


## Matériau standard du décor : diffusion de Lambert, comme MeshStandardMaterial de three.js
## (Godot prend Burley par défaut).
static func std() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
	return m


static func mat(hex: int, rough := 0.85, metal := 0.0, double := true) -> StandardMaterial3D:
	var m := std()
	m.albedo_color = Color.hex((hex << 8) | 0xff)
	m.roughness = rough
	m.metallic = metal
	if double:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## Matériau « grime » du jeu web : couleur sRGB, rugosité, fréquence f et force a du bruit,
## part cc du béton triplanaire (0 = bruit seul). double = deux faces ; vcol = couleur de sommet ;
## recv = reçoit les ombres (receiveShadow du jeu web ; sans, toujours à deux faces).
static func grime(hex: int, rough: float, f: float, a: float, cc := 1.0, double := true, vcol := false, recv := true) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	if not recv:
		m.shader = preload("res://shaders/grime_ns.gdshader")
	else:
		m.shader = preload("res://shaders/grime.gdshader") if double else preload("res://shaders/grime_front.gdshader")
	m.set_shader_parameter("albedo", Color.hex((hex << 8) | 0xff))
	m.set_shader_parameter("roughness", rough)
	m.set_shader_parameter("nf", f)
	m.set_shader_parameter("na", a)
	m.set_shader_parameter("cc", cc)
	m.set_shader_parameter("vcol", vcol)
	if cc > 0.0:
		m.set_shader_parameter("con_tex", concrete_tex())
	return m


## SM() du jeu web : béton peint à deux faces (le 3e argument est la fréquence du bruit).
## recv = false : la pièce ne reçoit pas d'ombre (pas de receiveShadow dans le jeu web).
static func sm(hex: int, rough: float, f := 0.7, recv := true) -> ShaderMaterial:
	return grime(hex, rough, f, 0.28, 1.0, true, false, recv)


## Matériau qui ne reçoit pas d'ombre (objet sans receiveShadow dans le jeu web).
static func no_recv(m: StandardMaterial3D) -> StandardMaterial3D:
	m.disable_receive_shadows = true
	return m


## Texture de béton (2K avec le réglage Textures 4K, comme le jeu web).
static func concrete_tex() -> Texture2D:
	return load("res://assets/textures/concrete%s.jpg" % ("2k" if Quality.value("tx") >= 3 else ""))


static func emissive_mat(hex: int, energy: float) -> StandardMaterial3D:
	var m := mat(0xffffff, 0.5)
	m.emission_enabled = true
	m.emission = Color.hex((hex << 8) | 0xff)
	m.emission_energy_multiplier = energy
	return m


func _multimesh(mesh: Mesh, m: Material, n: int, colors := false, custom := false, shadows := false) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = colors
	mm.use_custom_data = custom
	mm.mesh = mesh
	mm.instance_count = n
	var mmi := MultiMeshInstance3D.new()
	# Décor immobile : pas d'interpolation physique. Avec elle, les données lues pour le rendu
	# pouvaient rester non initialisées : boîte englobante NaN, MultiMesh jamais dessiné (forêt,
	# sapins et drapeaux de la Clairière invisibles).
	mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mmi.multimesh = mm
	mmi.material_override = m
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)
	return mm


## Ramène un MultiMesh au nombre d'instances réellement posées (les instances jamais posées
## restent à l'origine et agrandissent inutilement sa boîte englobante).
static func _fit(mm: MultiMesh, k: int) -> void:
	if k >= mm.instance_count:
		return
	var stride := 12 + (4 if mm.use_colors else 0) + (4 if mm.use_custom_data else 0)
	var buf := mm.buffer
	if buf.size() < k * stride:
		# Serveur de rendu factice (--headless) : il ne garde pas les données.
		mm.visible_instance_count = k
		return
	buf = buf.slice(0, k * stride)
	mm.instance_count = k
	if k > 0:
		mm.buffer = buf


static func srgb(hex: int) -> Color:
	return Color.hex((hex << 8) | 0xff).srgb_to_linear()


func _pick(a: Array) -> Variant:
	return a[rng.randi() % a.size()]


func _occupied(x: float, z: float, margin: float) -> bool:
	for r in _occ:
		if absf(x - r[0]) < r[2] + margin and absf(z - r[1]) < r[3] + margin:
			return true
	return false


# ---------------------------------------------------------------- tribunes

func _build_stands() -> void:
	# Bande de béton derrière la barrière, mur avant, bandeau publicitaire.
	if kind == Arena.PARKING:
		# Parking : trottoir de béton derrière la barrière, bordure haute côté rangées ; le public y est debout.
		sweep([[[0.75, H0], [DB + 0.5, H0]], [[DB + 0.5, H0], [DB + 0.5, 0.0]]], grime(0x77736b, 0.92, 0.9, 0.35, 1.0), 4.0)
		return
	var tb := is_stadium()
	var use := Structures.actif() and (tb or kind == Arena.DOME)    # béton à coulures, bouches en béton coulé
	_mur([[[0.75, BANK + 0.015], [D0, BANK + 0.015]]], 0x4d473f, 0.95, use)
	_mur([[[D0, 0.0], [D0, BANK]]], 0x7a756b if tb else 0x5a544c, 0.9, use)
	var ads := std()
	ads.albedo_texture = preload("res://assets/textures/ads.png")
	ads.cull_mode = BaseMaterial3D.CULL_DISABLED
	ads.roughness = 0.7
	ads.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	# Le haut de l'image (v = 0 dans Godot) va en haut du bandeau : texte droit et lisible depuis l'arène.
	ads.uv1_scale = Vector3(1.0, -1.0, 1.0)
	_ads_mat = ads
	sweep([[[D0, BANK], [D0, H0]]], ads, (H0 - BANK) * 16.0)
	# Gradins : marches (assises) et contremarches.
	var tr: Array = []
	var rs: Array = []
	for t in NT:
		var dd := D0 + t * TD
		var h := row_h(t)
		tr.append([[dd, h], [dd + TD, h]])
		if t < NT - 1:
			rs.append([[dd + TD, h], [dd + TD, row_h(t + 1)]])
	_mur(tr, 0x6f6b63 if tb else 0x323845, 0.85, use, true)
	_mur(rs, 0x3c3935 if cn else 0x625e57 if tb else 0x5e5852, 0.9, use, true)    # Casse auto : contremarches moins claires, il fait nuit
	if kind == Arena.CITY:
		return
	# Mur du fond.
	_mur([[[DB, HB], [DB, HB + 1.3]], [[DB, HB + 1.3], [DB + 0.5, HB + 1.3]], [[DB + 0.5, HB + 1.3], [DB + 0.5, OY]]],
		0x7d786e if tb else 0x4b4038, 0.9, use, true)
	if kind == Arena.CLAIRIERE:
		# Flancs des tribunes, là où elles s'arrêtent.
		var cap := sm(0x7d786e, 0.9)
		for s in [-1.0, 1.0]:
			var ln := DB + 0.5 - 0.75
			var bm := BoxMesh.new()
			bm.size = Vector3(ln, HB + 1.3, 0.5)
			var mi := MeshInstance3D.new()
			mi.mesh = bm
			mi.material_override = cap
			mi.position = Vector3(s * (AR + 0.75 + ln * 0.5), (HB + 1.3) * 0.5, -0.25)
			add_child(mi)
	if tb or kind == Arena.DOME:
		trib = Tribune.new(self)
		add_child(trib)
	else:
		_aisle_init()
		_build_stairs()
		_build_rail()
		if not cn:
			_build_seats()
	var dm := BoxMesh.new()
	var det := _multimesh(dm, Structures.beton(0, 0.92, true) if use else grime(0xffffff, 0.85, 0.7, 0.2, 0.6, false, true), _det.size(), true, false, true)
	for i in _det.size():
		det.set_instance_transform(i, _det[i][0])
		det.set_instance_color(i, _det[i][1])
	_det.clear()


## Béton des gradins : uni (sm), ou coulé avec coulures et pied sali (use).
func _mur(segs: Array, hex: int, rough: float, use: bool, cast := false) -> void:
	if use:
		sweep(segs, Structures.beton(hex, rough), 4.0, cast, NAN, 1.0, true)
	else:
		sweep(segs, sm(hex, rough), 4.0, cast)


## Escaliers : un tous les 14 m environ au fond des gradins, entre deux poteaux du toit.
## Un sur deux a un vomitoire.
func _aisle_init() -> void:
	var r := ring(DB + 0.25)
	var tot: float = r[r.size() - 1][4]
	var n := int(tot / 14.0)
	var i := 0
	for k in n:
		var s := (k + 0.5) * tot / n
		while i < r.size() - 2 and float(r[i + 1][4]) < s:
			i += 1
		var den := float(r[i + 1][4]) - float(r[i][4])
		var f := clampf((s - float(r[i][4])) / den, 0.0, 1.0) if den > 0.0 else 0.0
		_aisles.append([i, f, k % 2 == 0])


## Point d'un escalier sur un anneau : [x, z, nx, nz] (tous les anneaux ont les mêmes segments).
static func _aisle_pt(r: Array, a: Array) -> Array:
	var A: Array = r[a[0]]
	var B: Array = r[a[0] + 1]
	var f: float = a[1]
	var n := Vector2(lerpf(A[2], B[2], f), lerpf(A[3], B[3], f)).normalized()
	return [lerpf(A[0], B[0], f), lerpf(A[1], B[1], f), n.x, n.y]


## Zones sans siège ni spectateur du rang t sur l'anneau r : [abscisse, demi-largeur], dans l'ordre.
func _aisle_zones(r: Array, t: int) -> Array:
	var out: Array = []
	for a in _aisles:
		var wide: bool = a[2] and t >= VT0 and t <= VT0 + 2
		out.append([lerpf(r[a[0]][4], r[a[0] + 1][4], a[1]), (VW if wide else AW) * 0.5])
	return out


## Vrai si l'abscisse s tombe dans une zone (à pad mètres près). j = indice de départ de la
## recherche (tableau d'un élément), pour parcourir le rang dans l'ordre.
static func _in_aisle(zones: Array, s: float, j: Array, pad: float) -> bool:
	if zones.is_empty():
		return false
	var k: int = j[0]
	while k < zones.size() - 1 and float(zones[k][0]) + float(zones[k][1]) + pad < s:
		k += 1
	j[0] = k
	return absf(s - float(zones[k][0])) < float(zones[k][1]) + pad


## Boîte posée à partir du point p d'un anneau ([x, z, nx, nz]) : dn mètres plus loin de l'arène,
## dt mètres le long du rang, centre à la hauteur y ; sx le long du rang, sy en hauteur, sz en profondeur.
func _box(p: Array, dn: float, y: float, sx: float, sy: float, sz: float, hex: int, dt := 0.0) -> void:
	if _hcut(p[0], p[1]):
		return
	var nrm := Vector3(p[2], 0.0, p[3])
	var tg := Vector3(p[3], 0.0, -float(p[2]))
	var pos := Vector3(p[0], y, p[1]) + nrm * dn + tg * dt
	_det.append([Transform3D(Basis(tg * sx, Vector3.UP * sy, nrm * sz), pos), srgb(hex)])


## Escaliers (une marche intermédiaire par gradin, nez de marche jaunes) et vomitoires
## (bloc de béton, porte sombre, bandeau vert, parapets autour du palier du dessus).
## Hauteur du rang t : contremarches de TR jusqu'au rang KS, de TR2 au-delà.
func row_h(t: int) -> float:
	return row_hf(float(t))


## La même entre deux rangs (t en rangs) : pente des escaliers.
func row_hf(t: float) -> float:
	return H0 + minf(t, KS) * TR + maxf(t - KS, 0.0) * TR2


func _build_stairs() -> void:
	var CON := 0x77726a
	var YEL := 0xcfa91f
	var r := ring(D0)
	for a in _aisles:
		var p := _aisle_pt(r, a)
		var vom: bool = a[2]
		for t in NT:
			if vom and (t == VT0 + 1 or t == VT0 + 2):
				continue
			var dn := t * TD
			var h := row_h(t)
			_box(p, dn + 0.05, h + 0.006, AW, 0.012, 0.1, YEL)
			if t < NT - 1 and not (vom and t == VT0):
				var rz := row_h(t + 1) - h
				_box(p, dn + TD * 0.75, h + rz * 0.25, AW, rz * 0.5, TD * 0.5, CON)
				_box(p, dn + TD * 0.5 + 0.05, h + rz * 0.5 + 0.006, AW, 0.012, 0.1, YEL)
		if vom:
			var dn := (VT0 + 1) * TD
			var h := row_h(VT0)
			var top := h + 3.0 * TR
			_box(p, dn + TD, h + 1.5 * TR, VW, 3.0 * TR, 2.0 * TD, CON)
			_box(p, dn - 0.02, h + 0.975, 1.5, 1.95, 0.08, 0x0c0b0a)
			_box(p, dn - 0.03, h + 2.15, 1.5, 0.2, 0.06, 0x1f7a3a)
			_box(p, dn + 0.08, top + 0.5, VW, 1.0, 0.16, CON)
			for sd in [-1.0, 1.0]:
				_box(p, dn + TD, top + 0.5, 0.16, 1.0, 2.0 * TD, CON, sd * (VW * 0.5 - 0.08))


## Garde-corps du premier rang, au-dessus du bandeau publicitaire : deux lisses et un poteau tous les 2 m.
func _build_rail() -> void:
	var met := mat(0x8d9399, 0.45, 0.2)
	var segs: Array = []
	for y: float in [H0 + 0.5, H0 + 0.98]:
		segs.append([[D0 + 0.06, y], [D0 + 0.06, y + 0.06]])
		segs.append([[D0 + 0.06, y + 0.06], [D0 + 0.12, y + 0.06]])
		segs.append([[D0 + 0.12, y + 0.06], [D0 + 0.12, y]])
	sweep(segs, met, 4.0)
	var r := ring(D0 + 0.09)
	var tot: float = r[r.size() - 1][4]
	var n := int(tot / 2.0)
	var j := [0]
	for k in n:
		_box(ring_at(r, k * tot / n, j), 0.0, H0 + 0.5, 0.06, 1.0, 0.06, 0x8d9399)


## Sièges en plastique (MultiMesh) : un tous les 55 cm sur chaque gradin, sauf dans les escaliers.
## Couleur par bloc (entre deux escaliers) : un bloc sur trois prend la couleur secondaire de l'arène.
func _build_seats() -> void:
	# Les arènes sans sièges (City, Champ de maïs) quittent _build_stands avant cet appel.
	var palettes := {
		Arena.SKATEPARK: [0x1f7f7a, 0xb08a22],
		Arena.DOME: [0x3a3f49, 0xb0540f],
		Arena.CASSE: [0x514b43, 0x80715c],
		Arena.PARKING: [0x414a53, 0x88939c],
	}
	var pal: Array = palettes[kind]
	var c0 := srgb(pal[0])
	var c1 := srgb(pal[1])
	var xf: Array[Transform3D] = []
	var cols: Array[Color] = []
	for t in NT:
		var r := ring(D0 + t * TD + 1.02)
		var h := row_h(t)
		var tot: float = r[r.size() - 1][4]
		var zones := _aisle_zones(r, t)
		var j := [0]
		var jz := [0]
		var n := int(tot / 0.55)
		for k in n:
			var s := k * tot / n
			if _in_aisle(zones, s, jz, 0.3):
				continue
			var p := ring_at(r, s, j)
			var nrm := Vector3(p[2], 0.0, p[3])
			xf.append(Transform3D(Basis(Vector3(p[3], 0.0, -float(p[2])), Vector3.UP, nrm), Vector3(p[0], h, p[1])))
			# Bloc : numéro de la zone suivante (jz), décalé si le siège est après elle.
			var sec: int = jz[0] + (1 if (not zones.is_empty() and s > float(zones[jz[0]][0])) else 0)
			var fade := 0.86 + 0.2 * fposmod(sin(k * 12.9898 + t * 78.233) * 43758.5453, 1.0)
			cols.append((c1 if sec % 3 == 1 else c0) * fade)
	var sm2 := std()
	sm2.vertex_color_use_as_albedo = true
	sm2.cull_mode = BaseMaterial3D.CULL_DISABLED
	sm2.roughness = 0.5
	var mm := _multimesh(_seat_mesh(Quality.level() == 0), sm2, xf.size(), true)
	get_child(get_child_count() - 1).name = "Sieges"
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
		mm.set_instance_color(i, cols[i])


## Siège : assise, rebord avant, dossier en deux pans et pied sombre (x le long du rang, z vers le
## fond des gradins). lite (Matériaux Low) : assise, rebord et dossier plat.
static func _seat_mesh(lite: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var W := 0.22
	var quads: Array = [
		[Vector3(-W, 0.4, -0.17), Vector3(W, 0.4, -0.17), Vector3(W, 0.42, 0.17), Vector3(-W, 0.42, 0.17), Vector3.UP, 1.0],
		[Vector3(-W, 0.34, -0.17), Vector3(W, 0.34, -0.17), Vector3(W, 0.4, -0.17), Vector3(-W, 0.4, -0.17), Vector3.FORWARD, 0.8],
	]
	if lite:
		quads.append([Vector3(-W, 0.42, 0.17), Vector3(W, 0.42, 0.17), Vector3(W, 0.84, 0.23), Vector3(-W, 0.84, 0.23), Vector3.FORWARD, 1.0])
	else:
		quads.append([Vector3(-W, 0.42, 0.17), Vector3(W, 0.42, 0.17), Vector3(W, 0.64, 0.215), Vector3(-W, 0.64, 0.215), Vector3.FORWARD, 0.9])
		quads.append([Vector3(-W, 0.64, 0.215), Vector3(W, 0.64, 0.215), Vector3(W * 0.92, 0.86, 0.23), Vector3(-W * 0.92, 0.86, 0.23), Vector3.FORWARD, 1.0])
		quads.append([Vector3(-0.04, 0.0, 0.06), Vector3(0.04, 0.0, 0.06), Vector3(0.04, 0.4, 0.06), Vector3(-0.04, 0.4, 0.06), Vector3.FORWARD, 0.12])
	for q: Array in quads:
		var v: Array = [q[0], q[1], q[2], q[3]]
		# Face avant dans le sens des aiguilles d'une montre, vue du côté de la normale q[4].
		if ((v[1] - v[0]) as Vector3).cross(v[2] - v[0]).dot(q[4]) > 0.0:
			v.reverse()
		var c := Color(q[5], q[5], q[5])
		for i in [0, 1, 2, 0, 2, 3]:
			st.set_color(c)
			st.add_vertex(v[i])
	st.generate_normals()
	return st.commit()


## Sous-face du toit : bacs acier, pannes et coulures (tools/gen_tribune_tex.py), à peine éclairée par le sol.
func _under_mat() -> StandardMaterial3D:
	var m := std()
	m.albedo_texture = Tribune.tex("stade_toit")
	m.emission_enabled = true
	m.emission_texture = m.albedo_texture
	m.emission_energy_multiplier = 0.06
	m.roughness = 0.8
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func _build_roof() -> void:
	# Toit en porte-à-faux : tôle ondulée, sous-face sombre, bandeau lumineux, poteaux et poutres.
	var roof := std()
	roof.albedo_texture = preload("res://assets/textures/roof_a.jpg")
	roof.normal_enabled = true
	roof.normal_texture = preload("res://assets/textures/roof_n.jpg")
	roof.normal_scale = 1.4
	roof.roughness = 0.48
	roof.metallic = 0.6
	roof.cull_mode = BaseMaterial3D.CULL_DISABLED
	var cast := true
	var op := 1.0
	if kind == Arena.SKATEPARK:
		# Verrière translucide : même tôle texturée, à 42 % d'opacité, sans ombre.
		op = 0.42
		roof.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		roof.albedo_color = Color(1.0, 1.0, 1.0, op)
		cast = false
	var tb := is_stadium()
	# Charpente et tôle usées (Structures) : arènes à gradins ; Casse auto : sous-face, bandeau, poteaux, poutres, mâts.
	var use := Structures.actif() and (tb or kind == Arena.DOME)
	var ch_use := use or (Structures.actif() and kind == Arena.CASSE)
	var rk := _rouille()
	var dessus: Material = roof
	if use:
		var t := Structures.tole(Structures.TOLE, roof.albedo_texture, 0xffffff, roof.roughness, roof.metallic, 0.0, Vector2(1.0, 1.0))
		t.set_shader_parameter("tole_n", roof.normal_texture)
		t.set_shader_parameter("relief", true)
		t.set_shader_parameter("relief_k", roof.normal_scale)
		t.set_shader_parameter("doux", false)
		dessus = t
	_reflect.append(sweep([[[DB + 0.6, RB], [RD, RF]]], dessus, 1.6, cast, DB + 0.6 if use else NAN))
	_roof_add(dessus, op)
	if kind != Arena.SKATEPARK:
		var under: Material
		if ch_use:
			# La sous-face reçoit peu de lumière : un rien de la couleur ; u sur un seul anneau, v en mètres.
			under = Structures.tole(Structures.TOLE, Structures.tex("toit"), 0xffffff if tb else 0x66625c, 0.8, 0.0, 0.11 if tb else 0.02, Vector2(1.0, -1.0))
			sweep([[[DB + 0.6, RB - 0.32], [RD, RF - 0.32]]], under, 4.0, false, DB + 0.6, Vector2(DB + 0.6 - RD, RF - RB).length() / 4.0)
		else:
			under = _under_mat() if tb else sm(0x2e2b28, 0.8, 0.5)
			sweep([[[DB + 0.6, RB - 0.32], [RD, RF - 0.32]]], under, 4.0)
		_roof_add(under)
	var frame: Material = Structures.acier(Structures.ACIER_2F, Vector3.ZERO, 0, 1, 0x56626e if tb else 0x26231f, rk) if ch_use else sm(0x4a5560 if tb else 0x26231f, 0.7)
	var frame_mi := sweep([[[RD, RF - 0.9], [RD, RF + 0.06]], [[RD, RF - 0.9], [RD + 0.5, RF - 0.9]]], frame, 4.0, false, RD if ch_use else NAN)
	_over_sheet(frame_mi, frame)
	_roof_add(frame)
	_fascia_mat = emissive_mat(0xffe0aa, 1.8)
	_over_sheet(sweep([[[RD - 0.03, RF - 1.02], [RD - 0.03, RF - 0.9]]], _fascia_mat, 4.0), _fascia_mat)
	_roof_add(_fascia_mat)

	# Poteaux à l'arrière des gradins et poutres qui tiennent le toit.
	var r := ring(DB + 0.25)
	var tot: float = r[r.size() - 1][4]
	var n := int(tot / 14.0)
	var ch := RB - HB - 1.3
	var col_mesh := BoxMesh.new()
	col_mesh.size = Vector3(0.5, ch, 0.5)
	var beam_mesh := BoxMesh.new()
	beam_mesh.size = Vector3(0.32, 0.5, 1.0)
	# Poteaux et poutres : ombres portées, pas reçues (comme le jeu web).
	var steel := 0x8b9092 if tb else 0x3a3632
	var beam_m: Material = Structures.acier(Structures.ACIER_NS, Vector3(0.16, 0.25, 0.5), 2, 0, steel, rk, true) if ch_use else sm(steel, 0.6, 0.7, false)
	var col_m: Material = Structures.acier(Structures.ACIER_NS, Vector3(0.25, ch * 0.5, 0.25), 1, 0, steel, rk, true) if ch_use else sm(steel, 0.6, 0.7, false)
	var cols := _multimesh(col_mesh, col_m, n, false, false, true)
	var beams := _multimesh(beam_mesh, beam_m, n * 2, false, false, true)
	_over_sheet(get_child(get_child_count() - 1), beam_m)
	_roof_add(beam_m)
	var span := DB + 0.25 - RD - 0.3
	var j := [0]
	var nc := 0
	var nb := 0
	for k in n:
		var p := ring_at(r, k * tot / n, j)
		if _north_cut(p[3]):
			continue
		var x: float = p[0]
		var z: float = p[1]
		cols.set_instance_transform(nc, Transform3D(Basis(), Vector3(x, HB + 1.3 + ch * 0.5, z)))
		nc += 1
		for yy in [[RB - 0.55, RF - 0.55], [HB + 1.6, RF - 0.95]]:
			var A := Vector3(x, yy[0], z)
			var B := Vector3(x - float(p[2]) * span, yy[1], z - float(p[3]) * span)
			var bas := Basis.looking_at(B - A, Vector3.UP).scaled_local(Vector3(1.0, 1.0, A.distance_to(B)))
			beams.set_instance_transform(nb, Transform3D(bas, (A + B) * 0.5))
			nb += 1
	_fit(cols, nc)
	_fit(beams, nb)

	# Rampes de lampes sous le toit (Skatepark et Dôme).
	if kind == Arena.SKATEPARK or kind == Arena.DOME:
		var pts: Array = []
		var ds := [-6.0, -14.0, -22.0, -30.0] if kind == Arena.DOME else [-8.0, -18.0, -28.0]
		for dd: float in ds:
			var rr := ring(dd)
			var tt: float = rr[rr.size() - 1][4]
			var y := RB + (RF - RB) * (DB + 0.6 - dd) / (DB + 0.6 - RD) - 0.75
			var jj := [0]
			var s2 := 0.0
			while s2 < tt:
				var p := ring_at(rr, s2, jj)
				pts.append(Vector3(p[0], y, p[1]))
				s2 += 11.0
		var lm := BoxMesh.new()
		lm.size = Vector3(2.4, 0.22, 0.9)
		var lmat := no_recv(emissive_mat(0xfff0c8, 2.0))
		_lamp_mats.append(lmat)
		if kind == Arena.DOME:
			_roof_add(lmat)      # suspendues au plafond : effacées avec lui (vue aérienne, menu)
		var lamps := _multimesh(lm, lmat, pts.size())
		for i in pts.size():
			var v: Vector3 = pts[i]
			lamps.set_instance_transform(i, Transform3D(Basis(Vector3.UP, atan2(v.x, v.z)), v))


## Drapeaux (HQ) : au bord du toit tous les 26 m (sauf au Dôme), plus ceux que brandit le public
## (1,5 % des spectateurs, trouvés par _build_crowd, appelé avant).
func _build_flags() -> void:
	var rf := ring(RD + 0.6)
	var tf: float = rf[rf.size() - 1][4]
	var nf := 0 if kind == Arena.DOME else int(tf / 26.0)
	var tot := nf + _cfl.size()
	if tot == 0:
		return
	var flag := PlaneMesh.new()
	flag.size = Vector2(1.7, 1.05)
	flag.subdivide_width = 9
	flag.subdivide_depth = 2
	flag.orientation = PlaneMesh.FACE_Z
	flag.center_offset = Vector3(0.85, 0.4, 0.0)
	var fm := ShaderMaterial.new()
	fm.shader = preload("res://shaders/flag.gdshader")
	_time_mats.append(fm)
	_wind_mats.append(fm)
	var flags := _multimesh(flag, fm, tot, true)
	var pole := CylinderMesh.new()
	pole.top_radius = 0.05
	pole.bottom_radius = 0.05
	pole.height = 2.4
	pole.radial_segments = 6
	pole.rings = 1
	var poles := _multimesh(pole, sm(0x3a3632, 0.6, 0.7, false), tot)
	var FC := [0xff6a13, 0xd8301c, 0xf2c418, 0x2f6fa8, 0xf3ead8, 0x15703d]
	var jf := [0]
	var k2 := 0
	for k in nf:
		var p := ring_at(rf, k * tf / nf, jf)
		if _north_cut(p[3]):
			continue
		if qrng.randf() > k_decor:
			continue
		var y := RF + 0.1
		poles.set_instance_transform(k2, Transform3D(Basis(), Vector3(p[0], y + 1.2, p[1])))
		var yaw := atan2(float(p[2]), float(p[3])) + PI * 0.5
		flags.set_instance_transform(k2, Transform3D(Basis(Vector3.UP, yaw), Vector3(p[0], y + 1.3, p[1])))
		flags.set_instance_color(k2, srgb(FC[k2 % FC.size()]))
		k2 += 1
	for c in _cfl:
		var hp: Vector3 = c[0]
		var yaw := atan2(float(c[1]), float(c[2])) + PI * 0.5 + rng.randf_range(-0.5, 0.5)
		var col := srgb(_pick(FC))
		if qrng.randf() > k_decor or c[3]:
			continue
		# Hampe de 2,64 m qui part 0,3 m sous la tête, drapeau 1,25 fois plus grand.
		poles.set_instance_transform(k2, Transform3D(Basis().scaled(Vector3(1.0, 1.1, 1.0)), Vector3(hp.x, hp.y - 0.3 + 1.32, hp.z)))
		flags.set_instance_transform(k2, Transform3D(Basis(Vector3.UP, yaw).scaled_local(Vector3.ONE * 1.25), Vector3(hp.x, hp.y + 1.25, hp.z)))
		flags.set_instance_color(k2, col)
		k2 += 1
	_fit(flags, k2)
	_fit(poles, k2)


## Dirigeable (HQ, pas au Dôme) : enveloppe texturée, nacelle et quatre ailerons orange.
## Il tourne autour du stade à 58 m (voir _process).
func _build_blimp() -> void:
	var g := Node3D.new()
	g.name = "Dirigeable"
	add_child(g)
	_blimp = g
	var bm := std()
	bm.albedo_texture = preload("res://assets/textures/blimp.png")
	bm.emission_enabled = true
	bm.emission_texture = bm.albedo_texture
	bm.emission_energy_multiplier = 0.05
	bm.roughness = 0.5
	bm.metallic = 0.2
	bm.disable_receive_shadows = true
	_blimp_mat = bm
	var body := MeshInstance3D.new()
	body.mesh = _sphere_mesh(28, 16)
	body.material_override = bm
	body.scale = Vector3(4.2, 4.2, 15.0)
	g.add_child(body)
	var gb := BoxMesh.new()
	gb.size = Vector3(1.4, 1.0, 3.4)
	var gd := MeshInstance3D.new()
	gd.mesh = gb
	gd.material_override = sm(0x2b2a28, 0.6, 0.7, false)
	gd.position = Vector3(0.0, -4.4, 1.0)
	gd.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.add_child(gd)
	var fb := BoxMesh.new()
	fb.size = Vector3(0.15, 3.0, 3.0)
	var fmat := sm(0xff6a13, 0.6, 0.7, false)
	for a in [0.0, PI * 0.5, PI, -PI * 0.5]:
		var fn := MeshInstance3D.new()
		fn.mesh = fb
		fn.material_override = fmat
		fn.position = Vector3(sin(a) * 3.0, cos(a) * 3.0, -12.5)
		fn.rotation.z = -a
		fn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.add_child(fn)


## Sphère de rayon 1 avec les coordonnées de texture de SphereGeometry (three.js) :
## u fait le tour de l'axe Y, v va du pôle haut (0) au pôle bas (1).
static func _sphere_mesh(ws: int, hs: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in hs + 1:
		var v := float(y) / hs
		for x in ws + 1:
			var u := float(x) / ws
			var p := Vector3(-cos(u * TAU) * sin(v * PI), cos(v * PI), sin(u * TAU) * sin(v * PI))
			st.set_normal(p.normalized())
			st.set_uv(Vector2(u, v))
			st.add_vertex(p)
	for y in hs:
		for x in ws:
			var a := y * (ws + 1) + x + 1
			var b := y * (ws + 1) + x
			var c := (y + 1) * (ws + 1) + x
			var d := (y + 1) * (ws + 1) + x + 1
			# (a, b, d) et (b, c, d) dans three.js ; ordre inverse pour Godot.
			if y != 0:
				st.add_index(a)
				st.add_index(d)
				st.add_index(b)
			if y != hs - 1:
				st.add_index(b)
				st.add_index(d)
				st.add_index(c)
	return st.commit()


## Rouille assombrie sous les toits sombres (Dôme, Casse auto).
func _rouille() -> float:
	return 0.35 if kind == Arena.DOME else 0.45 if kind == Arena.CASSE else 1.0


## Repère du Stade : écran géant (12 x 6,75 m) sur deux pylônes d'acier derrière la tribune nord,
## au-dessus du toit, tourné vers le terrain. Visible de toute l'arène.
func _build_screen() -> void:
	var z := -(AZ + DB + 3.2)
	var steel: Material = Structures.acier(Structures.ACIER_NS, Vector3(0.35, 11.0, 0.35), 1, 0, 0x55595e, 1.0) if Structures.actif() else sm(0x4a4c50, 0.6, 0.6, false)
	var lm := BoxMesh.new()
	lm.size = Vector3(0.7, 22.0, 0.7)
	for sx in [-3.5, 3.5]:
		var leg := MeshInstance3D.new()
		leg.mesh = lm
		leg.material_override = steel
		leg.position = Vector3(sx, 11.0, z - 0.6)
		add_child(leg)
	var bm := BoxMesh.new()
	bm.size = Vector3(12.6, 7.3, 0.9)
	var back := MeshInstance3D.new()
	back.mesh = bm
	back.material_override = sm(0x1d1e21, 0.5, 0.6, false)
	back.position = Vector3(0.0, 23.4, z - 0.2)
	add_child(back)
	var jm := std()
	jm.albedo_texture = preload("res://assets/textures/jumbo_stade.png")
	jm.emission_enabled = true
	jm.emission_texture = jm.albedo_texture
	jm.emission_energy_multiplier = 0.9
	jm.roughness = 0.5
	jm.disable_receive_shadows = true
	var q := QuadMesh.new()
	q.size = Vector2(12.0, 6.75)
	var sc := MeshInstance3D.new()
	sc.mesh = q
	sc.material_override = jm
	sc.position = Vector3(0.0, 23.4, z + 0.26)
	sc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sc)


func _build_dome() -> void:
	# Murs jusqu'au plafond, plafond quadrillé et écran géant. Rien dehors : la salle ne se voit que de l'intérieur.
	sweep([[[DB + 0.5, HB + 1.3], [DB + 0.6, HB + 7.4]]], sm(0x2c2a28, 0.9), 4.0, true)
	var W := 2.0 * (AX + DB + 1.5)
	var D := 2.0 * (AZ + DB + 1.5)
	var pm := PlaneMesh.new()
	pm.size = Vector2(W, D)
	pm.flip_faces = true
	var cm := std()
	cm.albedo_texture = preload("res://assets/textures/dome_ceil.png")
	cm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	cm.uv1_scale = Vector3(W / 12.0, D / 12.0, 1.0)
	cm.roughness = 0.85
	cm.metallic = 0.3
	cm.cull_mode = BaseMaterial3D.CULL_DISABLED
	cm.disable_receive_shadows = true
	var plafond: Material = cm
	if Structures.actif():
		plafond = Structures.tole(Structures.TOLE_NS, Structures.tex("toit"), 0xc4c6ca, 0.85, 0.3, 0.0, Vector2(W / 4.0, -D / 4.0))
	_roof_add(plafond)
	var ceil := MeshInstance3D.new()
	ceil.mesh = pm
	ceil.material_override = plafond
	ceil.position.y = HB + 7.5
	ceil.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ceil)
	var nt := int(W / 9.0)
	var tm := BoxMesh.new()
	tm.size = Vector3(0.5, 1.1, D)
	var trm: Material = Structures.acier(Structures.ACIER_NS, Vector3(0.25, 0.55, D * 0.5), 2, 0, 0x4a4c50, _rouille(), true) if Structures.actif() else sm(0x4a4c50, 0.6, 0.6, false)
	_roof_add(trm)
	var truss := _multimesh(tm, trm, nt)
	for k in nt:
		truss.set_instance_transform(k, Transform3D(Basis(), Vector3(-W * 0.5 + (k + 0.5) * W / nt, HB + 6.85, 0.0)))
	# Écran géant suspendu au centre par quatre câbles.
	var jm := std()
	jm.albedo_texture = preload("res://assets/textures/jumbo.png")
	jm.emission_enabled = true
	jm.emission_texture = jm.albedo_texture
	jm.emission_energy_multiplier = 0.9
	jm.roughness = 0.5
	jm.disable_receive_shadows = true
	var g := Node3D.new()
	g.position = Vector3(0.0, HB + 0.6, 0.0)
	add_child(g)
	for i in 4:
		var q := QuadMesh.new()
		q.size = Vector2(10.0, 5.6)
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.material_override = jm
		var yaw := i * PI * 0.5
		mi.transform = Transform3D(Basis(Vector3.UP, yaw), Basis(Vector3.UP, yaw) * Vector3(0, 0, 5.0))
		g.add_child(mi)
	var frame := sm(0x1d1e21, 0.5, 0.6, false)
	var cap := BoxMesh.new()
	cap.size = Vector3(9.98, 0.1, 9.98)
	for y in [2.8, -2.8]:
		var mi := MeshInstance3D.new()
		mi.mesh = cap
		mi.material_override = frame
		mi.position.y = y
		g.add_child(mi)
	var low := CylinderMesh.new()
	low.top_radius = 4.0
	low.bottom_radius = 5.0
	low.height = 1.6
	low.radial_segments = 24
	low.rings = 1
	var lw := MeshInstance3D.new()
	lw.mesh = low
	lw.material_override = frame
	lw.position.y = -3.6
	g.add_child(lw)
	# « Pleins feux » : couronne turquoise sous l'écran, le repère du Dôme (accent réservé aux écrans).
	var ring := TorusMesh.new()
	ring.inner_radius = 5.02
	ring.outer_radius = 5.26
	ring.rings = 40
	ring.ring_segments = 6
	var rgm := std()
	rgm.albedo_color = Color.hex(0x0b2a29ff)
	rgm.emission_enabled = true
	rgm.emission = Weather.lin(0x22c7c0)
	rgm.emission_energy_multiplier = 2.2
	var rg := MeshInstance3D.new()
	rg.mesh = ring
	rg.material_override = rgm
	rg.position.y = -4.3
	rg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.add_child(rg)
	var cable := CylinderMesh.new()
	cable.top_radius = 0.06
	cable.bottom_radius = 0.06
	cable.height = 4.5
	cable.radial_segments = 5
	cable.rings = 1
	for c in [[-4.0, -4.0], [4.0, -4.0], [-4.0, 4.0], [4.0, 4.0]]:
		var mi := MeshInstance3D.new()
		mi.mesh = cable
		mi.material_override = frame
		mi.position = Vector3(c[0], 5.0, c[1])
		g.add_child(mi)
	for ch in g.get_children():
		(ch as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# L'écran central et sa couronne s'effacent avec le toit, comme dans le jeu web (ROOF.push(bx2, lw), ROOF.push(rg)) ; les écrans de tribune
	# et les panneaux gardent leurs propres matériaux.
	var jm2 := jm.duplicate() as StandardMaterial3D
	var frame2: Material = frame.duplicate()
	var rgm2 := rgm.duplicate() as StandardMaterial3D
	_roof_add(jm)
	_roof_add(frame)
	_roof_add(rgm)      # la couronne part avec l'écran sous lequel elle pend
	_build_dome_boards(jm2, frame2, rgm2)


## Dôme : un écran géant de tribune par grand côté (13,4 x 6,7 m, dans un caisson qui prend les quatre
## rangées du haut de la travée la plus proche du milieu) et des panneaux publicitaires éclairés
## (10 x 2,5 m, enseignes fictives de ads.png) sur le mur du fond, un par travée droite entre deux
## poteaux du toit. Ni ombre portée ni collision : tout est au-dessus du public.
func _build_dome_boards(screen: StandardMaterial3D, frame: Material, glow: StandardMaterial3D) -> void:
	var r := ring(DB + 0.25)
	var tot: float = r[r.size() - 1][4]
	var n := int(tot / 14.0)
	var j := [0]
	var pts: Array = []
	for k in n:
		pts.append(ring_at(r, k * tot / n, j))
	# Travées droites : milieu de deux poteaux voisins de même normale, [x, z, nx, nz].
	var bays: Array = []
	for k in n:
		var a: Array = pts[k]
		var b: Array = pts[(k + 1) % n]
		if absf(float(a[2]) - float(b[2])) + absf(float(a[3]) - float(b[3])) < 0.001:
			bays.append([(float(a[0]) + float(b[0])) * 0.5, (float(a[1]) + float(b[1])) * 0.5, float(a[2]), float(a[3])])
	# Écran : sur chaque grand côté (normale selon z), la travée la plus proche du milieu.
	var scr := {}
	for i in bays.size():
		var b: Array = bays[i]
		if absf(b[3]) > 0.999:
			var s := signf(b[3])
			if not scr.has(s) or absf(b[0]) < absf(float(bays[scr[s]][0])):
				scr[s] = i
	var d_f := D0 + (NT - 4) * TD
	var y0 := row_h(NT - 4)
	var y1 := RB - 0.3
	var ym := (y0 + y1) * 0.5
	var box := BoxMesh.new()
	box.size = Vector3(13.7, y1 - y0, DB + 0.55 - d_f)
	var qs := QuadMesh.new()
	qs.size = Vector2(13.4, 6.7)
	var ql := QuadMesh.new()
	ql.size = Vector2(13.4, 0.14)
	for i: int in scr.values():
		var b: Array = bays[i]
		var nrm := Vector3(b[2], 0.0, b[3])
		var edge := Vector3(b[0], 0.0, b[1]) - nrm * (DB + 0.25)
		var bas := Basis(Vector3.UP, atan2(-nrm.x, -nrm.z))
		_board(box, frame, Transform3D(bas, edge + nrm * ((d_f - 0.05 + DB + 0.5) * 0.5) + Vector3(0.0, ym, 0.0)))
		_board(qs, screen, Transform3D(bas, edge + nrm * (d_f - 0.09) + Vector3(0.0, ym, 0.0)))
		# Liseré turquoise sous l'écran (accent réservé aux écrans, comme la couronne du cube central).
		_board(ql, glow, Transform3D(bas, edge + nrm * (d_f - 0.09) + Vector3(0.0, ym - 3.65, 0.0)))
	# Panneaux : un seul maillage, une case de ads.png par panneau, à 8 cm devant le mur du fond.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var na := 0
	for i in bays.size():
		if scr.values().has(i):
			continue
		var b: Array = bays[i]
		var nrm := Vector3(b[2], 0.0, b[3])
		var tg := Vector3(-nrm.z, 0.0, nrm.x)     # vers la droite pour qui regarde depuis la piste
		var c := Vector3(b[0], HB + 2.95, b[1]) + nrm * 0.17
		var u := (na % 4) * 0.25
		var q: Array = []
		for e: Array in [[-5.0, 1.25], [5.0, 1.25], [5.0, -1.25], [-5.0, -1.25]]:
			q.append([c + tg * float(e[0]) + Vector3(0.0, e[1], 0.0), Vector2(u + (0.25 if e[0] > 0.0 else 0.0), 0.0 if e[1] > 0.0 else 1.0)])
		for k: int in [0, 1, 2, 0, 2, 3]:
			st.set_normal(-nrm)
			st.set_uv(q[k][1])
			st.add_vertex(q[k][0])
		na += 1
	if na == 0:
		return
	var pm := std()
	pm.albedo_texture = preload("res://assets/textures/ads.png")
	pm.emission_enabled = true
	pm.emission_texture = pm.albedo_texture
	pm.emission_energy_multiplier = 0.25
	pm.roughness = 0.6
	pm.disable_receive_shadows = true
	var pan := MeshInstance3D.new()
	pan.mesh = st.commit()
	pan.material_override = pm
	pan.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pan)


func _board(mesh: Mesh, m: Material, xf: Transform3D) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.transform = xf
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


# ---------------------------------------------------------------- public

## Variante nocturne de la Casse auto : à la place du public, des terrasses de carcasses écrasées (une
## rangée de dalles de ferraille tous les trois gradins), de plus en plus sombres vers le haut : le fond
## de la casse disparaît par couches dans la brume. Low : rouille mate (CasseNight.stack_mat) ; à partir de Standard,
## tôle écaillée (CasseNight.tole_mat), chaque épave dans sa teinte d'origine, plus sombre rang après rang. MultiMesh.
func _build_terraces() -> void:
	var xf: Array[Transform3D] = []
	var cols: Array[Color] = []
	var data: Array[Color] = []     # tôle : données propres de chaque dalle
	var neuf := Quality.level() > 0
	var xr := RandomNumberGenerator.new()      # teinte, graine et usure : les autres tirages ne changent pas
	xr.seed = 5151
	var pal := [0x4a4038, 0x3a3633, 0x504842, 0x2f3338, 0x5a4a3c, 0x3c3a36, 0x463a34, 0x58463a]
	# Rangs garnis de vraies carcasses (les voitures du jeu simplifiées, CasseEpaves.carcasses) ; les autres rangs, et tout en
	# Low, gardent les dalles. Mêmes rangs que le jeu web (CR) : un seul sur téléphone, deux en Standard, tous en High.
	var cars: Array = [] if Quality.level() == 0 else ([1] if Quality._phone() else ([1, 4, 7, 10] if Quality.hq() else [1, 4]))
	var paint := [0xa03a2a, 0x3a6490, 0xa8a8a0, 0x4f7a4a, 0xd0b840, 0xe4decf, 0x8a5230, 0x3a3d44]
	var shapes := CasseEpaves.carcasses() if not cars.is_empty() else ([] as Array[ArrayMesh])
	var per: Array = []     # par modèle : [transformation, couleur] de chaque carcasse
	for _m in shapes.size():
		per.append([])
	var cr := RandomNumberGenerator.new()      # tirages propres aux carcasses : la suite de rng reste celle des dalles
	cr.seed = 5150
	for t: int in [1, 4, 7, 10]:
		var dd := D0 + t * TD + TD * 0.5
		var h := row_h(t)
		var r := ring(dd)
		var tot: float = r[r.size() - 1][4]
		var j := [0]
		var zones := _aisle_zones(r, t)
		var jz := [0]
		var depth := float(t) / (NT - 1)
		var s := rng.randf_range(0.0, 2.0)
		while s < tot:
			var ln := rng.randf_range(4.2, 5.4)
			var here := s + ln * 0.5
			s += ln + rng.randf_range(0.15, 1.2)
			if rng.randf() < 0.16:
				continue
			var p := ring_at(r, here, j)
			if _hcut(p[0], p[1]) or _in_aisle(zones, here, jz, ln * 0.5):
				continue
			var tg := Vector3(p[3], 0.0, -float(p[2]))
			var nrm := Vector3(p[2], 0.0, p[3])
			var n := 1 + int(rng.randf() * 2.99)
			var col := srgb(_pick(pal)) * (1.0 - 0.6 * depth) * 0.5    # loin, plus sombre que la piste : la silhouette s'efface dans la brume
			for k in n:
				var yaw := rng.randf_range(-0.1, 0.1)
				var roll := rng.randf_range(-0.05, 0.05)
				var bs := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, roll)
				var o := Vector3(p[0], h + 0.32 + k * 0.62, p[1]) + tg * rng.randf_range(-0.3, 0.3)
				var fc := Color.BLACK
				var d := Color(0, 0, 0, 0)
				if neuf:
					fc = CasseNight.srgb_vive(xr.randi()).lerp(Color(0.2, 0.18, 0.16), 0.2)
					d = Color(1.0 if k < n - 1 else 0.0, xr.randf(), 0.03 + 0.18 * xr.randf(), (1.0 - 0.45 * depth) * (0.85 + 0.3 * xr.randf()))
				if t in cars and not shapes.is_empty():
					# La caisse est modélisée avant vers +Z : couchée le long du rang, tête-bêche au hasard, tassée à 0,62 m.
					var sg := -1.0 if cr.randf() < 0.5 else 1.0
					var cb := Basis(bs * nrm * -sg, bs * Vector3.UP * 0.78, bs * tg * sg)
					var pc := Color.hex((int(paint[cr.randi() % paint.size()]) << 8) | 0xff).srgb_to_linear().lerp(Color(0.2, 0.18, 0.16), 0.42) * 0.8
					pc *= (1.0 - 0.6 * depth) * rng.randf_range(0.75, 1.15)
					per[cr.randi() % shapes.size()].append([Transform3D(cb, o - Vector3(0.0, 0.28, 0.0)), fc if neuf else pc.clamp(), d])
					continue
				var bt := Basis(bs * tg * 4.3, bs * Vector3.UP * 0.55, bs * nrm * 1.8)
				xf.append(Transform3D(bt, o))
				cols.append((col * rng.randf_range(0.75, 1.15)).clamp())
				var ct := Basis(bs * tg * 2.0, bs * Vector3.UP * 0.4, bs * nrm * 1.55)
				xf.append(Transform3D(ct, o + bs * (tg * -0.35 + Vector3.UP * 0.45)))
				cols.append((col * 0.62).clamp())
				if neuf:      # dalles derrière les vraies carcasses : ternes et sombres, sinon on dirait des briques
					var mc := fc.lerp(Color(0.17, 0.13, 0.11), 0.45)
					cols[-2] = mc
					cols[-1] = mc
					d.a *= 0.55
					data.append(d)
					data.append(d)
	var mat := CasseNight.tole_mat() if neuf else CasseNight.stack_mat()
	if not xf.is_empty():
		var mm := _multimesh(BoxMesh.new(), CasseNight.tole_mat(true) if neuf else mat, xf.size(), true, neuf, false)
		for i in xf.size():
			mm.set_instance_transform(i, xf[i])
			mm.set_instance_color(i, cols[i])
			if neuf:
				mm.set_instance_custom_data(i, data[i])
	for m in shapes.size():
		var list: Array = per[m]
		if list.is_empty():
			continue
		var cm := _multimesh(shapes[m], mat, list.size(), true, neuf, false)
		for i in list.size():
			cm.set_instance_transform(i, list[i][0])
			cm.set_instance_color(i, list[i][1])
			if neuf:
				cm.set_instance_custom_data(i, list[i][2])


func _build_crowd() -> void:
	if trib:
		crowd_points = trib.heads
		_crowd_mats.append(trib.mat)
		_time_mats.append(trib.mat)
		for f: Array in trib.flags:
			_cfl.append([f[0], f[1], f[2], false])
		var xs: Array[Transform3D] = []
		var no: Array[bool] = []
		for g: Array in trib.signs:
			xs.append(Transform3D(Basis(Vector3.UP, float(g[1])), g[0]))
			no.append(false)
		_build_crowd_signs(xs, no, 0.95, 0.75)
		return
	var TINTS := [0xc0392b, 0x2e5e8c, 0xe0b12b, 0xdedad0, 0x3f7a3a, 0x7a4a2a, 0x222222, 0xff6a13, 0x6b5b95, 0x1f8f8a]
	var xf: Array[Transform3D] = []
	var cols: Array[Color] = []
	var signs: Array[Transform3D] = []
	var sign_off: Array[bool] = []
	var ncr := 12500
	var ci := 0
	for t in NT:
		var dd := D0 + t * TD + TD * 0.5
		var h := row_h(t)
		var r := ring(dd)
		var tot: float = r[r.size() - 1][4]
		var j := [0]
		var zones := _aisle_zones(r, t)
		var jz := [0]
		var s := rng.randf_range(0.0, 0.6)
		while s < tot and ci < ncr:
			var here := s
			s += rng.randf_range(0.56, 0.74)
			if rng.randf() < 0.13 + t * 0.012 + (0.2 if kind == Arena.SKATEPARK else 0.0):
				continue
			var p := ring_at(r, here, j)
			if kind == Arena.MAIS and not MaisDecor.crowd_at(p[0], p[1]):
				continue
			var up := 1.45 if (rng.randf() < 0.3 or kind == Arena.CITY or kind == Arena.MAIS or kind == Arena.PARKING) else 1.0
			var yaw := atan2(-float(p[2]), -float(p[3])) + rng.randf_range(-0.3, 0.3)
			var pos := Vector3(float(p[0]) + rng.randf_range(-0.1, 0.1), h + 0.3 * up + 0.02, float(p[1]) + rng.randf_range(-0.1, 0.1))
			var b := Basis(Vector3.UP, yaw).scaled_local(Vector3(rng.randf_range(0.9, 1.1), up, 1.0))
			var tint := srgb(_pick(TINTS))
			var head := Vector3(pos.x, h + 0.6 * up + 0.14, pos.z)
			# Personne dans les escaliers ni sur les vomitoires : la place est tirée quand même
			# (le tirage du reste du décor ne change pas), puis laissée vide.
			var ais := _in_aisle(zones, here, jz, 0.25)
			if ci % 23 == 0 and not ais:
				crowd_points.append(head)
			ci += 1
			# Pancarte (8,5 % en HQ, sinon 3,5 %) ou drapeau (1,5 %, HQ).
			var rr := rng.randf()
			if rr < (0.085 if hq else 0.035):
				signs.append(Transform3D(Basis(Vector3.UP, yaw + rng.randf_range(-0.15, 0.15)), head + Vector3(0.0, 0.02, 0.0)))
				sign_off.append(ais)
			elif hq and rr < 0.1:
				_cfl.append([head, p[2], p[3], ais])
			if qrng.randf() > k_crowd or ais:
				continue
			xf.append(Transform3D(b, pos))
			cols.append(tint)

	var q := QuadMesh.new()
	q.size = Vector2(0.64, 1.1)
	q.center_offset = Vector3(0.0, 0.25, 0.0)
	var cm := ShaderMaterial.new()
	cm.shader = preload("res://shaders/crowd.gdshader")
	cm.set_shader_parameter("atlas", preload("res://assets/textures/crowd.png"))
	_crowd_mats.append(cm)
	_time_mats.append(cm)
	var mm := _multimesh(q, cm, xf.size(), true)
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
		mm.set_instance_color(i, cols[i])

	_build_crowd_signs(signs, sign_off, 1.6 if hq else 1.2, 0.85 if hq else 0.7)


## Pancartes : panneau (W m de large, à S m au-dessus des têtes) + manche, case de l'atlas choisie par instance.
## sign_off : place tirée mais laissée vide.
func _build_crowd_signs(signs: Array[Transform3D], sign_off: Array[bool], W: float, S: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var H := W * 0.5
	var board := [Vector3(-W / 2, S, 0.16), Vector3(W / 2, S, 0.16), Vector3(W / 2, S + H, 0.16), Vector3(-W / 2, S + H, 0.16)]
	var buv := [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]
	for i in [0, 2, 1, 0, 3, 2]:
		st.set_uv(buv[i])
		st.add_vertex(board[i])
	var bm := BoxMesh.new()
	bm.size = Vector3(0.05, S + 0.15, 0.05)
	var arr := bm.get_mesh_arrays()
	var bv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var bi: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	for i in bi:
		st.set_uv(Vector2(-1.0, -1.0))         # manche : couleur bois (voir shaders/sign.gdshader)
		st.add_vertex(bv[i] + Vector3(0.0, (S + 0.15) * 0.5 - 0.1, 0.14))
	st.generate_normals()
	var sgm := ShaderMaterial.new()
	sgm.shader = preload("res://shaders/sign.gdshader")
	sgm.set_shader_parameter("atlas", preload("res://assets/textures/signs.png"))
	_crowd_mats.append(sgm)
	_time_mats.append(sgm)
	# Réglage Public : moins de pancartes quand il y a moins de monde (qReg du jeu web).
	var keep := PackedInt32Array()
	for i in signs.size():
		if qrng.randf() <= k_crowd:
			keep.append(i)
	var sg := _multimesh(st.commit(), sgm, keep.size(), false, true)
	var ns := 0
	for i in keep:
		var sx := signs[i].scaled_local(Vector3.ONE * rng.randf_range(0.9, 1.1))
		var c := rng.randi() % 16
		var cd := Color((c % 4) * 0.25, (c / 4) * 0.25, rng.randf(), 0.0)
		if sign_off[i]:
			continue
		sg.set_instance_transform(ns, sx)
		sg.set_instance_custom_data(ns, cd)
		ns += 1
	_fit(sg, ns)


# ---------------------------------------------------------------- projecteurs, panneaux, pneus

func _build_lights() -> void:
	var CX := AX - AR
	var CZ := AZ - AR
	var R := AR + DB + 5.0
	var k := 1.35 if AS > 1.0 else 1.0
	var pole_m := no_recv(mat(0x5a5a58, 0.6, 0.6, false))
	var lamp_m := no_recv(emissive_mat(0xffb86a if kind == Arena.PARKING else 0xfff0c8, 2.0))   # Parking : sodium ambré
	_lamp_mats.append(lamp_m)
	if kind == Arena.DOME:
		_roof_add(lamp_m)      # projecteurs suspendus au plafond : effacés avec lui
	# Halo (sprite additif de 13 m, 26 m la nuit) : shaders/flood_glow.gdshader.
	_glow_mat = ShaderMaterial.new()
	_glow_mat.shader = preload("res://shaders/flood_glow.gdshader")
	_glow_mat.set_shader_parameter("size", 26.0 if Weather.night else 13.0)
	_glow_mat.set_shader_parameter("night", 1.0 if Weather.night else 0.0)
	_glow_mat.set_shader_parameter("sky", 0.0 if kind == Arena.DOME else 1.0)
	if kind == Arena.DOME:
		# Plafond du Dôme (_build_dome) : efface les halos dessinés avant lui dans le jeu web.
		_glow_mat.set_shader_parameter("dome_ceil", Vector3(AX + DB + 1.5, HB + 7.5, AZ + DB + 1.5))
	# Les photos du ciel (fond du halo) sont données par Weather (sky_materials).
	if hq and kind != Arena.DOME:
		_glow_far = _glow_mat.duplicate() as ShaderMaterial
		_glow_far.render_priority = -101
	var gq := QuadMesh.new()
	gq.size = Vector2.ONE
	var tb := is_stadium()
	var lat_m: Material
	var case_m: ShaderMaterial
	var use := tb and Structures.actif()
	var mat_casse: ShaderMaterial = null
	if kind == Arena.CASSE and Structures.actif():
		mat_casse = Structures.acier(Structures.ACIER_NS, Vector3(0.0, 16.0, 0.0), 1, 2, 0x5a5a58, _rouille())
	if tb:
		# Mât en treillis (tôle découpée) et têtes à 18 optiques, comme latM et hdM du jeu web.
		if use:
			lat_m = Structures.treillis(32.0 * k)
			case_m = Structures.acier(Structures.ACIER_NS, Vector3(2.5, 1.45, 0.25), 0, 0, 0x4a5056, 1.0)
		else:
			var lat := std()
			lat.albedo_texture = Tribune.tex("stade_treillis")
			lat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			lat.alpha_scissor_threshold = 0.45
			if Quality.a2c():
				lat.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
				lat.alpha_antialiasing_edge = 0.3
			lat.cull_mode = BaseMaterial3D.CULL_DISABLED
			lat.roughness = 0.55
			lat.metallic = 0.4
			lat.uv1_scale = Vector3(4.0, 28.0 * AS, 1.0)     # la hauteur d'un CylinderMesh n'occupe que la moitié de l'image
			lat_m = lat
			case_m = sm(0x3a3f44, 0.6, 0.7, false)
		lamp_m.albedo_texture = Tribune.tex("stade_projo")
		lamp_m.emission_texture = lamp_m.albedo_texture
		lamp_m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		lamp_m.roughness = 0.35
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			var dome := kind == Arena.DOME
			var x: float = sx * AX * 0.42 if dome else sx * (CX + R * 0.7071)
			var z: float = sz * AZ * 0.42 if dome else sz * (CZ + R * 0.7071)
			var mast := kind == Arena.PARKING or kind == Arena.MAIS      # mât de 18 m, tête plus petite : le ciel reste dégagé
			var ty := HB + 6.2 if dome else (18.4 if mast else 32.4 * k)
			if not dome:
				var cyl := CylinderMesh.new()
				cyl.top_radius = 0.22 if mast else 0.3
				cyl.bottom_radius = 0.32 if mast else 0.45
				cyl.height = 18.0 if mast else 32.0 * k
				cyl.radial_segments = 8
				var p := MeshInstance3D.new()
				p.mesh = cyl
				p.material_override = mat_casse if mat_casse else pole_m
				p.position = Vector3(x, (9.0 if mast else 16.0 * k), z)
				if tb:
					cyl.top_radius = 0.62
					cyl.bottom_radius = 1.15
					cyl.radial_segments = 4
					cyl.rings = 1
					cyl.cap_top = false
					cyl.cap_bottom = false
					p.material_override = lat_m
					p.rotation.y = atan2(x, z) + PI * 0.25
				add_child(p)
			var hb := BoxMesh.new()
			hb.size = Vector3(2.6, 1.1, 0.4) if mast else Vector3(5.0, 2.9 if tb else 2.4, 0.5)
			var hd := MeshInstance3D.new()
			hd.mesh = hb
			hd.material_override = case_m if tb else lamp_m
			if tb:
				var fq := QuadMesh.new()
				fq.size = Vector2(5.0, 2.9)
				var fc := MeshInstance3D.new()
				fc.mesh = fq
				fc.material_override = lamp_m
				fc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				fc.position.z = -0.26
				fc.rotation.y = PI
				hd.add_child(fc)
			hd.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(hd)
			var tgt := Vector3(x * 0.3, 0.0, z * 0.3) if dome else Vector3.ZERO
			hd.look_at_from_position(Vector3(x, ty, z), tgt, Vector3.UP)
			var sp := MeshInstance3D.new()
			sp.name = "Halo"
			sp.mesh = gq
			sp.material_override = _glow_mat
			sp.position = Vector3(x, ty, z)
			sp.custom_aabb = AABB(Vector3(-14.0, -14.0, -14.0), Vector3(28.0, 28.0, 28.0))
			sp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(sp)
			_halos.append(sp)
			flood_points.append(Vector3(x, ty - 0.4, z))


func _build_signs() -> void:
	if kind == Arena.DOME:
		return
	var sg := std()
	sg.albedo_texture = preload("res://assets/textures/bigsign.png")
	sg.emission_enabled = true
	sg.emission_texture = sg.albedo_texture
	sg.emission_energy_multiplier = 0.35
	_sign_mat = sg
	sg.roughness = 0.6
	sg.disable_receive_shadows = true
	for s in [-1.0, 1.0]:
		if kind == Arena.CLAIRIERE and s > 0.0:
			continue
		var q := QuadMesh.new()
		q.size = Vector2(30.0, 3.75)
		var a := MeshInstance3D.new()
		a.mesh = q
		a.material_override = sg
		a.position = Vector3(0.0, RB + 2.3, s * (AZ + DB + 0.4))
		a.rotation.y = PI if s > 0.0 else 0.0
		a.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(a)
		if kind != Arena.CLAIRIERE:
			var q2 := QuadMesh.new()
			q2.size = Vector2(18.0, 2.25)
			var b := MeshInstance3D.new()
			b.mesh = q2
			b.material_override = sg
			b.position = Vector3(s * (AX + DB + 0.4), RB + 1.6, 0.0)
			b.rotation.y = -s * PI * 0.5
			b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(b)


func _build_tires() -> void:
	var tm := TorusMesh.new()
	tm.inner_radius = 0.24
	tm.outer_radius = 0.6
	tm.rings = 16
	tm.ring_segments = 8
	var mm := _multimesh(tm, no_recv(mat(0x151413, 0.95, 0.0, false)), 36, false, false, true)
	var i := 0
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			for k in 3:
				for h in 3:
					var a := (atan2(sz, sx) if kind == Arena.CLAIRIERE else atan2(sz * (AZ - AR), sx * (AX - AR))) + (k - 1) * 0.12
					var cx: float = sx * (AX - AR) + cos(a) * (AR + 2.0)
					var cz: float = sz * (AZ - AR) + sin(a) * (AR + 2.0)
					mm.set_instance_transform(i, Transform3D(Basis(), Vector3(cx, BANK + 0.18 + h * 0.36, cz)))
					i += 1


# ---------------------------------------------------------------- alentours

func _build_outskirts() -> void:
	var city := kind == Arena.SKATEPARK or kind == Arena.PARKING or kind == Arena.CITY
	var vil := kind == Arena.CLAIRIERE
	var SD := DB + (75.0 - DB if kind == Arena.CITY else 2.5)

	# Sol autour de l'arène.
	var outer := PlaneMesh.new()
	var size := 700.0 * (1.25 if AS > 1.0 else 1.0)
	outer.size = Vector2(size, size)
	var om: Material = arena.outer_ground_material()     # herbe sombre tachée (grime du jeu web)
	var g := MeshInstance3D.new()
	g.mesh = outer
	g.material_override = om
	g.position.y = OY - 0.03
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(g)

	# Route qui fait le tour.
	sweep([[[SD + 2.0, OY + 0.012], [SD + 10.0, OY + 0.012]]], grime(0x39393b, 0.9, 0.3, 0.35, 0.5), 8.0)

	# Parkings remplis de voitures garées.
	var parked: Array = []
	var LD := AX + SD + 13.0 + 16.0
	if not vil:
		_lot(LD, 0.0, 2, 2.0 * AZ * 0.85, false, parked)
		_lot(-LD, 0.0, 2, 2.0 * AZ * 0.85, false, parked)
		_lot(0.0, AZ + SD + 29.0, 2, 2.0 * AX * 0.8, true, parked)
	_lot(0.0, -(AZ + SD + 29.0), 2, 2.0 * AX * 0.8, true, parked)
	parked = parked.filter(func(_p: Array) -> bool: return qrng.randf() <= k_decor)
	var pcm := std()
	pcm.vertex_color_use_as_albedo = true
	pcm.roughness = 0.35
	pcm.metallic = 0.45
	var PC := [0xe8e8e8, 0xb8bcc0, 0x1a1a1c, 0x8a1c1c, 0x1f3a6e, 0x5a5f66, 0xc9c2b0, 0x2c4a2e, 0xd8d8d8, 0x2a2a2e, 0x9a7a2a]
	var pc := _multimesh(_parked_car_mesh(), pcm, parked.size(), true)
	_reflect.append(get_child(get_child_count() - 1))
	for i in parked.size():
		var p: Array = parked[i]
		pc.set_instance_transform(i, Transform3D(Basis(Vector3.UP, p[2]), Vector3(p[0], OY + 0.02, p[1])))
		pc.set_instance_color(i, srgb(_pick(PC)))

	# Maisons et immeubles.
	var H: Array = []
	var B: Array = []
	var cell := 20.0 if city else 17.0
	var l0 := SD + 50.0
	var l1 := SD + (122.0 if city else 106.0)
	var gx := -AX - SD - 130.0
	while gx <= AX + SD + 130.0:
		var gz := -AZ - SD - 130.0
		while gz <= AZ + SD + 130.0:
			var x := gx + rng.randf_range(-2.0, 2.0)
			var z := gz + rng.randf_range(-2.0, 2.0)
			gz += cell
			var dd := arena.sdf(x, z)
			if dd < l0 or dd > l1:
				continue
			if vil and z > -AZ * 0.3:
				continue
			if _occupied(x, z, 9.0):
				continue
			if rng.randf() > (0.85 if city else 0.6 if vil else 0.62) * (1.0 if hq else 0.75):
				continue
			if city or rng.randf() < (0.0 if vil else 0.22):
				var w := rng.randf_range(10.0, 15.0)
				var dp := rng.randf_range(10.0, 15.0)
				var h := rng.randf_range(12.0, 28.0) if city else rng.randf_range(9.0, 15.0)
				B.append([x, z, w, dp, h, 0.0 if city else rng.randf_range(-0.2, 0.2)])
				_occ.append([x, z, w / 2 + 2, dp / 2 + 2])
			else:
				var w := rng.randf_range(6.0, 9.0)
				var dp := rng.randf_range(6.0, 8.5)
				var h := rng.randf_range(3.2, 6.0)
				H.append([x, z, w, dp, h, rng.randf_range(-0.6, 0.6) if vil else rng.randf_range(-0.15, 0.15)])
				_occ.append([x, z, w / 2 + 3, dp / 2 + 3])
		gx += cell
	H = H.filter(func(_h: Array) -> bool: return qrng.randf() <= k_decor)
	B = B.filter(func(_b: Array) -> bool: return qrng.randf() <= k_decor)
	var box := _house_box_mesh()
	var hm := std()
	hm.albedo_texture = preload("res://assets/textures/fac_house_a.jpg")
	hm.vertex_color_use_as_albedo = true
	hm.roughness = 0.85
	var bm := std()
	bm.albedo_texture = preload("res://assets/textures/fac_block_a.jpg")
	bm.vertex_color_use_as_albedo = true
	bm.roughness = 0.75
	bm.metallic = 0.1
	# Fenêtres allumées : carte émissive à 1,1 la nuit, éteinte le jour (setTod du jeu web).
	for e in [[hm, preload("res://assets/textures/fac_house_e.jpg")], [bm, preload("res://assets/textures/fac_block_e.jpg")]]:
		var m: StandardMaterial3D = e[0]
		m.emission_enabled = true
		m.emission_texture = e[1]
		m.emission_energy_multiplier = 1.1 if Weather.night else 0.0
		_town_mats.append(m)
	var WC := [0xf1ead8, 0xe6d6b8, 0xd9c7a2, 0xf4f1ea, 0xc9b48f, 0xe9dfcf, 0xbfc4c6]
	var RC := [0x8c3b24, 0x9a4a2c, 0x5a3a2e, 0x4a4f57, 0x7a3020]
	var BC := [0xd8d4cc, 0xb9b6b0, 0x9c968c, 0xcfc1a8, 0x8e9499, 0xe2ddd2, 0x7d746a]
	if not H.is_empty():
		var hmm := _multimesh(box, hm, H.size(), true)
		var rm := std()
		rm.vertex_color_use_as_albedo = true
		rm.roughness = 0.8
		rm.cull_mode = BaseMaterial3D.CULL_DISABLED
		var rmm := _multimesh(_roof_mesh(), rm, H.size(), true)
		for i in H.size():
			var b: Array = H[i]
			hmm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, b[5]).scaled_local(Vector3(b[2], b[4], b[3])), Vector3(b[0], OY, b[1])))
			hmm.set_instance_color(i, srgb(_pick(WC)))
			rmm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, b[5]).scaled_local(Vector3(b[2] * 1.12, b[2] * 0.4, b[3] * 1.1)), Vector3(b[0], OY + b[4], b[1])))
			rmm.set_instance_color(i, srgb(_pick(RC)))
		if hq:
			# Cheminées sur le toit des maisons.
			var cb := BoxMesh.new()
			cb.size = Vector3.ONE
			var cmm := _multimesh(cb, grime(0x8a5a44, 0.9, 0.9, 0.3, 1.0, false), H.size())
			for i in H.size():
				var b: Array = H[i]
				var r: float = b[5]
				var o: float = b[2] * 0.24
				var oz: float = b[3] * 0.22
				# pied de la cheminée à cette hauteur ; boîte de 1,5 m de haut (centre 0,75 m plus haut)
				var cp :=Vector3(b[0] + cos(r) * o + sin(r) * oz, OY + b[4] + b[2] * 0.4 * 0.42 - 0.2 + 0.75, b[1] - sin(r) * o + cos(r) * oz)
				cmm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, r).scaled_local(Vector3(0.7, 1.5, 0.7)), cp))
	if not B.is_empty():
		var bmm := _multimesh(box, bm, B.size(), true)
		for i in B.size():
			var b: Array = B[i]
			bmm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, b[5]).scaled_local(Vector3(b[2], b[4], b[3])), Vector3(b[0], OY, b[1])))
			bmm.set_instance_color(i, srgb(_pick(BC)))
	if vil and not H.is_empty():
		# Clocher du village.
		var c0: Array = H[H.size() / 2]
		var tw := BoxMesh.new()
		tw.size = Vector3(5.0, 17.0, 5.0)
		var t := MeshInstance3D.new()
		t.mesh = tw
		t.material_override = grime(0xd9cdb4, 0.9, 0.5, 0.35, 1.0, false, false, false)
		t.position = Vector3(float(c0[0]) + 9.0, OY + 8.5, c0[1])
		t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(t)
		var sp := CylinderMesh.new()
		sp.top_radius = 0.0
		sp.bottom_radius = 3.7
		sp.height = 11.0
		sp.radial_segments = 4
		var s := MeshInstance3D.new()
		s.mesh = sp
		s.material_override = sm(0x4a4f57, 0.7, 0.7, false)
		s.position = Vector3(float(c0[0]) + 9.0, OY + 22.5, c0[1])
		s.rotation.y = PI * 0.25
		s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(s)


## Parking : ns rangées doubles de 16 m, longueur ll ; along_x = rangées dans l'axe x.
func _lot(cx: float, cz: float, ns: int, ll: float, along_x: bool, parked: Array) -> void:
	var lw := ns * 16.0
	var nb := int(ll / 2.5)
	ll = nb * 2.5
	var th := PI * 0.5 if along_x else 0.0
	var pm := PlaneMesh.new()
	pm.size = Vector2(lw, ll)
	var m := std()
	m.albedo_texture = preload("res://assets/textures/parking.png")
	m.uv1_scale = Vector3(ns, ll / 10.0, 1.0)
	m.roughness = 0.85
	var mi := MeshInstance3D.new()
	mi.mesh = pm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.transform = Transform3D(Basis(Vector3.UP, th), Vector3(cx, OY + 0.02, cz))
	add_child(mi)
	var c := cos(th)
	var sn := sin(th)
	for k in ns:
		for u0 in [2.5, 13.5]:
			for j in nb:
				if rng.randf() > (0.78 if hq else 0.6):
					continue
				var u: float = -lw / 2 + k * 16.0 + u0
				var w := -ll / 2 + (j + 0.5) * 2.5
				parked.append([cx + u * c + w * sn, cz - u * sn + w * c, th + PI * 0.5 + (PI if u0 < 8.0 else 0.0) + rng.randf_range(-0.06, 0.06)])
	_occ.append([cx, cz, (ll if along_x else lw) / 2, (lw if along_x else ll) / 2])


## Voiture garée très simple : caisse, cabine, vitres et roues (couleur par sommet).
static func _parked_car_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var parts := [[1.8, 0.62, 4.2, 0.0, 0.56, 0.0, "b"], [1.56, 0.5, 2.1, 0.0, 1.1, -0.25, "c"],
		[0.3, 0.62, 0.62, 0.78, 0.31, 1.32, "w"], [0.3, 0.62, 0.62, -0.78, 0.31, 1.32, "w"],
		[0.3, 0.62, 0.62, 0.78, 0.31, -1.32, "w"], [0.3, 0.62, 0.62, -0.78, 0.31, -1.32, "w"]]
	for p in parts:
		var bm := BoxMesh.new()
		bm.size = Vector3(p[0], p[1], p[2])
		var arr := bm.get_mesh_arrays()
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		for i in idx:
			var n := nrm[i]
			var c := 1.0
			if p[6] == "w":
				c = 0.05
			elif p[6] == "c":
				c = 1.0 if n.y > 0.5 else 0.1     # vitres sombres, toit peint
			elif n.y < -0.5:
				c = 0.15
			st.set_color(Color(c, c, c))
			st.set_normal(n)
			st.add_vertex(v[i] + Vector3(p[3], p[4], p[5]))
	return st.commit()


## Cube de 1 m posé au sol ; chaque façade reçoit toute la texture, le dessus une couleur unie.
static func _house_box_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var faces := [
		[Vector3(0, 0, 1), Vector3(1, 0, 0)], [Vector3(0, 0, -1), Vector3(-1, 0, 0)],
		[Vector3(1, 0, 0), Vector3(0, 0, -1)], [Vector3(-1, 0, 0), Vector3(0, 0, 1)],
		[Vector3(0, 1, 0), Vector3(1, 0, 0)],
	]
	for f in faces:
		var n: Vector3 = f[0]
		var t: Vector3 = f[1]
		var up := Vector3.UP if absf(n.y) < 0.5 else Vector3(0, 0, -1)
		var c := Vector3(0, 0.5, 0) + n * 0.5
		var corners := [c - t * 0.5 - up * 0.5, c + t * 0.5 - up * 0.5, c + t * 0.5 + up * 0.5, c - t * 0.5 + up * 0.5]
		var uvs := [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]
		if n.y > 0.5:
			uvs = [Vector2(0.5, 0.02), Vector2(0.5, 0.02), Vector2(0.5, 0.02), Vector2(0.5, 0.02)]
		for i in [0, 2, 1, 0, 3, 2]:
			st.set_normal(n)
			st.set_color(Color.WHITE)
			st.set_uv(uvs[i])
			st.add_vertex(corners[i])
	return st.commit()


## Toit à deux pans (prisme), 1 m de large, de long et de haut.
static func _roof_mesh() -> ArrayMesh:
	var v := [-.5, 0, -.5, 0, 1, -.5, 0, 1, .5, -.5, 0, -.5, 0, 1, .5, -.5, 0, .5, .5, 0, -.5, .5, 0, .5, 0, 1, .5, .5, 0, -.5,
		0, 1, .5, 0, 1, -.5, -.5, 0, .5, 0, 1, .5, .5, 0, .5, -.5, 0, -.5, .5, 0, -.5, 0, 1, -.5]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in v.size() / 3:
		st.set_color(Color.WHITE)
		st.add_vertex(Vector3(v[i * 3], v[i * 3 + 1], v[i * 3 + 2]))
	st.generate_normals()
	return st.commit()


func _build_trees() -> void:
	# HQ : sapins à trois étages bruités (280, 420 au Stade XL) qui se balancent ;
	# sinon 80 cônes simples.
	var n := (420 if AS > 1.0 else 280) if hq else 80
	var mesh: Mesh
	var m: Material
	if hq:
		mesh = _conifer_mesh()
		m = _sway_mat(0xffffff, 1.0)
	else:
		var cone := CylinderMesh.new()
		cone.top_radius = 0.0
		cone.bottom_radius = 2.6
		cone.height = 9.0
		cone.radial_segments = 7
		cone.rings = 1
		mesh = cone
		m = no_recv(mat(0x1f3318, 1.0, 0.0, false))
	var mm := _multimesh(mesh, m, n)
	var k := 0
	for i in n:
		var a := rng.randf() * TAU
		var r := rng.randf_range(AX + DB + 28.0, AX + DB + 120.0)
		var x := cos(a) * r
		var z := sin(a) * r * 0.8
		var s := rng.randf_range(0.8, 1.6)
		if _occupied(x, z, 1.0):
			continue
		if qrng.randf() > k_decor:
			continue
		mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ONE * s), Vector3(x, OY + 4.5 * s, z)))
		k += 1
	_fit(mm, k)


## Matériau des arbres : balancement au vent en HQ (sway du jeu web), couleur de sommet ou d'instance.
func _sway_mat(hex: int, rough: float) -> Material:
	if not hq:
		var m := mat(hex, rough, 0.0, false)
		m.vertex_color_use_as_albedo = true
		return m
	var sw := ShaderMaterial.new()
	sw.shader = preload("res://shaders/sway.gdshader")
	sw.set_shader_parameter("albedo", Color.hex((hex << 8) | 0xff))
	sw.set_shader_parameter("roughness", rough)
	_time_mats.append(sw)
	_wind_mats.append(sw)
	return sw


## Triangles d'un cylindre ou d'un cône de three.js (CylinderGeometry, une rangée, avec fonds),
## dans l'ordre de three.js (sens trigonométrique), transformés par xf : [a, b, c, couleur].
static func _cyl_tris(rt: float, rb: float, h: float, seg: int, xf: Transform3D, col: Color, out: Array) -> void:
	var top: Array[Vector3] = []
	var bot: Array[Vector3] = []
	for x in seg + 1:
		var th := TAU * x / seg
		top.append(Vector3(rt * sin(th), h * 0.5, rt * cos(th)))
		bot.append(Vector3(rb * sin(th), -h * 0.5, rb * cos(th)))
	for x in seg:
		if rt > 0.0:
			out.append([xf * top[x], xf * bot[x], xf * top[x + 1], col])
		out.append([xf * bot[x], xf * bot[x + 1], xf * top[x + 1], col])
		if rt > 0.0:
			out.append([xf * top[x], xf * top[x + 1], xf * Vector3(0.0, h * 0.5, 0.0), col])
		out.append([xf * bot[x + 1], xf * bot[x], xf * Vector3(0.0, -h * 0.5, 0.0), col])


## Triangles -> maillage à facettes (normale de chaque face), couleur par sommet.
static func _flat_mesh(tris: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for t in tris:
		var a: Vector3 = t[0]
		var b: Vector3 = t[1]
		var c: Vector3 = t[2]
		var n := (c - b).cross(a - b).normalized()
		# Ordre inverse pour Godot (faces visibles dans le sens horaire).
		for p in [a, c, b]:
			st.set_color(t[3])
			st.set_normal(n)
			st.add_vertex(p)
	return st.commit()


## Sapin du jeu web (conifer) : tronc et trois cônes, couleurs par sommet, rayon et hauteur
## bruités pour un contour irrégulier, à facettes. Pied à y = -4,5 (posé à 4,5 x échelle).
static func _conifer_mesh() -> ArrayMesh:
	var tris: Array = []
	_cyl_tris(0.2, 0.3, 1.8, 6, Transform3D(Basis(), Vector3(0, -3.6, 0)), Color(0.045, 0.026, 0.014), tris)
	_cyl_tris(0.0, 2.6, 4.4, 9, Transform3D(Basis(), Vector3(0, -1.6, 0)), Color(0.011, 0.028, 0.008), tris)
	_cyl_tris(0.0, 2.05, 3.9, 9, Transform3D(Basis(Vector3.UP, 0.35), Vector3(0, 0.6, 0)), Color(0.014, 0.034, 0.01), tris)
	_cyl_tris(0.0, 1.4, 3.4, 8, Transform3D(Basis(Vector3.UP, 0.7), Vector3(0, 2.8, 0)), Color(0.018, 0.042, 0.012), tris)
	for t in tris:
		for i in 3:
			var p: Vector3 = t[i]
			if p.y < -2.8:
				continue
			var r := Vector2(p.x, p.z).length()
			if r < 0.05:
				continue
			var a := atan2(p.z, p.x)
			var k := 1.0 + 0.12 * sin(a * 5.0 + p.y * 2.1) + 0.07 * sin(a * 11.0 - p.y * 3.3)
			t[i] = Vector3(p.x * k, p.y + 0.18 * sin(a * 7.0 + p.y) * (r / 2.6), p.z * k)
	return _flat_mesh(tris)


## Buisson : icosaèdre subdivisé une fois (IcosahedronGeometry(r, 1)), à facettes.
static func _bush_mesh(r: float) -> ArrayMesh:
	var t := (1.0 + sqrt(5.0)) * 0.5
	var v := [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
		Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var f := [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
		3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1]
	var tris: Array = []
	for i in f.size() / 3:
		var a: Vector3 = (v[f[i * 3]] as Vector3).normalized() * r
		var b: Vector3 = (v[f[i * 3 + 1]] as Vector3).normalized() * r
		var c: Vector3 = (v[f[i * 3 + 2]] as Vector3).normalized() * r
		var ab := ((a + b) * 0.5).normalized() * r
		var bc := ((b + c) * 0.5).normalized() * r
		var ca := ((c + a) * 0.5).normalized() * r
		for q in [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]:
			tris.append([q[0], q[1], q[2], Color.WHITE])
	return _flat_mesh(tris)


## Clairière : tour de guet en bois de 22 m dans la lisière nord, repère visible de partout.
const TOWER := Vector2(-60.0, 64.0)

func _build_tower() -> void:
	var post := sm(0x5a4330, 0.9)
	var wood := sm(0x6b4a2e, 0.9)
	var box := func(sz: Vector3, p: Vector3, m: Material) -> void:
		var bm := BoxMesh.new()
		bm.size = sz
		var mi := MeshInstance3D.new()
		mi.mesh = bm
		mi.material_override = m
		mi.position = Vector3(TOWER.x, OY, TOWER.y) + p
		add_child(mi)
	for sx in [-1.4, 1.4]:
		for sz in [-1.4, 1.4]:
			box.call(Vector3(0.35, 20.0, 0.35), Vector3(sx, 10.0, sz), post)
	for y in [5.0, 10.0, 15.0]:
		for s in [-1.4, 1.4]:
			box.call(Vector3(3.15, 0.2, 0.2), Vector3(0.0, y, s), post)
			box.call(Vector3(0.2, 0.2, 3.15), Vector3(s, y, 0.0), post)
	box.call(Vector3(4.0, 0.3, 4.0), Vector3(0.0, 17.0, 0.0), wood)
	for s in [-1.0, 1.0]:
		box.call(Vector3(4.0, 1.1, 0.15), Vector3(0.0, 17.7, s * 1.93), wood)
		box.call(Vector3(0.15, 1.1, 4.0), Vector3(s * 1.93, 17.7, 0.0), wood)
	var rm := CylinderMesh.new()
	rm.top_radius = 0.0
	rm.bottom_radius = 3.4
	rm.height = 2.2
	rm.radial_segments = 4
	rm.rings = 1
	var roof := MeshInstance3D.new()
	roof.mesh = rm
	roof.material_override = sm(0x3e2f24, 0.95)
	roof.position = Vector3(TOWER.x, OY + 21.1, TOWER.y)
	roof.rotation.y = PI * 0.25
	add_child(roof)
	_occ.append([TOWER.x, TOWER.y, 6.0, 6.0])


# ---------------------------------------------------------------- Clairière : forêt et aube

## Hachage déterministe (0..1) du tirage i, composante k (fh de tools/gen_arenas.py et du jeu web).
static func fh(i: int, k: int) -> float:
	var v := sin(i * 12.9898 + k * 78.233) * 43758.5453
	return v - floorf(v)


static func _h2(a: float, b: float) -> float:
	var v := sin(a * 127.1 + b * 311.7) * 43758.5453
	return v - floorf(v)


## Bruit de valeur lissé, réseau de 1 m (fn2 de tools/gen_arenas.py).
static func fn2(x: float, z: float) -> float:
	var ix := floorf(x)
	var iz := floorf(z)
	var fx := x - ix
	var fz := z - iz
	fx = fx * fx * (3.0 - 2.0 * fx)
	fz = fz * fz * (3.0 - 2.0 * fz)
	return lerpf(lerpf(_h2(ix, iz), _h2(ix + 1.0, iz), fx), lerpf(_h2(ix, iz + 1.0), _h2(ix + 1.0, iz + 1.0), fx), fz)


## Arbres de la Clairière : [x, z, sapin, échelle, rotation, couleur (0..4), tirage, rayon], les mêmes
## que forest_layout (tools/gen_arenas.py, qui en tire l'ombre précalculée du sol) et que le jeu web.
## Arc nord de AR + 4 à AR + 76 m ; bosquets et clairières (bruit de 22 m) ; une trouée dans l'axe
## du soleil de l'aube (les rayons passent par là) ; rien autour de la tour de guet. Lisière (moins
## de 14 m du mur) : arbres 15 % plus grands. Rangés lisière d'abord, puis par tirage : le réglage
## Décors garde les premiers (la lisière qui cadre la vue reste toujours).
static func forest_layout(ar: float, n := 1000) -> Array:
	var u := Vector2(Weather.DAWN_SUN.x, Weather.DAWN_SUN.z).normalized()
	var edge: Array = []
	var rest: Array = []
	for i in n:
		var a := -0.05 + fh(i, 1) * (PI + 0.1)
		var r := ar + 4.0 + pow(fh(i, 2), 0.9) * 72.0
		var x := cos(a) * r
		var z := sin(a) * r
		var dn := fn2(x * 0.045 + 3.1, z * 0.045 + 7.7)
		if fh(i, 3) > 0.25 + 0.95 * smoothstep(0.3, 0.62, dn):
			continue
		var along := x * u.x + z * u.y
		if along > 0.0 and absf(x * u.y - z * u.x) < 6.0 + 0.06 * (along - ar) and r < ar + 45.0:
			continue
		if Vector2(x, z).distance_to(TOWER) < 5.0:
			continue
		var k0 := (0.75 + 0.6 * fh(i, 5)) * (1.15 if r < ar + 14.0 else 1.0 + 0.85 * smoothstep(10.0, 60.0, r - ar))
		var t := [x, z, fh(i, 4) < 0.62, k0, fh(i, 6) * 6.283, int(fh(i, 7) * 5.0), fh(i, 8), r]
		(edge if r < ar + 14.0 else rest).append(t)
	rest.sort_custom(func(p: Array, q: Array) -> bool: return float(p[6]) < float(q[6]))
	return edge + rest


## Forêt de la Clairière, du côté nord : bosquets et clairières de forest_layout, puis une couronne d'arbres plus hauts qui
## ferme le lointain (rien au sud à moins de 78 m du bord : tribunes et village). « Décors » garde la lisière d'abord, au
## moins 30 % de la forêt. Mêmes places que le jeu web.
func _build_forest() -> void:
	var fl := forest_layout(AR)
	var l: Array = []
	for t: Array in fl.slice(0, roundi(fl.size() * (0.3 + 0.7 * k_decor))):
		l.append([t[0], 0.0, t[1], float(t[3]) * 0.86, [0, 0, 1, 2, 3][t[5]] if t[2] else 4 + int([0, 1, 2, 3, 0][t[5]]), fh(int(float(t[4]) * 1000.0), 21)])
	for i in roundi(260 * k_decor):
		var a := fh(i + 7000, 1) * TAU
		var r := AR + DB + 30.0 + fh(i + 7000, 2) * 88.0
		var x := cos(a) * r
		var z := sin(a) * r
		if (z > 0.0 and r < AR + 78.0) or _occupied(x, z, 2.0):
			continue
		l.append([x, -0.03, z, 1.1 + 0.6 * fh(i + 7000, 3), int(fh(i + 7000, 4) * 8.0), fh(i + 7000, 5)])
	arbres = Arbres.new(l)
	add_child(arbres)
	for m in arbres.materials():
		_time_mats.append(m)
		_wind_mats.append(m)
	_build_dawn()


## Clairière : ce qui raconte le lieu et ce qui bouge, sans gêner le jeu (tout hors de l'aire de
## conduite) : hautes herbes de la lisière, pneus à moitié repris par l'herbe, fanion sur la tour
## de guet ; à l'aube seulement, rayons dans la trouée et nappes de brume entre les troncs.
var _dawn_nodes: Array[Node3D] = []
var _dawn_mats: Array[ShaderMaterial] = []

func _build_dawn() -> void:
	# Hautes herbes en touffes irrégulières entre le mur et les arbres (et autour des pneus).
	var tyres := [[2.12, AR + 2.4, 5], [0.9, AR + 3.2, 2]]
	var G: Array = []
	for j in 900:
		var a := -0.08 + fh(j + 3000, 1) * (PI + 0.16)
		var r := AR + 1.3 + pow(fh(j + 3000, 2), 1.6) * 10.0
		var x := cos(a) * r
		var z := sin(a) * r
		if fn2(x * 0.16 + 1.7, z * 0.16 + 4.2) < 0.45:
			continue
		G.append([x, z, fh(j + 3000, 3)])
	for ty in tyres:
		for j in 7:
			var a: float = float(ty[0]) + (fh(j + 3900 + int(ty[2]), 1) - 0.5) * 0.08
			var r: float = float(ty[1]) + (fh(j + 3900 + int(ty[2]), 2) - 0.5) * 1.6
			G.append([cos(a) * r, sin(a) * r, fh(j + 3900, 3)])
	G = G.slice(0, roundi(G.size() * (0.4 + 0.6 * k_decor)))
	var gm := ShaderMaterial.new()
	gm.shader = preload("res://shaders/grass_tuft.gdshader")
	gm.set_shader_parameter("tuft_tex", preload("res://assets/arenas/ground/tuft.webp"))
	gm.set_shader_parameter("reflet", 0.12)
	gm.set_shader_parameter("g_origin", Vector2(d.origin_x, d.origin_z))
	gm.set_shader_parameter("g_size", Vector2(d.cells_x, d.cells_z))
	if arena.marks:
		gm.set_shader_parameter("flat_mask", arena.marks.flat_tex)
	_wind_mats.append(gm)
	var gq := _multimesh(ArenaGrass._tuft_mesh(), gm, G.size(), true)
	for j in G.size():
		var g: Array = G[j]
		var h: float = g[2]
		var b := Basis(Vector3.UP, h * 37.0).scaled(Vector3(2.0 + h, 3.0 + 1.6 * fh(j, 11), 2.0 + h))
		gq.set_instance_transform(j, Transform3D(b, Vector3(g[0], -0.02, g[1])))
		var c := Color(1.2, 0.95, 0.75).lerp(Color(1.55, 1.0, 0.8), fh(j, 12))
		gq.set_instance_color(j, c)

	# Pneus à moitié enterrés : une rangée plantée debout près de la tour, deux couchés plus loin.
	var tm := TorusMesh.new()
	tm.inner_radius = 0.24
	tm.outer_radius = 0.6
	tm.rings = 16
	tm.ring_segments = 8
	var tym := _multimesh(tm, mat(0x24221f, 0.95, 0.0, false), 7)
	var nty := 0
	for k in 5:
		var a: float = float(tyres[0][0]) + (k - 2) * 0.0158
		var r: float = tyres[0][1]
		var b := Basis(Vector3.UP, atan2(cos(a), sin(a))) * Basis(Vector3.RIGHT, PI * 0.5 + (fh(k, 13) - 0.5) * 0.12)
		tym.set_instance_transform(nty, Transform3D(b, Vector3(cos(a) * r, 0.1 - 0.06 * fh(k, 14), sin(a) * r)))
		nty += 1
	for k in 2:
		var a: float = float(tyres[1][0]) + k * 0.016
		var r: float = float(tyres[1][1]) + k * 0.5
		var b := Basis(Vector3.UP, k * 1.1) * Basis(Vector3.RIGHT, 0.12 + k * 0.1)
		tym.set_instance_transform(nty, Transform3D(b, Vector3(cos(a) * r, -0.06 + k * 0.08, sin(a) * r)))
		nty += 1

	# Fanion délavé en haut de la tour de guet (flag.gdshader : il flotte, phase propre).
	var pole := MeshInstance3D.new()
	var pm := CylinderMesh.new()
	pm.top_radius = 0.035
	pm.bottom_radius = 0.05
	pm.height = 3.0
	pm.radial_segments = 6
	pm.rings = 1
	pole.mesh = pm
	pole.material_override = mat(0x3a3632, 0.7, 0.0, false)
	pole.position = Vector3(TOWER.x, OY + 23.4, TOWER.y)
	add_child(pole)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 8:
		var x0 := i * 0.25
		var x1 := x0 + 0.25
		var h0 := 0.36 * (1.0 - x0 / 2.0)
		var h1 := 0.36 * (1.0 - x1 / 2.0)
		for p in [Vector3(x0, h0, 0.0), Vector3(x1, -h1, 0.0), Vector3(x0, -h0, 0.0), Vector3(x0, h0, 0.0), Vector3(x1, h1, 0.0), Vector3(x1, -h1, 0.0)]:
			st.set_normal(Vector3.BACK)
			st.add_vertex(p)
	var fm := ShaderMaterial.new()
	fm.shader = preload("res://shaders/flag.gdshader")
	_time_mats.append(fm)
	_wind_mats.append(fm)
	var pen := _multimesh(st.commit(), fm, 1, true)
	pen.set_instance_transform(0, Transform3D(Basis(Vector3.UP, 2.6), Vector3(TOWER.x, OY + 24.5, TOWER.y)))
	pen.set_instance_color(0, srgb(0x9a3b28))

	# Rayons de l'aube dans la trouée : du haut des arbres (11 m) jusqu'à la lisière.
	var sd := Weather.DAWN_SUN.normalized()
	var u := Vector2(sd.x, sd.z).normalized()
	var rq := QuadMesh.new()
	var rmat := ShaderMaterial.new()
	rmat.shader = preload("res://shaders/dawn_ray.gdshader")
	rmat.set_shader_parameter("ray_dir", -sd)
	_time_mats.append(rmat)
	_dawn_mats.append(rmat)
	var R := [[-4.2, 3.0, 0.7, 0.4], [-1.6, 4.4, 1.0, 1.7], [1.2, 2.4, 0.8, 2.9], [3.6, 3.6, 0.6, 4.4], [0.0, 1.6, 0.5, 5.2]]
	var nray := 5 if hq else 4
	var rays := _multimesh(rq, rmat, nray, false, true)
	var y0 := 11.0
	var ln := y0 / sd.y
	for i in nray:
		var c: Array = R[i]
		var al := AR + 3.0 + y0 / sd.y * Vector2(sd.x, sd.z).length()
		var p := Vector3(u.x * al - u.y * float(c[0]), y0, u.y * al + u.x * float(c[0]))
		rays.set_instance_transform(i, Transform3D(Basis(), p))
		rays.set_instance_custom_data(i, Color(ln, c[1], c[2], c[3]))
	var rmi := get_child(get_child_count() - 1) as MultiMeshInstance3D
	rmi.custom_aabb = AABB(Vector3(-160.0, -5.0, -40.0), Vector3(320.0, 30.0, 200.0))
	_dawn_nodes.append(rmi)

	# Brume basse entre les troncs, plus nombreuse en qualité haute (pas de boucle synchronisée).
	var nm := 14 if hq else (9 if Quality.value("mat") >= 1 else 5)
	var mmat := ShaderMaterial.new()
	mmat.shader = preload("res://shaders/dawn_mist.gdshader")
	mmat.set_shader_parameter("sun_dir", sd)
	_time_mats.append(mmat)
	_dawn_mats.append(mmat)
	var mist := _multimesh(QuadMesh.new(), mmat, nm, false, true)
	for i in nm:
		var a := 0.12 + fh(i + 5000, 1) * (PI - 0.24)
		var r := AR + 5.0 + fh(i + 5000, 2) * 26.0
		mist.set_instance_transform(i, Transform3D(Basis(), Vector3(cos(a) * r, -0.2, sin(a) * r)))
		mist.set_instance_custom_data(i, Color(16.0 + 14.0 * fh(i + 5000, 3), 3.5 + 2.5 * fh(i + 5000, 4), 0.4 + 0.2 * fh(i + 5000, 5), fh(i + 5000, 6) * 37.0))
	var mmi := get_child(get_child_count() - 1) as MultiMeshInstance3D
	mmi.custom_aabb = AABB(Vector3(-160.0, -2.0, -20.0), Vector3(320.0, 12.0, 180.0))
	_dawn_nodes.append(mmi)
	for nd in _dawn_nodes:
		nd.visible = not Weather.night
