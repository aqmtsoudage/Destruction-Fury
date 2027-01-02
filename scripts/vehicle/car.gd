class_name Car
extends RigidBody3D
## Véhicule pilotable : RigidBody3D, une suspension par rayon pour chaque roue, et le modèle
## de pneus / moteur / boîte du jeu web (Car.step et Car.vert dans reference/web/index.html).
##
## Repère du véhicule : origine au sol, à l'aplomb du centre de gravité ; avant vers +Z,
## gauche vers +X, haut vers +Y. Roues : 0 avant gauche, 1 avant droite, 2 arrière gauche,
## 3 arrière droite.

const G := 9.81
const S0 := 0.1           # tassement statique de la suspension (m)
const CRUSH_STEP := 0.1   # palier de recul de la zone de contact quand la tôle s'enfonce (m)
const RAY_UP := 0.35      # le rayon part 35 cm au-dessus du centre de la roue au repos
## Bosses à basse vitesse (jusqu'à 40 km/h, plus d'effet au-delà de 68 km/h : les sauts de rampe
## restent ceux du jeu web) : la butée de compression arrive plus tard et plus douce, et une sangle de
## détente garde la caisse plaquée au sol (le ressort tire encore, sur 40 cm) au lieu de la laisser
## décoller en haut d'une bosse.
const LOW_V0 := 11.0      # vitesse (m/s) sous laquelle l'effet est complet
const LOW_V1 := 19.0      # vitesse (m/s) au-dessus de laquelle il n'y a plus d'effet
const STOP_HI := 0.13     # débattement de compression avant la butée, à grande vitesse (jeu web)
const STOP_LO := 0.2      # idem à basse vitesse
const STOPK_HI := 8.0     # raideur de la butée (en multiples du ressort)
const STOPK_LO := 5.0
const STOPD_LO := 0.3     # amortissement dans la butée, à basse vitesse
const TETHER_K := 2.5     # force de la sangle de détente (multiple du ressort)
const TETHER_R := 0.4     # course de détente supplémentaire (m)
const ROLL_K := 0.55      # bras de levier des forces des pneus : 0,55 × hc sous le centre de rotation
const TRIP_K := 0.3       # croche-pied du sol meuble en glissade latérale (TRIPK du jeu web)
# Glace (Alaska seulement : Arena.ice_at vaut 0 ailleurs, les facteurs valent alors exactement 1) : adhérence
# réduite, glissade latérale qui dure, nez qui rentre bien plus vite que la trajectoire ne tourne (l'arrière part) et
# rotation paresseuse à suivre le volant, freins et frein moteur presque sans prise, pas de croche-pied (la glace ne retient pas le pneu).
# ICEK, ICED, ICEY, ICEL et ICEB du jeu web.
const ICE_SLIP := 0.70
const ICE_DRIFT := 0.9
const ICE_YAW := 1.3
const ICE_LAZY := 0.5
const ICE_BRAKE := 0.78
const LAYER_WORLD := 1
const LAYER_CARS := 2
const LAYER_CAISSE := 8         # sol des caisses sous le sable creusé par les roues (Arena.hull_body)
const ZONE_K := [0.82, 0.42, 0.62, 0.62]   # part des dégâts d'une zone qui touche le moteur (hp)
const HP_RES := 1.15   # résistance de la santé (+15 % pour tous les véhicules) : seuls les PV sont concernés, pas la tôle
const CLASSIC_RES := 1.125   # mode Classique : santé, zones, tôle et roues +12,5 % pour tous les véhicules (resOf du jeu web)
const WHEEL_RIP := 60.0   # dégâts à la roue (d × (1,4 − distance) × 1,8) d'un seul choc qui l'arrachent d'un coup

## Émis quand la voiture est éliminée. by = responsable (ou null), dq = disqualifiée (règle des 60 s).
signal eliminated(car: Car, by: Car, dq: bool)
## Petits messages pour le joueur (pneu crevé, roue arrachée...).
signal notice(text: String)

## Horloge du match en secondes, partagée par toutes les voitures (avancée par main.gd).
static var sim_t := 0.0

var type_id := "rc"
var arena: Arena
var paint_color := Color(0.5, 0.03, 0.02)

# --- commandes (écrites par le joueur ou, plus tard, par l'IA)
var in_steer := 0.0
var in_thr := 0.0
var in_brk := 0.0
var corners: CarCorners               # trains roulants visibles (arbres de roue, bras, moyeux)
var in_hb := false

# --- état
var alive := true
var hp := 100.0
var zd := [0.0, 0.0, 0.0, 0.0]          # dégâts par zone : avant, arrière, gauche, droite (étape 2)
var wd := [0.0, 0.0, 0.0, 0.0]          # dégâts par roue
var tf := [0, 0, 0, 0]                  # état des pneus (0 intact, 1 abîmé, 2 crevé)
var lost := [false, false, false, false]  # roue arrachée
var steer := 0.0
var delta := 0.0          # angle de braquage des roues avant (rad, positif = à droite)
var gear := 1             # -1 = marche arrière
var rpm := 800.0
var shift_t := 0.0
var spin := 0.0           # patinage des roues motrices (0 à 2)
var slip_r := 0.0         # glissade latérale de l'arrière (m/s), pour le bruit de dérapage
var mis_t := 0.0          # ratés moteur
var engine_load := 0.0
var gnd := 1.0            # appui au sol (1 = poids normal)
var mud := 0.0
var tar := 0.0
var ice := 0.0
var speed := 0.0          # vitesse longitudinale (m/s, négative en marche arrière)
var flip_t := 0.0
var pw := 1.0             # puissance (difficulté de l'IA, turbo...)
var hold := false         # immobilisée (compte à rebours)
var stun := 0.0           # sonnée après un gros choc (0 à 1) : aides de conduite réduites
var demo := false         # match d'IA des menus (pas d'acclamation du public aux tonneaux)

# --- combat (étape 2)
var driver_name := "Toi"
## Tenue du pilote (CarPilot), à donner avant setup ; vide : celle du joueur, ou tirée du nom du pilote.
var pilot := {}
var is_player := false
var difficulty := "medium"
var ai: AIDriver          # null pour le joueur
var armor := 1.2
var rad := 2.5            # rayon englobant au sol (m)
var kills := 0
var dealt := 0.0          # points : dégâts infligés
var dmg_tot := 0.0
var last_hit_t := 0.0     # dernier contact avec un adversaire (règle des 60 s)
var last_by: Car = null
var last_by_t := -99.0
var fell := false          # Alaska : tombé dans le gouffre ; volcan : englouti par la lave (main.gd, _rules)
var fell_t := -1.0         # heure de cette chute (sim_t), épave poussée comprise ; -1 : pas tombé
var thin := 0.0            # Alaska : usure de la glace fragile sous la voiture, 0 à 1 (elle cède ; main.gd, _rules)
var drowned := false       # passé sous la glace en Alaska (drown)
var zoned := false         # Pacific Fury : abattu par le missile de la zone militaire (CoteZone)
var water := 0.0           # Pacific Fury : épaisseur d'eau sous les roues (m, CoteEau)
var _dr_t := 0.0           # date de la noyade (sim_t)
var _dr_r := 0.0           # côté où elle donne de la bande en coulant
var sunk := -1             # volcan : effondrement qui l'a englouti (VolcanPits), -1 sinon
var place := 0
# --- modes (étape 5)
var fury := false         # équipement Fury : bélier, blindage, pots à flammes
var nawak := false        # mode Nawak : bonus et armes
var res := 1.0            # résistance générale : tous les dégâts sont divisés par res (3 en Nawak, CLASSIC_RES en Classique)
var _burn_res := HP_RES   # même chose pour ce qui ronge le moteur sans choc (feu, moteur écrasé)
var ram := false          # bélier encore en place
var fury_frame: Array = []    # cadre Fury : [nœud, maillage complet, maillage sans la grille du pare-brise (vue cockpit)]
var item := ""            # objet Nawak en réserve ("" = aucun)
var fl_t := 0.0           # lance-flammes en cours (s)
var burn_t := 0.0         # brûlé par un lance-flammes (s)
var turbo := 0.0          # turbo en cours (s)
var wet := 0.0            # dans une flaque d'huile (0 à 1)
var shield_t := 0.0       # bouclier en cours (s) : plus aucun dégât
var shield_f := 0.0       # lueur de la bulle quand elle encaisse un choc (0 à 1)
var gun_t := 0.0          # mitrailleuse en cours (s)
var gun_c := 0.0          # délai avant le prochain tir (s)
var gun_n := 0            # tirs faits (un sur deux fait des dégâts)
var jump_t := 0.0         # super saut en cours (s) : la sangle de suspension est lâchée
var _in_pud := false
var dirt := 0.0           # boue sur la carrosserie (0 à 1), étape 8
var _dirt_sent := 0.0
var _fl_acc := 0.0
## Contacts du dernier pas de physique, lus par main.gd : [{other, pos, normal}],
## et vitesses juste avant ce pas (avant que le choc ne les modifie).
var contacts: Array[Dictionary] = []
var hit_lv := Vector3.ZERO
var hit_av := Vector3.ZERO
## Vitesses un pas plus tôt : un choc contre un mur peut n'être relevé qu'un pas après la vitesse perdue
## (détection continue du moteur physique, surtout à 60 Hz).
var hit_lv2 := Vector3.ZERO
var hit_av2 := Vector3.ZERO
var _pre_lv := Vector3.ZERO
var _pre_av := Vector3.ZERO
var _pre_lv2 := Vector3.ZERO
var _pre_av2 := Vector3.ZERO
var _cids := {}     # objets en contact au pas précédent
var _air_t := 0.0
var _vy_min := 0.0
var _bh_snd_t := -9.0
var _wa := 0.0            # angle de rotation des roues (affichage)
# Caisse sur ses ressorts (Car.vis du jeu web) : tangage p, roulis r, hauteur y et leurs vitesses.
var _vs_p := 0.0
var _vs_pv := 0.0
var _vs_r := 0.0
var _vs_rv := 0.0
var _vs_y := 0.0
var _vs_yv := 0.0
var _ax_l := 0.0          # accélération longitudinale filtrée (m/s²)
var _ay_x := 0.0          # accélération latérale filtrée, vers la gauche (m/s²)
var _sag := Vector2.ZERO  # affaissement (tangage, roulis) dû aux pneus crevés et roues perdues
var _rl_a := 0.0          # roulis précédent (détection des tonneaux)
var _tn_t := -9.0
var _body_gnd := false    # la carrosserie touche le sol (contact au dernier pas)
var _body_pt := Vector3.ZERO
var _hull := PackedVector3Array()      # coins des boîtes de collision (repère voiture)
## Demi-longueurs de contact, à l'avant et à l'arrière (m) : elles raccourcissent avec la tôle enfoncée (fit_crush).
var hf := 2.0
var hr := 2.0
var ram_box: CollisionShape3D            # boîte du bélier Fury : elle recule avec le nez
var _boxes: Array[Dictionary] = []       # boîtes de la caisse : forme et cotes z0, z1 de la voiture neuve
var _hl := 2.0                           # demi-longueur de la voiture neuve
var _ax := Vector2.ONE                   # distance du centre aux essieux extrêmes, avant et arrière
var _mr_w := 0.0          # commissaires : vitesse de roulis et de tangage imposées (rad/s)
var _mr_q := 0.0
var _mr_sd := 0.0         # sens de roulis choisi pour la remise sur les roues
var _mr_v := Vector3.ZERO
var _mr_av := Vector3.ZERO
var _hubs: Array[CollisionShape3D] = []   # moyeux qui touchent le sol quand la roue est perdue
## Dégâts visuels : tôle, pièces, vitres, feu et fumée (étape 3).
var damage: CarDamage
var lot: CarLot                    # pièces réunies en quelques dessins (car_lot.gd), en match seulement
var particles: CarFx      # gerbes des roues, réceptions (car_fx.gd)
## Requête du rayon de suspension, réutilisée à chaque pas (aucune allocation par roue et par pas de physique).
var _rq := PhysicsRayQueryParameters3D.new()
var in_air := false       # aucune roue ne porte
# --- multijoueur (étape 8)
var net_idx := -1         # indice de la voiture dans le match (le même sur tous les ordinateurs)
var remote := false       # calculée par un autre ordinateur : elle suit l'état reçu
var _net_vis := false     # dégâts reçus du réseau : visuels seulement
var _nt_ok := false
## Épave éteinte (cool), endormie (_sleep), secondes au repos.
var cold := false
var asleep := false
## Téléphone (Quality.mobile) : épave éteinte et au repos, endormie pour de bon (c.fin du jeu web). Obstacle fixe : aucun choc ne
## la déplace, ne l'abîme ni ne la réveille. Seuls la libèrent le sol qui s'ouvre (glace, lave) et son propre ordinateur (réseau).
var figee := false
var wreck: CarWreck                # sa version légère (car_wreck.gd), sur téléphone
var _rest := 0.0
var _still := 0.0                    # temps passé immobile, tôle agitée ou non (REST_MAX)
const REST_V := 0.12        # m/s et rad/s : au-dessous, l'épave est au repos
const REST_T := 1.0         # s de repos avant le sommeil
const REST_MAX := 5.0       # s immobile : elle dort même si un frottement contre une voisine agite encore sa tôle
const FELL_T := 5.0         # s entre la chute dans le gouffre, ou sous la glace, et le sommeil ; FELLS du jeu web
var _nt_t := 0.0
var _nt_pos := Vector3.ZERO
var _nt_rot := Quaternion.IDENTITY
var _nt_lv := Vector3.ZERO
var _nt_av := Vector3.ZERO
var _label: Label3D

# --- caractéristiques (copiées depuis VehicleTypes au montage)
var mass_kg := 1000.0
var wr := 0.34            # rayon de roue
var ww := 0.28            # largeur de roue
var wb := 2.7             # empattement
var a := 1.3              # centre de gravité -> essieu avant
var b := 1.3              # centre de gravité -> essieu arrière
var wx := 0.8             # demi-voie
var wxa := Vector2(0.8, 0.8)   # demi-voies avant et arrière (métadonnée « wxa » ; sinon wx aux deux essieux)
var hcg := 0.6            # hauteur du centre de gravité (transfert de charge)
var hc := 0.6             # hauteur du centre de rotation de la caisse (hc du jeu web)
var i_roll := 1000.0      # inerties de roulis et de tangage du jeu web (Ir, Ip)
var i_pitch := 1000.0
var gears: Array = []
var fin := 4.0
var tq_max := 500.0
var idle := 800.0
var red := 6000.0
var grip := 1.0
var mud_grip := 1.0
var steer_k := 0.72
var cd := 0.4
var drive_type := "rwd"
var drv := {}
## Loi de conduite calculée par VehicleTypes._drive (mêmes clés que le jeu web).
var w_front := 0.5        # wf : part du poids sur l'essieu avant, pour la motricité
var tq_front := 0.0       # tf : part du couple à l'avant (0 propulsion, 1 traction)
var rpm_tq := 3000.0      # rt : régime du couple maxi
var rpm_pw := 6000.0      # rp : régime de la puissance maxi
var tq_pw := 1.0          # qp : part du couple restant à rp
var turbo_lag := 0.0      # lag : temps de réponse du turbo (s), 0 = pas de turbo
var turbo_dip := 0.0      # ld : creux tant que le turbo n'a pas chargé
var boost := 0.0          # bo : charge du turbo (0 à 1)
var ev := false           # moteur électrique : plein couple dès l'arrêt, une seule vitesse
var v_max := 200.0        # vm : vitesse maxi réelle (km/h)
var yaw_rate := 6.0       # yr : vivacité de la direction et du lacet (1/s)
var brake_k := 1.0        # bk : freinage (un lourd s'arrête plus loin)
var hb_grip := 0.3        # hbk : adhérence arrière au frein à main
var lift_off := 0.04      # lo : effet du lever de pied
var tar_grip := 1.3       # tg : adhérence sur goudron
var rear_engine := false  # eng « r » : moteur derrière l'essieu arrière
var rev_gear := 3.5       # rg : rapport de marche arrière

var wheels: Array[Dictionary] = []
var model: Node3D
static var _floor_mesh: BoxMesh    # plancher d'ombre, le même pour toutes les voitures (_shadow_floor)
var interior: Array[Node3D] = []
var cockpit: CarCockpit   # habitacle de la vue cockpit (null tant qu'elle n'a pas servi)


## Monte le véhicule. À appeler avant add_child().
func setup(id: String, p_arena: Arena, color: Color, mode := "classic") -> void:
	type_id = id
	fury = mode == "fury"
	nawak = mode == "nawak"
	res = 3.0 if nawak else (1.0 if fury else CLASSIC_RES)
	_burn_res = HP_RES * (1.0 if nawak or fury else CLASSIC_RES)
	arena = p_arena
	if arena and arena.hull_body:
		add_collision_exception_with(arena.ground_body)      # la caisse a son propre sol ; les roues gardent le vrai (rayons)
	paint_color = color
	var t: Dictionary = VehicleTypes.TYPES[id]
	var m: Dictionary = VehicleTypes.meta(id)
	name = "Car_" + id
	mass_kg = t["mass"]
	wr = t["wr"]
	ww = t["ww"]
	wb = t["wb"]
	# Essieux comme le jeu web (b = cgF·wb) : pour les camions à double essieu arrière,
	# b est le milieu des deux essieux (à -b ± 0,7).
	b = float(t["cgF"]) * wb
	a = wb - b
	wx = m.get("wx", float(t["W"]) * 0.5 - ww * 0.3)
	wxa = Vector2(float(m["wxa"][0]), float(m["wxa"][1])) if m.has("wxa") else Vector2(wx, wx)
	hcg = t["hcg"]
	hc = float(t["ride"]) * 0.7 + float(t["H"]) * 0.5 + float(t["cabH"]) * 0.1
	_hl = float(t["L"]) * 0.5
	hf = _hl
	hr = _hl
	_ax = Vector2(a, b + (float(t.get("tsp", 1.4)) * 0.5 if t.get("tandem", false) else 0.0))
	gears = t["gears"]
	fin = t["fin"]
	tq_max = t["tq"]
	idle = t["idle"]
	red = t["red"]
	grip = t["grip"]
	mud_grip = t["mudGrip"]
	steer_k = t["steer"]
	cd = t["cd"]
	drive_type = t["drive"]
	drv = VehicleTypes.DRV[t["dk"]]
	w_front = t["wf"]
	tq_front = t["tf"]
	rpm_tq = t["rt"]
	rpm_pw = t["rp"]
	tq_pw = t["qp"]
	turbo_lag = t.get("lag", 0.0)
	turbo_dip = t["ld"]
	ev = t.get("ev", false)
	v_max = t["vm"]
	yaw_rate = t["yr"]
	brake_k = t["bk"]
	hb_grip = t["hbk"]
	lift_off = t["lo"]
	tar_grip = t["tg"]
	rear_engine = t.get("eng", "") == "r"
	rev_gear = t["rg"]
	armor = t["armor"]
	rad = Vector2(float(t["L"]), float(t["W"])).length() * 0.5 + 0.05
	rpm = idle

	# Corps rigide : la caisse tourne autour de hc (jeu web), pas du centre de gravité.
	mass = mass_kg
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0.0, hc, 0.0)
	can_sleep = false           # sauf une épave éteinte (_sleep)
	sleeping_state_changed.connect(_on_sleeping)
	# Pas d'amortissement du moteur physique (0,1 par seconde par défaut) : le jeu web n'a que la traînée en v²
	# et la résistance au roulement, déjà calculées ici ; sans cela la voiture accélère moins et moins loin.
	linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	linear_damp = 0.0
	angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	angular_damp = 0.0
	continuous_cd = true
	contact_monitor = true
	max_contacts_reported = 12
	collision_layer = LAYER_CARS
	collision_mask = LAYER_WORLD | LAYER_CARS | LAYER_CAISSE
	_rq.collision_mask = LAYER_WORLD | LAYER_CARS
	_rq.exclude = [get_rid()]
	var pm := PhysicsMaterial.new()
	pm.friction = 0.55          # coque qui frotte (jeu web : 0,55)
	pm.bounce = 0.05
	physics_material_override = pm

	_build_collision(t, m)
	_build_model()
	_build_wheels(t)
	_trim_shadows()
	if Weather.low_sun:
		_shadow_floor(t)
	# Inerties du jeu web (mkBP) : roulis Ir et tangage Ip d'après le haut mesuré de la caisse.
	var L: float = t["L"]
	var W: float = t["W"]
	var top: float = damage._top if damage and damage._top > float(t["ride"]) + 0.3 else float(t["ride"]) + float(t["H"]) + float(t["cabH"])
	var ht := top - float(t["ride"]) * 0.5
	i_roll = mass_kg * (W * W + ht * ht) / 12.0 * 1.25
	i_pitch = mass_kg * (L * L + ht * ht) / 12.0 * 1.1
	inertia = Vector3(i_pitch, mass_kg * (L * L + W * W) / 12.0 * 1.15, i_roll)
	if fury:
		ModeKit.build_fury(self)
		# Peinture mate, rouille et peinture de guerre.
		damage.paint.set_shader_parameter("paint_metallic", 0.3)
		damage.paint.set_shader_parameter("paint_roughness", 0.7)
		damage.paint.set_shader_parameter("clearcoat_amount", 0.0)
		damage.paint.set_shader_parameter("rust_amount", 1.0)
	if Weather.beams:
		CarExtras.beams(self)
	particles = CarFx.new(self)
	add_child(particles)


func _build_collision(t: Dictionary, m: Dictionary) -> void:
	var L: float = t["L"]
	var W: float = t["W"]
	var ride: float = t["ride"]
	var belt: float = ride + float(t["H"])
	if m.has("belt"):
		belt = m["belt"][0]
	var top: float = belt + float(t["cabH"])
	var boxes: Dictionary = m.get("boxes", {})
	# Caisse basse : toute la longueur, du bas de caisse à la ceinture de caisse.
	_add_box(Vector3(W * 0.98, belt - ride - 0.05, L * 0.98), Vector3(0.0, (belt + ride + 0.05) * 0.5, 0.0))
	# Cabine : largeur de cabine, longueur des vitres.
	if m.has("cab") and boxes.has("glass"):
		var cab: Dictionary = m["cab"]
		var g: Array = boxes["glass"]
		top = cab["yt"]
		var z0: float = g[2]
		var z1: float = g[5]
		_add_box(Vector3(float(cab["w"]), top - belt, z1 - z0), Vector3(0.0, (top + belt) * 0.5, (z0 + z1) * 0.5))
	else:
		_add_box(Vector3(W * 0.8, top - belt, L * 0.45), Vector3(0.0, (top + belt) * 0.5, 0.0))
	# Caisson des camions (fourgon) si présent.
	if boxes.has("cargo"):
		var c: Array = boxes["cargo"]
		var size := Vector3(float(c[3]) - float(c[0]), float(c[4]) - belt, float(c[5]) - float(c[2]))
		_add_box(size, Vector3((float(c[0]) + float(c[3])) * 0.5, (float(c[4]) + belt) * 0.5, (float(c[2]) + float(c[5])) * 0.5))


func _add_box(size: Vector3, pos: Vector3) -> void:
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(maxf(size.x, 0.1), maxf(size.y, 0.1), maxf(size.z, 0.1))
	for k in 8:
		_hull.append(pos + box.size * 0.5 * Vector3(1 if k & 1 else -1, 1 if k & 2 else -1, 1 if k & 4 else -1))
	cs.shape = box
	cs.position = pos
	add_child(cs)
	_boxes.append({"cs": cs, "box": box, "z0": pos.z - box.size.z * 0.5, "z1": pos.z + box.size.z * 0.5})


## La zone de contact suit la tôle (jeu web : fit) : cf et cr = recul visible du nez et de la poupe (m, CarDamage.nose).
## Par paliers de CRUSH_STEP : les boîtes ne sont refaites que quelques fois par match, rien entre deux paliers.
## Elles ne passent pas en deçà des roues, qui restent en place. Masse, inertie et centre de gravité inchangés.
func fit_crush(cf: float, cr: float) -> void:
	var nf := minf(_hl, maxf(_hl - snappedf(cf, CRUSH_STEP), _ax.x + wr))
	var nr := minf(_hl, maxf(_hl - snappedf(cr, CRUSH_STEP), _ax.y + wr))
	if is_equal_approx(nf, hf) and is_equal_approx(nr, hr):
		return
	hf = nf
	hr = nr
	for i in _boxes.size():
		var bx: Dictionary = _boxes[i]
		var z0 := z_now(bx["z0"])
		var z1 := z_now(bx["z1"])
		var box: BoxShape3D = bx["box"]
		if is_equal_approx(box.size.z, z1 - z0):
			continue
		box.size = Vector3(box.size.x, box.size.y, maxf(z1 - z0, 0.1))
		var cs: CollisionShape3D = bx["cs"]
		cs.position.z = (z0 + z1) * 0.5
		for k in 8:
			_hull[i * 8 + k].z = z1 if k & 4 else z0
	if is_instance_valid(ram_box):
		ram_box.position.z = float(ram_box.get_meta("z")) + hf - _hl


## Point z de la voiture abîmée -> même endroit sur la voiture neuve : les zones, les roues et les bosses
## (rangées dans le repère de la voiture neuve) ne changent pas quand la boîte de contact raccourcit.
func z_new(z: float) -> float:
	var h := hf if z > 0.0 else hr
	var ax := _ax.x if z > 0.0 else _ax.y
	var s := absf(z)
	if h == _hl or s <= ax:
		return z
	return signf(z) * (maxf(s, _hl) if s >= h else ax + (s - ax) * (_hl - ax) / (h - ax))


## Inverse de z_new : où se trouve maintenant le point z de la voiture neuve.
func z_now(z: float) -> float:
	var h := hf if z > 0.0 else hr
	var ax := _ax.x if z > 0.0 else _ax.y
	var s := absf(z)
	if h == _hl or s <= ax:
		return z
	return signf(z) * (s - _hl + h if s >= _hl else ax + (s - ax) * (h - ax) / (_hl - ax))


## Point du monde dans le repère de la voiture neuve (z_new).
func to_new(p: Vector3) -> Vector3:
	var lp := global_transform.affine_inverse() * p
	lp.z = z_new(lp.z)
	return lp


func _build_model() -> void:
	# xHigh : maillages haute définition (Blender, export XQ=1 : caisse subdivisée, pièces plus fines).
	var path := "res://assets/vehicles/%s.glb" % type_id
	var xq_path := "res://assets/vehicles/xq/%s.glb" % type_id
	if Quality.xq() and ResourceLoader.exists(xq_path):
		path = xq_path
	var scene: PackedScene = load(path)
	model = scene.instantiate()
	add_child(model)
	# Peinture, carrosserie déformable, pièces détachables, vitres (voir car_damage.gd).
	damage = CarDamage.new()
	damage.setup(self, model)
	add_child(damage)
	for n in model.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var parts := String(mi.name).split("__")
		if parts.size() < 3:
			continue
		if parts[0] == "int":
			# Habitacle : visible de l'extérieur en xHigh (jeu web : XQ), dès Standard pour certains (CarDamage.sees_in).
			mi.visible = CarDamage.sees_in(type_id)
			interior.append(mi)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Ombre du soleil : chaque maillage qui projette coûte un appel de dessin de plus à chaque image (une
## trentaine de pièces par voiture, plus de la moitié de la passe d'ombre). Seuls la caisse, la benne des
## camions et les pneus projettent ; vitres, feux, rétros, pare-chocs, panneaux, moteur tiennent dans
## l'ombre de la caisse. Une pièce qui bouge ou s'arrache reprend la sienne (CarDamage._shadow_on, Fx.add_debris).
func _trim_shadows() -> void:
	for n in model.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var bits := String(mi.name).split("__")
		var big := bits.size() >= 3 and bits[0] == "def" and (bits[2] == "paint" or bits[2] == "cargo")
		if not big:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			# Les feux restent visibles de loin (la nuit, ils brillent) ; les autres petites pièces non.
			if bits.size() < 3 or bits[0] != "light":
				lod_range(mi)


## Soleil bas : la lumière entre par la calandre, traverse la caisse (_trim_shadows : le dessous ne projette pas) et
## ressort en tache blanche derrière la voiture. Une boîte à hauteur de plancher, absente de l'image, la retient ;
## mêmes cotes que FLOOR dans docs/index.html.
func _shadow_floor(t: Dictionary) -> void:
	if _floor_mesh == null:
		_floor_mesh = BoxMesh.new()
	var mi := MeshInstance3D.new()
	mi.name = "PlancherOmbre"
	mi.mesh = _floor_mesh
	mi.scale = Vector3(float(t["W"]) * 0.8, 0.5, float(t["L"]) * 0.84)
	mi.position.y = maxf(0.4, float(t["ride"]) + 0.05)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	add_child(mi)


## Détail trop petit pour compter : au-delà de la distance où sa plus grande dimension tombe sous trois
## pixels environ (écran de téléphone, champ de 60°), la pièce n'est plus dessinée : un appel de dessin
## de moins par pièce et par voiture éloignée.
static func lod_range(mi: MeshInstance3D) -> void:
	if mi.mesh == null:
		return
	var sz := mi.mesh.get_aabb().size
	var d := maxf(sz.x, maxf(sz.y, sz.z)) * 110.0
	if d < 70.0:
		mi.visibility_range_end = maxf(d, 14.0)


## Jante propre au véhicule (clé « rim » de vehicle_types) ; vide : jante commune (et toujours en mode Fury).
func rim_own() -> String:
	return "" if fury else String(VehicleTypes.TYPES[type_id].get("rim", ""))


func _build_wheels(t: Dictionary) -> void:
	# Roue du jeu web : pivot (braquage, carrossage) > tournant (pneu, jante, moyeu).
	var rk := float(t.get("rk", 0.6))
	var prof: Array = [] if fury else VehicleTypes.meta(type_id).get("rimp", [])   # jante en relief
	var wm := WheelMesh.parts(wr, ww, rk, rim_own(), prof)
	var tandem: bool = t.get("tandem", false)
	for i in 4:
		var front := i < 2
		var side := 1.0 if i % 2 == 0 else -1.0
		var z := a if front else -b
		var tx := wxa.x if front else wxa.y
		var w := {"x": tx * side, "z": z, "front": front, "side": side, "contact": false, "y": wr, "dist": 0.0,
			"force": 0.0, "pen": -1.0, "sy": -S0, "nodes": [], "tires": []}
		var zs := [z]
		if tandem and not front:
			var th := float(t.get("tsp", 1.4)) * 0.5   # entraxe du tandem (1,4 par défaut)
			zs = [z + th, z - th]
		# Roues arrière jumelées (porteur) : deux pneus côte à côte, écartés de "dual" (entraxe), autour de wx.
		var dxs := [0.0]
		if t.has("dual") and not front:
			dxs = [-float(t["dual"]) * 0.5, float(t["dual"]) * 0.5]
		var spots := []
		for zz in zs:
			for dx in dxs:
				spots.append(Vector2(dx, zz))
		for sp_ in spots:
			var pivot := Node3D.new()
			pivot.position = Vector3(tx * side + side * sp_.x, wr, sp_.y)
			pivot.set_meta("x0", side * sp_.x)
			pivot.set_meta("z0", sp_.y)
			var spn := Node3D.new()
			pivot.add_child(spn)
			var tm := MeshInstance3D.new()
			tm.mesh = wm["tire"]
			spn.add_child(tm)
			var rm := MeshInstance3D.new()
			rm.mesh = wm["rim"]
			rm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			lod_range(rm)
			if fury:
				rm.material_override = CarMats.rim_shiny(true)
			elif not prof.is_empty() and side < 0.0:
				rm.rotation.y = PI     # le côté visible du relief regarde dehors
			spn.add_child(rm)
			if wm.has("disc"):
				# Disque de frein (tourne avec la roue) et étrier (fixe, suit le braquage), vus par les trous.
				var dm := MeshInstance3D.new()
				dm.mesh = wm["disc"]
				dm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				lod_range(dm)
				spn.add_child(dm)
				if not fury:
					var cm := MeshInstance3D.new()
					cm.mesh = wm["caliper"]
					cm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					lod_range(cm)
					var ang := atan2(-0.885, 0.465)
					cm.position = Vector3(0.0, wr * 0.2, -wr * 0.38) * (rk / 0.6)
					cm.rotation.x = ang
					pivot.add_child(cm)
			if wm.has("hub"):
				var hb := MeshInstance3D.new()
				hb.mesh = wm["hub"]
				hb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				lod_range(hb)
				spn.add_child(hb)
			if fury:
				# Pointe de moyeu (Fury) : sur le pivot, elle ne tourne pas.
				var sp := MeshInstance3D.new()
				sp.mesh = _hub_spike()
				sp.position = Vector3(side * (ww * 0.5 + 0.01), 0.0, 0.0)
				sp.rotation.z = -side * PI * 0.5
				pivot.add_child(sp)
			add_child(pivot)
			w["nodes"].append(pivot)
			w["tires"].append(tm)
		wheels.append(w)
		# Moyeu nu (rayon 0,4 wr) : il porte ce coin quand la roue est arrachée (jeu web).
		var hs := CollisionShape3D.new()
		var sph := SphereShape3D.new()
		sph.radius = wr * 0.4
		hs.shape = sph
		hs.position = Vector3(tx * side, wr, z)
		hs.disabled = true
		add_child(hs)
		_hubs.append(hs)
	CarExtras.underbody(self)
	corners = CarCorners.make(self)
	add_child(corners)


static var _spikes := {}


## Pointe de moyeu Fury : cône (r 0,12 wr, h 0,75 wr) vers +Y, posé à sa base.
func _hub_spike() -> ArrayMesh:
	var key := "%.3f" % wr
	if not _spikes.has(key):
		var k := KitMesh.new()
		k.cone(Vector3.ZERO, Vector3.UP, wr * 0.12, 0.0, wr * 0.75, KitMesh.STEEL)
		var m := k.commit()
		m.surface_set_material(0, CarMats.steel())
		_spikes[key] = m
	return _spikes[key]


## Vue cockpit : habitacle détaillé (car_cockpit.gd, créé à la première demande) à la place de
## l'habitacle simple du modèle (visible de l'extérieur si CarDamage.sees_in).
func set_interior_visible(v: bool) -> void:
	if v:
		_sleep(false)              # son épave vue de l'intérieur : elle calcule de nouveau (_doze)
	# Habitacle modelé en vue cockpit (clé hab) : les garnitures de porte du véhicule restent, elles suivent leur porte.
	var own: bool = VehicleTypes.TYPES[type_id].get("hab", false)
	for n in interior:
		n.visible = own and String(n.name).contains("int__porte") if v else CarDamage.sees_in(type_id)
	if v and cockpit == null and model:
		cockpit = CarCockpit.new(self)
		model.add_child(cockpit)
	if cockpit:
		cockpit.set_shown(v)
	if wreck:
		wreck.swap(not v)
	if not fury_frame.is_empty() and is_instance_valid(fury_frame[0]):
		(fury_frame[0] as MeshInstance3D).mesh = fury_frame[2 if v and cockpit else 1]


## Position de l'œil du pilote dans le repère du modèle (vue cockpit).
func eye_position() -> Vector3:
	return CarCockpit.eye(type_id)


## Remet la voiture sur ses roues à l'endroit où elle se trouve (touche R).
func reset_upright() -> void:
	var p := global_position
	var fwd := global_basis.z
	fwd.y = 0.0
	if fwd.length() < 0.1:
		fwd = Vector3.FORWARD
	var y := (arena.height_at(p.x, p.z) if arena else p.y) + 0.6
	global_transform = Transform3D(Basis.looking_at(-fwd.normalized(), Vector3.UP), Vector3(p.x, y, p.z))
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	flip_t = 0.0
	reset_physics_interpolation()


static func _sgn(v: float) -> float:
	return -1.0 if v < 0.0 else 1.0


## Part du couple maxi au régime r (engT du jeu web) : montée jusqu'à rpm_tq, plateau jusqu'à rpm_pw, chute au rupteur ;
## électrique : plein couple dès l'arrêt, puis puissance constante.
func _eng_tq(r: float) -> float:
	if ev:
		return minf(1.0, rpm_tq / maxf(r, 1.0))
	if r < rpm_tq:
		return lerpf(0.62, 1.0, smoothstep(idle, rpm_tq, r))
	if r < rpm_pw:
		return lerpf(1.0, tq_pw, (r - rpm_tq) / (rpm_pw - rpm_tq))
	return tq_pw * lerpf(1.0, 0.75, clampf((r - rpm_pw) / maxf(red - rpm_pw, 1.0), 0.0, 1.0))


func _surf(mm: float, tt: float) -> float:
	# Sol mouillé par la pluie (étape 7) : moins d'adhérence, surtout sur le goudron.
	return lerpf((1.0 - 0.3 * mm) * lerpf(1.0, mud_grip, mm), tar_grip, tt) * grip * (1.0 - Weather.wet * (0.1 + 0.12 * tt))


func _integrate_forces(st: PhysicsDirectBodyState3D) -> void:
	if asleep:
		if st.linear_velocity.length() + st.angular_velocity.length() > REST_V:
			_sleep.call_deferred(false)
		else:
			st.linear_velocity = Vector3.ZERO     # pas de glissade imperceptible dans une pente : le corps se rendort
			st.angular_velocity = Vector3.ZERO
	if sunk >= 0:
		return                     # dans la lave : VolcanPits la fait couler
	if remote:
		_net_follow(st)
		return
	if drowned:
		_sink(st)
		return
	var dt := st.step
	var xf := st.transform
	var up := xf.basis.y
	var origin := xf.origin
	var com := origin + st.center_of_mass
	var lv := st.linear_velocity
	var av := st.angular_velocity
	var m := mass_kg
	var space := st.get_space_state()
	var wf := clampf((up.y - 0.3) / 0.25, 0.0, 1.0)   # roues inefficaces quand la voiture est couchée
	_collect_contacts(st)
	# Le feu moteur ronge le moteur (jeu web : 0,45 PV/s).
	if alive and damage and sim_t < damage._ef_t and shield_t <= 0.0:
		hp -= 0.45 * dt / _burn_res

	# ---------------------------------------------------------- suspension (un rayon par roue)
	var ytop := wr + RAY_UP
	var k_a := m * G / (2.0 * S0 * wb)
	# Effet « basse vitesse » (1 jusqu'à 40 km/h, 0 à partir de 68 km/h) ; la sangle ne tient que la caisse à l'endroit.
	var low := 1.0 - smoothstep(LOW_V0, LOW_V1, Vector2(lv.x, lv.z).length())
	var stop_t := lerpf(STOP_HI, STOP_LO, low)
	var stop_k := lerpf(STOPK_HI, STOPK_LO, low)
	var tether := (0.0 if jump_t > 0.0 else TETHER_K) * low * clampf((up.y - 0.8) / 0.12, 0.0, 1.0) * wf   # lâchée pendant le super saut
	var fw_sum := 0.0
	var nf := 0.0
	var nr := 0.0
	var n_sum := Vector3.ZERO
	for i in 4:
		var w: Dictionary = wheels[i]
		var front: bool = w["front"]
		var from := xf * Vector3(w["x"], ytop, w["z"])
		var to := from - up * (ytop + S0 + TETHER_R)
		w["contact"] = false
		w["pen"] = -1.0
		if lost[i] or wf <= 0.0:
			continue
		_rq.from = from
		_rq.to = to
		var hit := space.intersect_ray(_rq)
		if hit.is_empty():
			continue
		var hp_pos: Vector3 = hit["position"]
		var dist := from.distance_to(hp_pos)
		if arena and hit["collider"] == arena.ground_body:
			# Ornières du match (gWh du jeu web) ; aucune sur les pierres de Pacific Fury.
			dist += arena.rut_at(hp_pos.x, hp_pos.z) * (1.0 - clampf(CoteData.bosse(hp_pos.x, hp_pos.z) / 0.06, 0.0, 1.0) if arena.kind == Arena.COTE else 1.0)
		# Pneu à plat (0,2 wr) ou arraché (0,4 wr) : ce coin de la caisse s'affaisse (jeu web : fo).
		var fo := wr * (0.2 if tf[i] == 1 else (0.4 if tf[i] == 2 else 0.0))
		var pen := ytop - dist + S0 - fo
		w["pen"] = pen
		var kk := k_a * (b if front else a)
		var vpy := (lv + av.cross(hp_pos - com)).dot(up)
		if pen < 0.0:
			# Au-delà de la détente normale : la sangle tire la caisse vers le sol (jamais vers le haut).
			var f_t := kk * (pen - 0.085 * vpy) * tether
			if f_t < 0.0:
				st.apply_force(up * f_t, hp_pos - origin)
			continue
		var f := kk * (pen - 0.085 * vpy)
		if pen > S0 + stop_t:
			f += kk * stop_k * (pen - S0 - stop_t) - kk * STOPD_LO * low * vpy
		if f <= 0.0:
			continue
		f *= wf
		st.apply_force(up * f, hp_pos - origin)
		w["contact"] = true
		fw_sum += f
		n_sum += Vector3(hit["normal"]) * f
		if front:
			nf += f
		else:
			nr += f
	gnd = clampf(fw_sum / (m * G), 0.0, 1.3)
	# Charges des essieux du jeu web : poids réparti selon le centre de gravité, plus le transfert
	# de charge de l'accélération (plafonné à 28 %), sur l'appui total des ressorts.
	var n_all := m * G * gnd
	var dn := clampf(m * _ax_l * hcg / wb, -n_all * 0.28, n_all * 0.28)
	nf = n_all * b / wb - dn
	nr = n_all * a / wb + dn
	var air := gnd < 0.05
	in_air = air
	# Réception d'un saut : grosse chute = dégâts (Car.land du jeu web).
	if air:
		_air_t += dt
		_vy_min = minf(_vy_min, lv.y)
	else:
		if _air_t > 0.2 and -_vy_min > 4.5:
			land.call_deferred(-_vy_min)
		_air_t = 0.0
		_vy_min = 0.0

	# ---------------------------------------------------------- repère au sol
	var gup := n_sum.normalized() if fw_sum > 0.0 else Vector3.UP
	var fw := (xf.basis.z - gup * xf.basis.z.dot(gup)).normalized()
	var rg := fw.cross(gup)      # droite du véhicule
	var vf := lv.dot(fw)
	var vr := lv.dot(rg)
	var spd := absf(vf)
	var yaw := av.dot(gup)
	speed = vf
	var flipped := up.y < 0.35
	var act := alive and not flipped and not hold

	# ---------------------------------------------------------- direction
	var st_q := yaw_rate * 1.17 * dt
	steer += clampf((in_steer if act else 0.0) - steer, -st_q, st_q)
	var wd_f := maxf(wd[0], wd[1]) / 100.0
	var max_st := steer_k * 1.2 * (0.62 + 0.38 / (1.0 + spd * 0.035)) * (1.0 - wd_f * 0.45)
	var tfp: Array = VehicleTypes.TFP
	var pull: float = ((wd[1] - wd[0]) / 100.0 * 0.06 + (tfp[tf[1]] - tfp[tf[0]]) * 0.04 + (tfp[tf[3]] - tfp[tf[2]]) * 0.02) * minf(1.0, spd / 3.0)
	delta = steer * max_st + pull + _bent_pull() * minf(1.0, spd / 3.0)

	# ---------------------------------------------------------- adhérence selon le sol
	var p_f := origin + fw * a
	var p_r := origin - fw * b
	var m_f := arena.mud_at(p_f.x, p_f.z) if arena else 0.0
	var m_r := arena.mud_at(p_r.x, p_r.z) if arena else 0.0
	var t_f := arena.tar_at(p_f.x, p_f.z) if arena else 1.0
	var t_r := arena.tar_at(p_r.x, p_r.z) if arena else 1.0
	var i_f := arena.ice_at(p_f.x, p_f.z) if arena else 0.0
	var i_r := arena.ice_at(p_r.x, p_r.z) if arena else 0.0
	mud = (m_f + m_r) * 0.5
	tar = (t_f + t_r) * 0.5
	ice = (i_f + i_r) * 0.5
	# Pacific Fury : l'eau freine et fait perdre de l'adhérence, d'autant plus qu'elle est profonde (ctWa du jeu web).
	var w_f := 0.0
	var w_r := 0.0
	if arena and arena.kind == Arena.COTE:
		w_f = clampf(CoteEau.depth(p_f.x, p_f.z, arena.height_at(p_f.x, p_f.z)), 0.0, 0.8)
		w_r = clampf(CoteEau.depth(p_r.x, p_r.z, arena.height_at(p_r.x, p_r.z)), 0.0, 0.8)
	water = (w_f + w_r) * 0.5
	var eau_k := minf(1.0, spd / 4.0)          # à l'arrêt, presque rien : une voiture privée d'une roue doit pouvoir repartir
	var eau_g := 0.15 + 0.25 * eau_k
	var tfk: Array = VehicleTypes.TFK
	# Flaque d'huile (Nawak) : la voiture part en glissade en y entrant.
	wet = Nawak.inst.wet_at(origin.x, origin.z) if (nawak and Nawak.inst) else 0.0
	var air0 := gnd < 0.05
	if wet > 0.5 and not _in_pud and not air0:
		_in_pud = true
		Sound.play_at.call_deferred("splash", origin, 0.8)
		av += up * (-1.0 if randf() < 0.5 else 1.0) * (1.2 + absf(lv.dot(xf.basis.z)) * 0.07)
	elif wet < 0.1:
		_in_pud = false
	var oil := 1.0 - 0.72 * wet
	var mu_f: float = oil * (1.0 - eau_g * smoothstep(0.02, 0.3, w_f)) * _surf(m_f, t_f) * (1.0 - ICE_SLIP * i_f) * (0.5 if (lost[0] or lost[1]) else 1.0) * (tfk[tf[0]] + tfk[tf[1]]) * 0.5
	var mu_r: float = oil * (1.0 - eau_g * smoothstep(0.02, 0.3, w_r)) * _surf(m_r, t_r) * (1.0 - ICE_SLIP * i_r) * (0.5 if (lost[2] or lost[3]) else 1.0) * (tfk[tf[2]] + tfk[tf[3]]) * 0.5
	var n_tot := nf + nr

	# ---------------------------------------------------------- moteur et boîte automatique
	var thr := in_thr if act else 0.0
	var brk := in_brk if act else 0.0
	if gear > 0:
		if brk > 0.1 and thr < 0.1 and vf < 0.7:
			gear = -1
	elif thr > 0.1 and vf > -0.7:
		gear = 1
	var drive := thr if gear > 0 else brk
	var brake := brk if gear > 0 else thr
	var ratio: float = (float(gears[gear - 1]) if gear > 0 else rev_gear) * fin
	var rpm_w := spd / wr * ratio * 9.549
	shift_t -= dt
	if act and gear > 0 and shift_t <= 0.0:
		if rpm_w > red * 0.92 and gear < gears.size() and drive > 0.3:
			gear += 1
			shift_t = 0.14
		elif gear > 1 and rpm_w < red * 0.42:
			gear -= 1
			shift_t = 0.1
	mis_t -= dt
	if alive and hp < 35.0 and randf() < dt * (35.0 - hp) / 35.0 * 3.0:
		mis_t = randf_range(0.06, 0.2)
	var mis := mis_t > 0.0
	var slip1 := absi(gear) == 1 and rpm_w < idle * 1.7
	var tgt := 0.0
	if not alive:
		tgt = 0.0
	elif ev:
		tgt = maxf(idle, rpm_w * (1.0 + spin * 0.45))
	elif hold or air:
		# Compte à rebours : on fait ronfler le moteur sur place (jeu web).
		tgt = idle + (in_thr if hold else drive) * (red * 0.86 - idle)
	else:
		tgt = maxf(rpm_w * (1.0 + spin * 0.45), (idle + drive * (red * 0.55 - idle)) if slip1 else idle)
	if tgt > red:
		tgt = red * (0.96 + randf() * 0.04)
	var rate := (14.0 if alive else 2.0) if tgt > rpm else (8.0 if alive else 1.4)
	rpm += (tgt - rpm) * (1.0 - exp(-dt * rate))
	if turbo_lag > 0.0:
		boost += ((1.0 if drive > 0.4 else 0.0) - boost) * (1.0 - exp(-dt / (turbo_lag if drive > 0.4 else 0.35)))
	var torque: float = tq_max * _eng_tq(rpm) * (1.0 - turbo_dip * (1.0 - boost)) * (0.45 + 0.55 * clampf(hp / 100.0, 0.0, 1.0)) \
		* (1.0 - zd[1] / 100.0 * drv["r"] - zd[0] / 100.0 * drv["f"]) * (0.12 if mis else 1.0) * pw
	var f_d := 0.0
	if act and not air:
		f_d = torque * ratio * 0.85 / wr * drive * (0.35 if shift_t > 0.0 else 1.0) * (1.0 if gear > 0 else -1.0)
	if rpm_w > red * 1.01 or (ev and gear < 0 and spd > 14.0):
		f_d = 0.0
	f_d *= clampf((v_max * 1.02 - spd * 3.6) / (v_max * 0.05), 0.0, 1.0)
	engine_load = drive * (0.3 if shift_t > 0.0 else 1.0) * (0.0 if mis else 1.0) if act else (in_thr if hold and alive else 0.0)

	# ---------------------------------------------------------- traction, freinage
	# Motricité : chaque essieu moteur passe ce que permet sa charge (w_front, transfert de l'accélération) ;
	# à quatre roues motrices, l'excédent d'un essieu va à l'autre.
	var cap_fl := mu_f * nf
	var cap_rl := mu_r * nr
	var wd_sum: float = wd[0] + wd[1] + wd[2] + wd[3]
	var k_fr := maxf(1.0, 1.15 * mu_f * (n_all * w_front - dn) * (1.0 - 0.0015 * (wd[0] + wd[1])))
	var k_rr := maxf(1.0, 1.15 * mu_r * (n_all * (1.0 - w_front) + dn) * (1.0 - 0.0015 * (wd[2] + wd[3])))
	var dem := absf(f_d) / ((k_fr if tq_front > 0.0 else 0.0) + (k_rr if tq_front < 1.0 else 0.0))
	var sg := _sgn(f_d)
	var d_f := absf(f_d) * tq_front
	var d_r := absf(f_d) - d_f
	spin += (clampf((dem - 1.0) * 1.4, 0.0, 2.0) * gnd - spin) * (1.0 - exp(-dt * 5.0))
	if tq_front > 0.0 and tq_front < 1.0:
		var q := clampf(d_f - k_fr * 0.92, 0.0, maxf(0.0, k_rr * 0.92 - d_r)) - clampf(d_r - k_rr * 0.92, 0.0, maxf(0.0, k_fr * 0.92 - d_f))
		d_f -= q
		d_r += q
	if d_f > k_fr:
		d_f = k_fr * 0.92 + (d_f - k_fr) * 0.12
	if d_r > k_rr:
		d_r = k_rr * 0.92 + (d_r - k_rr) * 0.12
	var s_f := sqrt(maxf(0.12, 1.0 - pow(d_f / k_fr, 2.0)))    # adhérence latérale restante de l'essieu avant
	var s_r := sqrt(maxf(0.12, 1.0 - pow(d_r / k_rr, 2.0)))    # et de l'essieu arrière
	var fx_f := d_f * sg
	var fx_r := d_r * sg
	var f_a := 0.0
	if brake > 0.0 and not air:
		var ft := (cap_fl + cap_rl) * 0.6 * brake_k * brake
		var fm := m * 7.5 * brake_k * brake * (1.0 - ice * ICE_BRAKE)
		var k := minf(1.0, spd * m / dt * 0.8 / (ft + fm))
		var fb := -_sgn(vf) * ft * k
		fx_f += fb * 0.6
		fx_r += fb * 0.4
		f_a = -_sgn(vf) * fm * k
	var hbk := 1.0
	if act and in_hb:
		hbk = hb_grip
		fx_r += -_sgn(vf) * minf(cap_rl * 0.75, spd * m / dt * 0.4)
	if not alive:
		fx_r += -_sgn(vf) * minf(cap_rl * 0.45, spd * m / dt * 0.5)
	var lost_n := 0
	var tfr: Array = VehicleTypes.TFR
	var tfr_sum: float = tfr[tf[0]] + tfr[tf[1]] + tfr[tf[2]] + tfr[tf[3]]
	for l in lost:
		if l:
			lost_n += 1
	var crr := 0.016 + 0.055 * mud + wd_sum / 400.0 * 0.04 + lost_n * 0.16 + tfr_sum + 0.12 * water * eau_k
	var f_l := -crr * n_tot * clampf(vf / 0.6, -1.0, 1.0) - 0.058 * water * m * minf(1.0, gnd) * vf * spd + f_a
	if act and drive < 0.05:
		f_l += -vf * m * 0.3 * gnd * (1.0 - ice * ICE_BRAKE)   # frein moteur
	var f_o := f_l - cd * vf * spd

	# ---------------------------------------------------------- forces latérales des pneus
	var cdl := cos(delta)
	var sdl := sin(delta)
	var fw_w := fw * cdl + rg * sdl
	var rg_w := rg * cdl - fw * sdl
	var v_f := lv + av.cross(p_f - com)
	var v_r := lv + av.cross(p_r - com)
	var vlat_f := v_f.dot(rg_w)
	var vlon_f := v_f.dot(fw_w)
	var vr_r := v_r.dot(rg)
	var cap_f := cap_fl * sqrt(maxf(0.12, 1.0 - pow(fx_f / k_fr, 2.0))) * 1.2 + gnd
	var cap_r := cap_rl * sqrt(maxf(0.12, 1.0 - pow(fx_r / k_rr, 2.0))) * hbk * 1.2 + gnd
	var fy_f := clampf(-nf * 13.0 * atan(vlat_f / maxf(absf(vlon_f), 3.0)), -cap_f, cap_f)
	var fy_r := clampf(-nr * 14.0 * atan(vr_r / maxf(spd, 3.0)), -cap_r, cap_r)
	slip_r = vr_r * gnd

	# Les forces des pneus passent à la hauteur du centre de rotation (elles ne font que tourner
	# la voiture sur elle-même) ; leur bras de levier au sol (0,55 hc) fait rouler et tanguer la
	# caisse, avec une accélération plafonnée à 1,05 G (jeu web, vert).
	var lift := up * hc
	var f_front := fw_w * fx_f + rg_w * fy_f
	var f_rear := fw * fx_r + rg * fy_r
	if nf > 0.0:
		st.apply_force(f_front, p_f + lift - origin)
	if nr > 0.0:
		st.apply_force(f_rear, p_r + lift - origin)
	var lat := -vr * absf(vr) * cd * 2.0
	st.apply_central_force(fw * f_o + rg * lat)
	# Pente : le jeu web n'en garde que 90 %.
	var g_t := Vector3.DOWN - gup * Vector3.DOWN.dot(gup)
	st.apply_central_force(-g_t * m * G * 0.1 * minf(gnd, 1.0))
	# Accélérations filtrées pour le mouvement de la caisse (axL, ayX du jeu web).
	var f_pl := fw_w * fx_f + rg_w * fy_f + fw * (fx_r + f_o) + rg * (fy_r + lat)
	var k_f := 1.0 - pow(0.92, dt * 120.0)     # 0,08 par pas à 120 Hz (jeu web), quelle que soit la cadence
	_ax_l += (f_pl.dot(fw) / m - _ax_l) * k_f
	_ay_x += (-f_pl.dot(rg) / m - _ay_x) * k_f
	# Turbo (Nawak) : forte poussée vers l'avant tant que les roues touchent le sol.
	if turbo > 0.0 and not air:
		lv += fw * 12.0 * dt

	# ---------------------------------------------------------- aides arcade (comme le jeu web)
	# Le lacet suit la trajectoire imposée par le braquage, plus ou moins vite selon l'adhérence.
	# Caractère : l'avant qui tire élargit, l'arrière qui pousse resserre et glisse, le lever de pied fait rentrer
	# le nez (surtout traction et moteur arrière), un 4x4 bloqué tourne moins court sur goudron.
	var lifted := act and gear > 0 and drive < 0.05 and brake < 0.1 and vf > 3.0
	if act and not air and not in_hb and spd > 1.0:
		var mu := (mu_f + mu_r) * 0.5
		var ba := 1.0
		if gear > 0 and vf > 0.0:
			ba += -0.34 * (1.0 - s_f) + 0.05 * (1.0 - s_r) + (lift_off if lifted else 0.0) - (0.08 * tar if tar_grip < 1.3 else 0.0)
		var w_max := mu * G * 1.7 * ba * (1.0 + ice * ICE_YAW) / maxf(spd, 2.5)
		var w_k := clampf(-vf * tan(delta) / wb * ba, -w_max, w_max)
		# Sur la glace, la dérive tenue plafonne vers 45° : au-delà, le volant ne la creuse plus (pas de tête-à-queue subi).
		var v_s := lv.dot(rg)
		if ice > 0.0 and w_k * v_s > 0.0:
			w_k *= 1.0 - ice * smoothstep(0.5, 0.95, atan2(absf(v_s), absf(vf)))
		var er := absf(w_k - yaw)
		var ny := yaw + (w_k - yaw) * minf(1.0, dt * yaw_rate * (1.0 - 0.8 * wet) * (1.0 - ice * ICE_LAZY) * clampf(1.4 - er * 0.3, 0.25, 1.0) * (1.0 - stun * 0.85))
		av += gup * (ny - yaw)
		yaw = ny
	# La glissade latérale s'amortit (moins dans la boue, plus sur le goudron, moins si sonnée).
	stun = maxf(0.0, stun - dt * 1.6)
	var f_k := Vector3.ZERO
	if not air and not (act and in_hb):
		var v2 := lv.dot(rg)
		var k2 := (1.0 - exp(-dt * (4.5 if act else 2.5) * (1.0 - 0.85 * wet) * (1.0 - mud * 0.45) * (1.0 + tar * 0.4) * (1.0 - ice * ICE_DRIFT) * (1.0 - 0.55 * (1.0 - s_r)) * (0.75 if lifted and rear_engine else 1.0) * (1.0 - stun * 0.7))) * minf(1.0, gnd)
		lv -= rg * v2 * k2
		f_k = -rg * v2 * k2 * m / dt
	av -= gup * yaw * (0.1 if air else 0.35) * dt

	# ---------------------------------------------------------- roulis et tangage (vert du jeu web)
	if fw_sum > 0.0:
		var f_t := f_front + f_rear + fw * f_l + f_k
		var al := f_t.length() / m
		if al > G * 1.05:
			f_t *= G * 1.05 / al
		st.apply_torque(Vector3(0.0, -hc * ROLL_K * up.y, 0.0).cross(f_t))
	# Croche-pied : en glissade latérale rapide sur sol meuble, les pneus accrochent et la
	# voiture part en tonneau.
	var soft := clampf(mud + (1.0 - tar) * 0.25, 0.0, 1.0) * (1.0 - ice)
	var trip := _sgn(vr) * m * G * TRIP_K * soft * clampf((absf(vr) - 4.0) / 8.0, 0.0, 1.0) * hc * minf(1.0, gnd)
	if trip != 0.0:
		st.apply_torque(xf.basis.z * trip)
	# En l'air (ni roue ni caisse au sol) : frein et accélérateur font piquer ou cabrer.
	if fw_sum <= 0.0 and not _body_gnd and act:
		av += xf.basis.x * (in_brk - in_thr) * 1.4 * dt

	# ---------------------------------------------------------- commissaires : remise sur les roues
	# Voiture couchée ou sur le toit, posée au sol, presque arrêtée : au bout de 2 s on la pousse
	# en roulis et en tangage jusqu'à ce qu'elle retombe sur ses roues (jeu web).
	var bz := xf.basis.z
	var bx := xf.basis.x
	var rl := atan2(bx.y, up.y)                  # roulis (> 0 : le toit part à droite)
	var pit := asin(clampf(-bz.y, -1.0, 1.0))  # tangage (> 0 : nez en bas)
	var rw := av.dot(bz)
	var pq := av.dot(bx)
	if flip_t > 2.0 or (flipped and alive and _body_gnd and Vector2(lv.x, lv.z).length() < 3.0 and absf(rw) < 1.5):
		flip_t += dt
	elif up.y > 0.6:
		flip_t = 0.0
	if flip_t > 2.0 and up.y > 0.9:
		flip_t = 0.0
	if flip_t > 2.0:
		var t0: Dictionary = VehicleTypes.TYPES[type_id]
		# Sens du roulis choisi une fois (sur le toit, rl hésite entre +π et -π).
		if _mr_sd == 0.0:
			_mr_sd = -_sgn(rl)
		if absf(rl) > 0.35:
			_mr_w = clampf(_mr_w + _mr_sd * m * G * (float(t0["W"]) * 0.5 + 0.3) * 1.7 / i_roll * dt, -2.4, 2.4)
		if absf(pit) > 0.45:
			_mr_q = clampf(_mr_q - _sgn(pit) * m * G * float(t0["L"]) * 0.3 * 1.5 / i_pitch * dt, -2.0, 2.0)
		var w := bz * _mr_w + bx * _mr_q
		# Le jeu web tourne autour du centre et laisse ses points de coque, élastiques, soulever la
		# caisse ; ici la caisse est rigide : on la fait pivoter sur le coin qui appuie au sol, côté
		# du basculement, puis on la remonte si un autre coin passerait sous le sol.
		# Les commissaires ralentissent en approchant des roues : la voiture se repose en douceur
		# au lieu de basculer de l'autre côté.
		w *= clampf((1.0 - up.y) / 0.35, 0.3, 1.0)
		var ang := w.length() * dt
		var best := Vector3.ZERO
		if ang > 1e-6:
			var n := _hull.size()
			var ds := PackedVector3Array()
			ds.resize(n)
			var y0 := INF
			for k in n:
				ds[k] = origin + xf.basis * _hull[k] - com
				y0 = minf(y0, ds[k].y)
			var vy_min := INF
			for k in n:
				if ds[k].y < y0 + 0.06:
					var vy := w.cross(ds[k]).y
					if vy < vy_min:
						vy_min = vy
						best = ds[k]
			var rot := Basis(w.normalized(), ang)
			var y1 := INF
			for k in n:
				y1 = minf(y1, (best + rot * (ds[k] - best)).y)
			var pv := com + best
			var c2 := pv + rot * (com - pv) + Vector3.UP * maxf(0.0, y0 - y1)
			st.transform = Transform3D(rot * xf.basis, c2 - rot * (xf.basis * center_of_mass))
		_mr_v = w.cross(-best)
		_mr_av = w
		lv = Vector3.ZERO           # la caisse est portée le temps de la manœuvre
		av = Vector3.ZERO
	elif _mr_av != Vector3.ZERO:
		# Fin de la poussée : la voiture garde son élan et retombe sur ses roues.
		lv = _mr_v
		av = _mr_av
		_mr_v = Vector3.ZERO
		_mr_av = Vector3.ZERO
		_mr_w = 0.0
		_mr_q = 0.0
		_mr_sd = 0.0

	# Compte à rebours : la voiture reste sur place.
	if hold and not air:
		lv.x *= exp(-dt * 8.0)
		lv.z *= exp(-dt * 8.0)

	# Moteur écrasé (zone avant au-delà de 80) : il perd peu à peu ses PV.
	if alive and zd[0] > 80.0 and shield_t <= 0.0:
		hp -= dt * 0.4 * (zd[0] - 80.0) / 20.0 / _burn_res

	st.linear_velocity = lv
	st.angular_velocity = av
	_pre_lv2 = _pre_lv
	_pre_av2 = _pre_av
	_pre_lv = lv
	_pre_av = av


## Relève les contacts de la carrosserie (autres voitures, mur, sol) pour main.gd.
func _collect_contacts(st: PhysicsDirectBodyState3D) -> void:
	contacts.clear()
	hit_lv = _pre_lv
	hit_av = _pre_av
	hit_lv2 = _pre_lv2
	hit_av2 = _pre_av2
	var by_obj := {}
	for i in st.get_contact_count():
		var obj := st.get_contact_collider_object(i)
		if obj == null:
			continue
		var id := obj.get_instance_id()
		var pos := st.get_contact_local_position(i)
		var nrm := st.get_contact_local_normal(i)
		if by_obj.has(id):
			var c: Dictionary = by_obj[id]
			c["pos"] += pos
			c["normal"] += nrm
			c["n"] += 1
		else:
			by_obj[id] = {"other": obj, "pos": pos, "normal": nrm, "n": 1, "new": not _cids.has(id)}
	_cids = {}
	for id in by_obj:
		_cids[id] = true
	_body_gnd = false
	for c in by_obj.values():
		c["pos"] /= float(c["n"])
		contacts.append(c)
		var o: Object = c["other"]
		if not (o is RigidBody3D) and absf((c["normal"] as Vector3).normalized().y) > 0.5:
			_body_gnd = true
			_body_pt = c["pos"]


func _physics_process(dt: float) -> void:
	if drowned and drown_time() > FELL_T:
		visible = false            # sous la glace, l'eau la cache : ni dessin ni calcul jusqu'à la fin de la partie
		cool()                     # gyrophares, faisceaux et toupie arrêtés aussi
		_sleep(true)
		return
	if cold and not drowned and sunk < 0 and _doze(dt):
		return
	_wheels_vis(dt)
	_body_vis(dt)
	# Tonneau (roulis au-delà de 1,75 rad) : le public applaudit, sauf au match des menus.
	var bb := global_basis
	var ar := absf(atan2(bb.x.y, bb.y.y))
	if ar > 1.75 and _rl_a <= 1.75 and sim_t - _tn_t > 2.5:
		_tn_t = sim_t
		if not demo and arena:
			arena.cheer(0.7)
	_rl_a = ar
	# La caisse frotte sur le goudron : étincelles (vert du jeu web).
	var hs := Vector2(linear_velocity.x, linear_velocity.z).length()
	if _body_gnd and hs > 2.0 and tar > 0.4 and Fx.inst and randf() < dt * hs * 2.0:
		var v := linear_velocity
		Fx.inst.spark.emit(_body_pt, Vector3(-v.x * 0.3 + randf_range(-1.0, 1.0), randf_range(1.0, 3.0), -v.z * 0.3 + randf_range(-1.0, 1.0)),
			randf_range(0.2, 0.4), randf_range(0.05, 0.09), 0.0, Color(1.0, 0.7, 0.3, 1.0), 9.8)
	# Feux stop (HQ) : ×2,8 quand on freine en marche avant (Car.emit du jeu web).
	if alive and damage and damage.tail_mat:
		var br := not remote and in_brk > 0.1 and gear > 0 and Vector2(linear_velocity.x, linear_velocity.z).length() > 1.0
		damage.tail_mat.emission_energy_multiplier = CarMats.tail_energy(br)
	# La boue salit peu à peu la carrosserie (jeu web : this.dirt).
	if alive and mud > 0.0:
		dirt = minf(1.0, dirt + dt * 1.8 * (Vector2(linear_velocity.x, linear_velocity.z).length() * mud * 0.004 + spin * mud * 0.03))
	if damage and absf(dirt - _dirt_sent) > 0.01:
		if _dirt_sent <= 0.0 and arena and arena.kind == Arena.ALASKA:
			# Alaska : la « boue » est de la neige ; elle colle en blanc bleuté au bas de caisse, les vitres restent nettes.
			damage.paint.set_shader_parameter("dirt_col", Vector3(0.80, 0.85, 0.93))
		_dirt_sent = dirt
		damage.paint.set_shader_parameter("dirt", dirt)
		if not (arena and arena.kind == Arena.ALASKA):
			damage.glass_set("dirt", dirt)
	if Fx.inst and (fury or nawak):
		_mode_fx(dt)
	# Gerbes d'eau derrière les roues sur le goudron mouillé (étape 7 ; HQ comme le jeu web).
	if Fx.inst and alive and Quality.hq() and Weather.wet > 0.3 and tar > 0.3 and gnd > 0.05:
		var spd := Vector2(linear_velocity.x, linear_velocity.z).length()
		if spd > 6.0 and randf() < dt * spd * 1.4:
			var t: Dictionary = VehicleTypes.TYPES[type_id]
			var v := linear_velocity
			Fx.inst.smoke.emit(global_transform * Vector3(randf_range(-1.0, 1.0) * float(t["W"]) * 0.4, 0.15, -b),
				Vector3(v.x * 0.35 + randf_range(-1.0, 1.0), randf_range(0.6, 1.6), v.z * 0.35 + randf_range(-1.0, 1.0)),
				randf_range(0.4, 0.7), randf_range(0.3, 0.5), 1.6, Color(0.85, 0.88, 0.92, 0.22 * Weather.wet), 3.0)


# ================================================================ épave éteinte

## Le feu fini (CarDamage._emit) : plus de fumée ni de lueur, seules la caisse et les roues gardent leur ombre, et l'épave
## peut s'endormir. Car.cool du jeu web.
func cool() -> void:
	if cold:
		return
	cold = true
	for n in model.find_children("*", "MeshInstance3D", true, false):
		var bits := String(n.name).split("__")
		if not (bits.size() >= 3 and bits[0] == "def" and (bits[2] == "paint" or bits[2] == "cargo")) and not n.get_parent() is CarLot:
			(n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Gyrophares, faisceaux et toupie : arrêtés depuis l'élimination, plus rien à calculer.
	for n in model.find_children("*", "Node3D", true, false):
		if n is CarExtras.Flash or n is CarExtras.Beams or n is CarExtras.Drum:
			n.set_process(false)
	if lot:
		lot.poke(0.05 if fell_t >= 0.0 else CarLot.LATE)


## Épave éteinte au repos depuis REST_T secondes : elle s'endort. Vrai si elle dort.
func _doze(dt: float) -> bool:
	if asleep:
		return true
	var v := linear_velocity.length() + angular_velocity.length()
	var down := fell_t >= 0.0      # au fond du gouffre : endormie dès qu'elle ne roule plus vraiment, 2 s plus tard au pire
	var late := down and sim_t - fell_t > FELL_T + 2.0
	_still = _still + dt if v < REST_V else 0.0
	var busy := (cockpit != null and cockpit.visible) or (lot != null and not lot.settled() and not late and _still < REST_MAX)
	_rest = _rest + dt if (late or v < (2.0 if down else REST_V)) and not busy else 0.0
	if _rest < (0.01 if down else REST_T):
		return false
	_sleep(true)
	return true


## Sommeil : ni physique, ni animation, ni suivi des pièces ; l'épave reste dessinée et solide. Le moteur physique la
## réactive au premier contact ; elle ne se réveille que si elle bouge (_integrate_forces), hurt, tire et lose_wheel aussi.
func _sleep(on: bool) -> void:
	if asleep == on:
		return
	_rest = 0.0
	_still = 0.0
	if on:
		figee = Quality.mobile() and fell_t < 0.0 and not drowned
		contacts.clear()
		if corners:
			corners.update(true)
		if lot:
			lot.rest()
		linear_velocity = Vector3.ZERO
		angular_velocity = Vector3.ZERO
		hit_lv = Vector3.ZERO
		hit_av = Vector3.ZERO
	asleep = on
	if corners:
		corners.visibility_range_end = (24.0 if Quality.level() == 0 else CarCorners.FAR) if on else 0.0
	for n: Node in [self, damage, particles, lot]:
		if n:
			n.set_physics_process(not on and n != lot)
			n.set_process(not on and n != self)
	can_sleep = on
	sleeping = on
	freeze = figee or on and (fell_t >= 0.0 or drowned)     # au fond du gouffre ou du lac : figée, pour ne pas glisser


## Rend sa liberté à une épave figée pour de bon : le sol s'ouvre sous elle, ou son ordinateur la déplace.
func unfix() -> void:
	if figee:
		figee = false
		linear_velocity = Vector3.ZERO       # un souffle reçu entre-temps ne compte pas
		angular_velocity = Vector3.ZERO
	_sleep(false)


## Le moteur physique rendort une épave qu'une voiture touchait sans la déplacer : plus de contact à traiter.
func _on_sleeping() -> void:
	if asleep and sleeping:
		contacts.clear()


## Roues (Car.vis du jeu web) : débattement lissé, braquage, carrossage d'une jante tordue,
## rotation avec le patinage visible quand on accélère sur place.
func _wheels_vis(dt: float) -> void:
	var spin_v := spin * 14.0 * (in_thr if gear > 0 else -in_brk) if alive else 0.0
	_wa = wrapf(_wa + (speed / wr + spin_v) * dt, -PI, PI)
	var kq := minf(1.0, dt * 30.0)
	for i in wheels.size():
		var w: Dictionary = wheels[i]
		if lost[i]:
			for pivot in w["nodes"]:
				(pivot as Node3D).visible = false
			continue
		var pen: float = w["pen"]
		# Rayon sans sol : détente maximale ; sol dans la course de la sangle : la roue le suit un peu plus bas.
		var tq := -S0 if pen <= -0.99 else clampf(pen - S0, -S0 - 0.12, 0.14)
		var sy: float = w["sy"] + (tq - float(w["sy"])) * kq
		w["sy"] = sy
		var dm: float = wd[i]
		var cam := -float(w["side"]) * (dm - 45.0) / 55.0 * 0.26 if dm > 45.0 else 0.0
		# Train tordu par les chocs (car_damage.gd) : pincement et carrossage en plus.
		cam += float(w.get("camb", 0.0))
		var toe := float(w.get("toe", 0.0)) + _axle_yaw(i < 2)
		# Roue repoussée par un gros choc (empattement et voie changés de ce côté) et caisse pliée :
		# le moyeu suit la vrille et la flexion du châssis pour rester dans son passage de roue.
		var ox := float(w.get("dx", 0.0))
		var oz := float(w.get("dz", 0.0))
		if damage:
			var cd: Vector3 = damage.chassis_at(Vector3(float(w["x"]), wr, float(w["z"])))
			ox += cd.x
			oz += cd.z
			if damage.has_tub():
				# Coque modelée : la roue repoussée bute au fond de son passage, elle n'entre pas dans l'habitacle (web : vis).
				var f := 1.0 if w["front"] else -1.0
				var cw: float = damage.chassis_at(Vector3(float(w["x"]) * 0.8, wr, float(w["z"]) - f * wr * 1.25)).z
				oz = maxf(oz, cw - wr * 0.22) if w["front"] else minf(oz, cw + wr * 0.3)
		for pivot in w["nodes"]:
			var p: Node3D = pivot
			p.position.y = wr + sy
			p.position.x = float(w["x"]) + float(p.get_meta("x0", 0.0)) + ox
			p.position.z = float(p.get_meta("z0", w["z"])) + oz
			p.rotation = Vector3(0.0, (-delta if w["front"] else 0.0) + toe, cam)
			(p.get_child(0) as Node3D).rotation.x = _wa
	if corners:
		corners.update()


## Train de travers : une roue reculée plus que l'autre fait braquer tout l'essieu (angle en rad,
## même sens que le pincement visible des roues).
func _axle_yaw(front: bool) -> float:
	var i := 0 if front else 2
	if wheels.size() < i + 2:
		return 0.0
	var dl := float(wheels[i].get("dz", 0.0))
	var dr := float(wheels[i + 1].get("dz", 0.0))
	return (dr - dl) / maxf(0.5, 2.0 * wx)


## Voiture qui tire d'un côté à cause d'un train tordu (pincement des roues avant, essieu de travers) :
## l'angle vu sur les roues avant devient un braquage ; un train arrière tordu fait l'inverse, à moitié.
## Limité à 0,035 rad (environ la moitié de ce que donnent déjà les roues abîmées, wd).
func _bent_pull() -> float:
	if wheels.size() < 4:
		return 0.0
	var yf := (float(wheels[0].get("toe", 0.0)) + float(wheels[1].get("toe", 0.0))) * 0.5 + _axle_yaw(true)
	var yr := (float(wheels[2].get("toe", 0.0)) + float(wheels[3].get("toe", 0.0))) * 0.5 + _axle_yaw(false)
	return clampf(-yf * 0.5 + yr * 0.25, -0.035, 0.035)


## Caisse suspendue (Car.vis du jeu web) : elle plonge au freinage, s'assoit à l'accélération,
## penche dans les virages, sursaute aux chocs et aux réceptions. Les roues restent en place.
func _body_vis(dt: float) -> void:
	if model == null:
		return
	var tp := clampf(-_ax_l * 0.006, -0.05, 0.05) + _sag.x
	var tr := clampf(_ay_x * 0.006, -0.05, 0.05) + _sag.y
	var d := minf(dt, 0.033)
	_vs_pv += ((tp - _vs_p) * 70.0 - _vs_pv * 9.0) * d
	_vs_p = clampf(_vs_p + _vs_pv * d, -0.25, 0.25)
	_vs_rv += ((tr - _vs_r) * 60.0 - _vs_rv * 8.0) * d
	_vs_r = clampf(_vs_r + _vs_rv * d, -0.25, 0.25)
	_vs_yv += (-_vs_y * 90.0 - _vs_yv * 10.0) * d
	_vs_y = clampf(_vs_y + _vs_yv * d, -0.15, 0.25)
	model.rotation = Vector3(_vs_p, 0.0, _vs_r)
	model.position.y = _vs_y


## Flammes du mode Nawak : lance-flammes, voiture qui brûle, turbo.
func _mode_fx(dt: float) -> void:
	var fx := Fx.inst
	var xf := global_transform
	var v := linear_velocity
	var t: Dictionary = VehicleTypes.TYPES[type_id]
	if not nawak:
		return
	var k60 := dt * 60.0
	if fl_t > 0.0 and alive:
		_fl_acc += 300.0 * dt
		var src := xf * Vector3(0.0, float(t["ride"]) + float(t["H"]) * 0.6, float(t["L"]) * 0.5 + 0.25)
		var fw := xf.basis.z
		var h := atan2(fw.x, fw.z)
		while _fl_acc >= 1.0:
			_fl_acc -= 1.0
			var a2 := h + randf_range(-0.14, 0.14)
			var s2 := randf_range(12.0, 17.0)
			fx.fire.emit(src, Vector3(v.x + sin(a2) * s2, randf_range(-0.5, 1.5), v.z + cos(a2) * s2),
				randf_range(0.35, 0.55), randf_range(0.35, 0.6), 1.6, Color(1.0, randf_range(0.45, 0.75), 0.12, 1.0), -1.5)
	if burn_t > 0.0 and randf() < 0.6 * k60:
		var W: float = t["W"]
		var L: float = t["L"]
		fx.fire.emit(xf * Vector3(randf_range(-W * 0.3, W * 0.3), float(t["ride"]) + float(t["H"]), randf_range(-L * 0.3, L * 0.3)),
			Vector3(v.x * 0.5, randf_range(1.0, 2.5), v.z * 0.5), randf_range(0.3, 0.6), randf_range(0.3, 0.5), 0.8,
			Color(1.0, randf_range(0.4, 0.7), 0.1, 1.0), -1.0)
	if turbo > 0.0 and alive and randf() < k60:
		fx.fire.emit(xf * Vector3(randf_range(-0.3, 0.3), float(t["ride"]) + 0.3, -float(t["L"]) * 0.5 - 0.2),
			Vector3(v.x * 0.6 + randf_range(-0.5, 0.5), randf_range(0.0, 0.6), v.z * 0.6 + randf_range(-0.5, 0.5)),
			randf_range(0.15, 0.3), randf_range(0.3, 0.5), -0.2, Color(0.4, 0.7, 1.0, 1.0), -1.0)


# ================================================================ dégâts (étape 2)
# Repris de Car.hurt / bodyHit / land / die du jeu web. Zones : 0 avant, 1 arrière,
# 2 gauche, 3 droite. hp = état du moteur (0 = HS). zd = dégâts de chaque zone (0 à 100).

## Étiquette avec le nom du pilote au-dessus des adversaires.
func add_name_label() -> void:
	_label = Label3D.new()
	_label.text = driver_name
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.fixed_size = true
	_label.pixel_size = 0.0011
	_label.font_size = 26
	_label.outline_size = 8
	_label.no_depth_test = true
	_label.modulate = Color(1.0, 0.93, 0.8)
	var t: Dictionary = VehicleTypes.TYPES[type_id]
	_label.position = Vector3(0.0, float(t["ride"]) + float(t["H"]) + float(t["cabH"]) + 0.9, 0.0)
	add_child(_label)


## Zone touchée par un point du monde.
func zone_at(p: Vector3) -> int:
	var t: Dictionary = VehicleTypes.TYPES[type_id]
	var lp := to_new(p)
	var fz := lp.z / (float(t["L"]) * 0.5)
	var fx := lp.x / (float(t["W"]) * 0.5)
	if absf(fz) > absf(fx) * 0.85:
		return 0 if fz > 0.0 else 1
	return 2 if fx > 0.0 else 3


## Encaisse un choc d'énergie e (joules) au point p. o = voiture responsable (ou null),
## wall = mur ou décor, j = impulsion du choc (N·s), n_in = direction du choc vers l'intérieur
## de la voiture (pour enfoncer la tôle dans le bon sens). vr = rapport entre l'aspect de la tôle et les
## dégâts réels (celui qui fonce est ménagé par les dégâts mais sa tôle se froisse presque autant).
## vi = vitesse d'impact (m/s) : tout vrai contact laisse au moins le creux minimal de cette vitesse.
func hurt(p: Vector3, e: float, o: Car, wall: bool, j: float, n_in := Vector3.ZERO, vr := 1.0, vi := 0.0) -> void:
	if damage and j > 0.0 and Weather.car_snow > 0.0:
		damage.snow_hit(to_new(p), j / mass_kg)      # Alaska : la neige du toit et du capot tombe
	if remote and not _net_vis:
		return                     # ses dégâts sont calculés par son ordinateur
	if shield_t > 0.0:
		shield_f = 1.0             # bouclier : le choc ne laisse ni dégât ni creux
		return
	if figee:
		return
	_sleep(false)
	var zone := zone_at(p)
	var zf: float = ZONE_K[zone]
	var d := e / (armor * pow(mass_kg, 0.32) * 205.0 * res) * (0.75 if wall else 1.0) / (1.15 if fury else 1.0)
	# Bélier Fury : il protège l'avant de son porteur et fait plus mal à celui qu'il percute.
	if ram and zone == 0:
		d *= 0.8
	if o and o.ram and o.zone_at(p) == 0:
		d *= 1.25
	var df: Dictionary = VehicleTypes.DIFFS[difficulty]
	if is_player:
		d *= df["take"]
	elif o and o.is_player:
		d *= df["deal"]
	if d < 0.15:
		# Pas de dégâts, mais la tôle garde la marque du choc (celui qui fonce, choc léger).
		if damage and vi > 0.0:
			damage.tap(to_new(p), global_basis.inverse() * n_in, o, zone, vi)
		return
	# Sonnée par un gros choc : elle part en tête-à-queue au lieu de se rattraper aussitôt.
	stun = maxf(stun, clampf((j / mass_kg - 1.2) / 5.0, 0.0, 1.0))
	if alive:
		hp -= d * zf / HP_RES
	zd[zone] = minf(100.0, zd[zone] + d * 1.5)
	dmg_tot += d
	# Roues proches du point d'impact : jante tordue, pneu crevé ou arraché, roue perdue (arrachée
	# d'un coup par un choc violent en plein sur elle).
	var lp := to_new(p)
	var nl := global_basis.inverse() * n_in
	for k in 4:
		var w: Dictionary = wheels[k]
		var dd := Vector2(lp.x - float(w["x"]), lp.z - float(w["z"])).length()
		if dd >= 1.4:
			continue
		var inc := d * (1.4 - dd) * 1.8
		var sev := inc * (1.0 if zone >= 2 else 0.45)
		wd[k] = minf(100.0, wd[k] + inc)
		if inc >= WHEEL_RIP:
			wd[k] = 100.0
		if not lost[k] and tf[k] < 2:
			if tf[k] == 0 and randf() < clampf((sev - 10.0) / 30.0, 0.0, 0.9):
				tire(k, 2 if (sev > 42.0 and randf() < 0.5) else 1)
			elif tf[k] == 1 and randf() < clampf((sev - 16.0) / 30.0, 0.0, 0.8):
				tire(k, 2)
		if wd[k] >= 100.0 and not lost[k]:
			lose_wheel(k, nl, j / mass_kg)
	if damage:
		damage.on_hurt(lp, nl, d, zone, zf, o, j / mass_kg, d * vr, vi)
	# La caisse sursaute sur ses ressorts.
	var dv := j / mass_kg
	_vs_pv -= nl.z * dv * 0.035
	_vs_rv += nl.x * dv * 0.03
	_vs_yv += dv * 0.06
	if cockpit and cockpit.visible:
		cockpit.hit(nl.x, nl.z, dv)      # affichage : volant et bras
	if o:
		last_by = o
		last_by_t = sim_t
		if o.alive:
			o.dealt += d * zf
			if o.remote:
				Net.credit(o.net_idx, d * zf)   # points de dégâts pour le joueur d'en face
	if alive and hp <= 0.0:
		die()


## Bruit de choc d'intensité I0 (crash du jeu web) : au-delà de 13 × 0,72, le public s'enflamme.
static func crash(I0: float, pos: Vector3, heavy: bool, p_arena: Arena) -> void:
	Sound.crash(I0, pos, heavy)
	var I := clampf(I0 / 13.0, 0.0, 1.15)
	if I > 0.72 and p_arena:
		p_arena.cheer(I)


## Carrosserie qui tape le sol (tonneau, chute sur le toit...). v = vitesse d'impact (m/s).
func body_hit(p: Vector3, v: float) -> void:
	if v <= 2.8 or remote:
		return
	if sim_t - _bh_snd_t > 0.18:
		_bh_snd_t = sim_t
		Car.crash(2.0 + v * 1.2, global_position, VehicleTypes.TYPES[type_id]["cat"] == "truck", arena)
		CarCamera.shake_hit(self, null, minf(0.7, 0.1 + v * 0.05))
		if particles:
			particles.body_hit(p)
		if damage and Weather.car_snow > 0.0:
			var lp := to_new(p)
			damage.snow_hit(lp, v, lp.y > float(VehicleTypes.TYPES[type_id]["ride"]) + float(VehicleTypes.TYPES[type_id]["H"]) * 0.8)
	if shield_t > 0.0:
		shield_f = 1.0
		return
	if damage:
		damage.on_body_hit(to_new(p), v)
	if not alive:
		return
	var e := 0.5 * mass_kg * v * v
	var d := minf(7.0, 0.4 + e / 22000.0) / res
	var zone := zone_at(p)
	hp -= d / HP_RES
	dmg_tot += d
	zd[zone] = minf(100.0, zd[zone] + d * 1.5)
	if hp <= 0.0:
		die()


## Réception d'un saut sur les roues, v = vitesse verticale (m/s).
func land(v: float) -> void:
	Car.crash(v * 1.1, global_position, VehicleTypes.TYPES[type_id]["cat"] == "truck", arena)
	CarCamera.shake_hit(self, null, minf(0.6, v * 0.05))
	_vs_yv -= v * 0.05
	if particles:
		particles.land()
	if damage:
		damage.snow_hit(Vector3.ZERO, v * 0.6, true)
	if v <= 7.5 or not alive or shield_t > 0.0:
		return
	var d := (v - 7.5) * 1.5 / res
	hp -= d / HP_RES
	dmg_tot += d
	for k in 4:
		wd[k] = minf(99.0, wd[k] + d * 0.8)
	if hp <= 0.0:
		die()


## Pneu : 1 crevé (à plat), 2 arraché (sur la jante).
func tire(k: int, lv: int) -> void:
	if figee or lost[k] or lv <= tf[k]:
		return
	_sleep(false)
	var was: int = tf[k]
	tf[k] = lv
	Sound.pop(global_position)
	# Pneu à plat : écrasé ; arraché : il part en débris et la roue roule sur la jante.
	var w: Dictionary = wheels[k]
	var tires: Array = w["tires"]
	if not tires.is_empty():
		var tm: MeshInstance3D = tires[0]
		if lv == 1:
			tm.scale = Vector3(1.12, 0.92, 0.92)
		elif is_instance_valid(tm) and tm.get_parent():
			tires.pop_front()
			if Fx.inst:
				Fx.inst.add_debris(tm, wr, linear_velocity, true)
	var f := 0.65 if (was == 0 and lv == 2) else 0.35
	_sag += Vector2(0.06 if k < 2 else -0.05, -0.07 if k % 2 == 0 else 0.07) * f
	if Fx.inst:
		var wp := global_transform * Vector3(float(w["x"]), 0.3, float(w["z"]))
		for i in 8:
			Fx.inst.smoke.emit(wp, Vector3(randf_range(-1.0, 1.0), randf_range(0.5, 1.5), randf_range(-1.0, 1.0)),
				randf_range(0.5, 0.9), 0.35, 1.2, Color(0.8, 0.8, 0.8, 0.35), -0.2)
	if damage:
		damage.on_tire(k, lv)
	if is_player:
		notice.emit("Pneu crevé !" if lv == 1 else "Pneu arraché !")


## Roue arrachée. n = direction du choc (repère du véhicule, vers l'intérieur) et dv = variation de
## vitesse de la voiture (m/s) : la roue part dans cette direction, plus ou moins vite.
func lose_wheel(k: int, n := Vector3.ZERO, dv := 0.0) -> void:
	if figee:
		return
	_sleep(false)
	lost[k] = true
	if k < _hubs.size():
		_hubs[k].set_deferred("disabled", false)
	_sag += Vector2(0.06 if k < 2 else -0.05, -0.07 if k % 2 == 0 else 0.07)
	Sound.crash(9.0, global_position, false)
	if damage:
		damage.on_lose_wheel(k, n, dv)
	if is_player:
		notice.emit("Roue arrachée !")


## Élimination : moteur HS, ou disqualification (dq) faute de contact en 60 s.
func die(dq := false) -> void:
	if not alive:
		return
	alive = false
	hp = 0.0
	# Sous la glace, celui qui a poussé garde le crédit le temps que la glace cède.
	var by: Car = last_by if (last_by and last_by != self and sim_t - last_by_t < (9.0 if drowned else 5.0)) else null
	if by and not dq:
		by.kills += 1
	# Épave : les vitres éclatent, puis elle brûle et noircit (car_damage.gd).
	if damage:
		damage.on_die()
	CarWreck.start(self)
	if _label:
		_label.modulate = Color(0.6, 0.6, 0.6)
		_label.text = driver_name + " (HS)"
	eliminated.emit(self, by, dq)


# ================================================================ glace fragile (Alaska)

## Compte à rebours derrière la rubalise (akThin dans docs/index.html) : il court au-delà de THIN[0] mètres, plus vite
## en s'éloignant, et redescend dès que la voiture revient. Vrai quand la glace cède.
func thin_step(dt: float) -> bool:
	if drowned:
		return false
	var p := global_position
	var d := AlaskaData.thin_d(p.x, p.z)
	if d > AlaskaData.THIN[0] and p.y > 1.2:
		return false               # en l'air (super saut) : rien ne pèse sur la glace
	thin = clampf(thin + AlaskaData.thin_rate(d) * dt / AlaskaData.THIN[1], 0.0, 1.0)
	return thin >= 1.0


## La glace cède : plus aucune collision, l'eau freine la voiture, qui flotte un instant puis coule (_sink).
func drown() -> void:
	if drowned:
		return
	unfix()                    # une épave endormie sur la glace coule aussi
	drowned = true
	thin = 1.0
	_dr_t = sim_t
	_dr_r = randf_range(-0.3, 0.3)
	collision_layer = 0
	collision_mask = 0


func drown_time() -> float:
	return sim_t - _dr_t


func _sink(st: PhysicsDirectBodyState3D) -> void:
	contacts.clear()
	_body_gnd = false
	gnd = 0.0
	in_air = false
	ice = 0.0
	mud = 0.0
	var dt := st.step
	var t := drown_time()
	var xf := st.transform
	var lv := st.linear_velocity
	var k := exp(-3.0 * dt)
	speed *= k
	# Enfoncement : elle tombe dans l'eau, flotte en se dandinant, puis coule de plus en plus vite.
	var dep := 0.55 * (1.0 - exp(-t * 6.0)) + 0.1 * sin(t * 5.0) * exp(-t) + 0.22 * t + 0.85 * pow(maxf(t - 1.5, 0.0), 1.7)
	var y := -0.5 - dep
	st.linear_velocity = Vector3(lv.x * k, clampf((y - xf.origin.y) * 8.0, -7.0, 4.0), lv.z * k)
	# Le nez, où pèse le moteur, plonge le premier.
	var fw := Vector3(xf.basis.z.x, 0.0, xf.basis.z.z).normalized()
	if fw.length() < 0.5:
		fw = Vector3(0.0, 0.0, 1.0)
	var nose := 0.62 * smoothstep(0.2, 2.6, t) * (-1.0 if rear_engine else 1.0)
	var tgt := Basis(Vector3.UP, atan2(fw.x, fw.z)) * Basis(Vector3.RIGHT, nose) * Basis(Vector3.BACK, _dr_r * smoothstep(0.0, 1.6, t))
	var q := (tgt.get_rotation_quaternion() * xf.basis.get_rotation_quaternion().inverse()).normalized()
	if q.w < 0.0:
		q = -q
	var ang := q.get_angle()
	st.angular_velocity = (q.get_axis() * ang * 3.0).limit_length(3.0) if ang > 0.001 else Vector3.ZERO


# ================================================================ multijoueur (étape 8)
# Chaque ordinateur calcule ses voitures et envoie leur état (net_state) ; les voitures des
# autres (remote) suivent l'état reçu (net_receive, _net_follow) au lieu de rouler elles-mêmes.

## État envoyé aux autres ordinateurs (Net.STATE_LEN nombres).
func net_state() -> PackedFloat32Array:
	var xf := global_transform
	var q := xf.basis.get_rotation_quaternion()
	var lv := linear_velocity
	var av := angular_velocity
	var lb := 0
	var tc := 0
	for k in 4:
		if lost[k]:
			lb |= 1 << k
		tc += int(tf[k]) * int(pow(3, k))
	var fl := (1 if fl_t > 0.0 else 0) | (2 if turbo > 0.0 else 0) | (4 if burn_t > 0.0 else 0) \
		| (8 if in_hb else 0) | (16 if (damage and sim_t < damage._ef_t) else 0)
	return PackedFloat32Array([xf.origin.x, xf.origin.y, xf.origin.z, q.x, q.y, q.z, q.w, lv.x, lv.y, lv.z, av.x, av.y, av.z,
		hp, 1.0 if alive else 0.0, zd[0], zd[1], zd[2], zd[3], lb, tc, rpm, engine_load, delta, gear, fl,
		last_by.net_idx if (last_by and sim_t - last_by_t < (9.0 if drowned else 5.0)) else -1, kills, dealt, dirt])


## Applique l'état reçu d'une voiture calculée par un autre ordinateur.
func net_receive(s: PackedFloat32Array) -> void:
	var pos := Vector3(s[0], s[1], s[2])
	var q := Quaternion(s[3], s[4], s[5], s[6])
	if not (pos.is_finite() and q.is_finite()) or q.length() < 0.5:
		return
	_nt_pos = pos
	_nt_rot = q.normalized()
	_nt_lv = Vector3(s[7], s[8], s[9]).limit_length(80.0)
	_nt_av = Vector3(s[10], s[11], s[12]).limit_length(30.0)
	_nt_t = Time.get_ticks_msec() / 1000.0
	_nt_ok = true
	if asleep and not drowned and (pos.distance_to(global_position) > 0.05 or _nt_lv.length() + _nt_av.length() > REST_V):
		unfix()
	rpm = s[21]
	engine_load = s[22]
	delta = clampf(s[23], -1.0, 1.0)
	gear = int(s[24])
	var fl := int(s[25])
	turbo = 0.15 if fl & 2 else 0.0
	burn_t = maxf(burn_t, 0.15) if fl & 4 else burn_t
	in_hb = (fl & 8) != 0
	if fl & 16 and damage:
		damage._ef_t = maxf(damage._ef_t, sim_t + 0.3)
	# Dégâts : la tôle s'enfonce chez nous aussi, du côté abîmé.
	_net_vis = true
	var t: Dictionary = VehicleTypes.TYPES[type_id]
	var L: float = t["L"]
	var W: float = t["W"]
	var y := float(t["ride"]) + float(t["H"]) * 0.5
	var pts := [Vector3(0, y, L * 0.5), Vector3(0, y, -L * 0.5), Vector3(W * 0.5, y, 0), Vector3(-W * 0.5, y, 0)]
	for z in 4:
		var v := clampf(s[15 + z], 0.0, 100.0)
		if v > zd[z] + 1.5:
			var d: float = (v - float(zd[z])) / 1.5
			zd[z] = v
			if damage:
				var lp: Vector3 = pts[z]
				damage.on_hurt(lp, -Vector3(lp.x, 0.0, lp.z).normalized(), d, z, ZONE_K[z], null, minf(d * 0.4, 5.0))
		elif v < zd[z]:
			zd[z] = v                 # réparation (Nawak)
	var lb := int(s[19])
	var tc := int(s[20])
	for k in 4:
		var tv := int(tc / int(pow(3, k))) % 3
		if tv > tf[k]:
			tire(k, tv)
		if lb & (1 << k) and not lost[k]:
			lose_wheel(k)
	_net_vis = false
	hp = clampf(s[13], -50.0, 100.0)
	kills = int(s[27])
	dealt = s[28]
	dirt = clampf(s[29], 0.0, 1.0)
	if s[14] < 0.5 and alive:
		var bi := int(s[26])
		var cars: Array = Net.main.cars if Net.main else []
		if bi >= 0 and bi < cars.size():
			last_by = cars[bi]
			last_by_t = sim_t
		if thin > 0.6:             # Alaska : la glace a cédé chez son propriétaire
			drown()
		die()
	elif alive:
		hp = maxf(1.0, hp)


## Voiture d'un autre ordinateur : elle rejoint la position reçue, prolongée par sa vitesse.
func _net_follow(st: PhysicsDirectBodyState3D) -> void:
	contacts.clear()
	hit_lv = st.linear_velocity
	hit_av = st.angular_velocity
	speed = st.linear_velocity.dot(st.transform.basis.z)
	if not _nt_ok:
		st.linear_velocity = Vector3.ZERO
		st.angular_velocity = Vector3.ZERO
		return
	var tau := minf(0.25, Time.get_ticks_msec() / 1000.0 - _nt_t)
	var tp := _nt_pos + _nt_lv * tau
	var tr := _nt_rot
	if _nt_av.length() > 0.01:
		tr = Quaternion(_nt_av.normalized(), _nt_av.length() * tau) * _nt_rot
	var xf := st.transform
	var err := tp - xf.origin
	if err.length() > 6.0:
		st.transform = Transform3D(Basis(tr), tp)
		st.linear_velocity = _nt_lv
		st.angular_velocity = _nt_av
	else:
		st.linear_velocity = _nt_lv + err * 8.0
		var qe := tr * xf.basis.get_rotation_quaternion().inverse()
		if qe.w < 0.0:
			qe = -qe
		var ang := qe.get_angle()
		var axis := qe.get_axis() if ang > 1e-4 else Vector3.ZERO
		st.angular_velocity = _nt_av + axis * ang * 8.0
	# Roues : hauteur de suspension (pour l'affichage seulement).
	var space := st.get_space_state()
	var up := xf.basis.y
	var ytop := wr + RAY_UP
	for i in 4:
		var w: Dictionary = wheels[i]
		w["pen"] = -1.0
		if lost[i]:
			continue
		var from := xf * Vector3(w["x"], ytop, w["z"])
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from - up * (ytop + S0), LAYER_WORLD, [get_rid()]))
		if not hit.is_empty():
			var fo := wr * (0.2 if tf[i] == 1 else (0.4 if tf[i] == 2 else 0.0))
			w["pen"] = ytop - from.distance_to(hit["position"]) + S0 - fo
