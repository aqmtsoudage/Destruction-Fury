class_name CarCockpit
extends Node3D
## Habitacle de la vue cockpit (vue 3 de car_camera.gd), pour la voiture suivie seulement :
## créé à la première demande (Car.set_interior_visible), caché sinon (aucun coût hors de la vue).
##
## Pièces du kit Blender assets/vehicles/cockpit/cockpit.glb et planche de bord de la famille (dash_*.glb),
## faites par tools/blender/blend_cockpit.py,
## placées et mises à l'échelle pour chaque véhicule d'après leurs vitres et leur tôle
## (mesure faite une fois par modèle, _fit) : tableau de bord, combiné d'instruments, volant et
## colonne, gants et bras du pilote, siège baquet et harnais, levier, rétroviseur, pare-soleil,
## plancher, filet de fenêtre, demi-arceau noir derrière le pilote et garniture moulée des montants de pare-brise
## (construits ici, _cage et _trim).
## Variantes : volant plat et combiné bas des voitures, plus haut pour les 4x4, grand volant de
## camion presque à plat et cadrans diesel (4000 tr/min, 140 km/h) pour les camions et le car.
##
## Animé sans reconstruire de maillage : aiguilles (vitesse, régime, température, essence), volant
## et bras (braquage), témoins (moteur, huile, batterie, température, pneu, frein à main, phares, feu),
## rétroéclairage la nuit : rotations de nœuds et paramètres de shaders seulement.
## La tôle et les vitres de la voiture sont doublées par l'intérieur (même maillage, déformé par
## car_damage.gd) : garnitures (cockpit_liner) et verre vu de dedans, fissuré comme dehors
## (cockpit_glass, lit brk et dirt sans rien modifier), avec les gouttes de pluie en High et plus.
## Low : sans textures ; Low et Standard : sans ombres portées.

const TEX := "res://assets/vehicles/cockpit/"

## Matériaux du kit (nom du matériau Blender) : couleur sRGB, rugosité, métal, texture de relief
## (« » : aucune), répétitions par mètre, force du relief, part de la rugosité texturée,
## canaux du détail (R plastique, G tissu, B éclats), force du détail.
const MATS := {
	"ck_vinyl": [Color(0.16, 0.16, 0.17), 0.72, 0.0, "grain", 7.0, 0.8, 0.6, Vector3(1, 0, 0), 0.3],
	"ck_plastic": [Color(0.2, 0.2, 0.21), 0.6, 0.0, "plastic", 5.0, 0.6, 0.5, Vector3(1, 0, 0), 0.4],
	"ck_dark": [Color(0.11, 0.11, 0.12), 0.68, 0.0, "plastic", 5.0, 0.4, 0.4, Vector3(1, 0, 0), 0.2],
	"ck_alu": [Color(0.8, 0.8, 0.82), 0.32, 1.0, "plastic", 3.0, 0.25, 0.3, Vector3(1, 0, 0), 0.25],
	"ck_chrome": [Color(0.92, 0.92, 0.94), 0.1, 1.0, "", 1.0, 0.0, 0.0, Vector3.ZERO, 0.0],
	"ck_red": [Color(0.62, 0.05, 0.04), 0.45, 0.0, "plastic", 5.0, 0.4, 0.3, Vector3(1, 0, 0), 0.2],
	"ck_leather": [Color(0.17, 0.15, 0.14), 0.55, 0.0, "grain", 9.0, 1.0, 0.6, Vector3(1, 0, 0), 0.2],
	"ck_marker": [Color(0.95, 0.72, 0.08), 0.5, 0.0, "grain", 9.0, 0.8, 0.5, Vector3.ZERO, 0.0],
	"ck_fabric": [Color(0.2, 0.2, 0.24), 0.9, 0.0, "fabric", 9.0, 1.0, 0.5, Vector3(0, 1, 0), 0.6],
	"ck_shell": [Color(0.16, 0.16, 0.18), 0.42, 0.0, "plastic", 4.0, 0.3, 0.3, Vector3(1, 0, 0), 0.3],
	"ck_webbing": [Color(0.62, 0.07, 0.05), 0.85, 0.0, "fabric", 14.0, 0.8, 0.5, Vector3(0, 1, 0), 0.5],
	"ck_suit": [Color(0.2, 0.26, 0.48), 0.88, 0.0, "fabric", 8.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
	"ck_foam": [Color(0.12, 0.12, 0.12), 0.95, 0.0, "fabric", 12.0, 0.6, 0.6, Vector3(0, 1, 0), 0.4],
	"ck_mirror": [Color(0.42, 0.44, 0.46), 0.06, 1.0, "", 1.0, 0.0, 0.0, Vector3.ZERO, 0.0],
	"ck_floor": [Color(0.26, 0.26, 0.25), 0.8, 0.2, "paint", 3.0, 0.8, 0.6, Vector3(0, 0, 1), 0.3],
	"ck_rubber": [Color(0.09, 0.09, 0.09), 0.92, 0.0, "plastic", 6.0, 0.5, 0.4, Vector3(1, 0, 0), 0.3],
	"ck_bakelite": [Color(0.07, 0.07, 0.07), 0.25, 0.0, "", 1.0, 0.0, 0.0, Vector3.ZERO, 0.0],
	"ck_label_off": [Color(0.06, 0.12, 0.1), 0.16, 0.0, "", 1.0, 0.0, 0.0, Vector3.ZERO, 0.0],
}

## Quatre ambiances d'intérieur, une par famille (family) : voitures (sport, carbone), 4x4 et SUV (aventure,
## toile), camions et car (utilitaire, moquette), Classics (rétro, noyer et écossais). mats : fiches qui
## remplacent celles de MATS ; inlay : placage ck_in_* ; head : ciel de toit ; door : panneau de portière ;
## sew : fil des coutures ; ck_pillar : garniture des montants et du haut de pare-brise (psew : cousue). Tissu : ck_fab_*. Seule l'ambiance du véhicule suivi est chargée.
const FAMILIES := {
	"car": {"inlay": true, "psew": true, "head": Color(0.4, 0.4, 0.42), "door": Color(0.17, 0.17, 0.18), "sew": Color(0.8, 0.1, 0.07), "mats": {
		"ck_pillar": [Color(0.215, 0.215, 0.235), 0.93, 0.0, "fabric", 5.0, 0.8, 0.4, Vector3(0, 1, 0), 0.35],
		"ck_vinyl": [Color(0.215, 0.215, 0.235), 0.66, 0.0, "grain", 3.4, 1.15, 0.5, Vector3(1, 0, 0), 0.35],
		"ck_panel": [Color(0.15, 0.15, 0.165), 0.58, 0.0, "grain", 4.2, 1.1, 0.5, Vector3(1, 0, 0), 0.3],
		"ck_plastic": [Color(0.2, 0.2, 0.215), 0.52, 0.0, "plastic", 2.6, 0.7, 0.5, Vector3(1, 0, 0), 0.45],
		"ck_inlay": [Color(0.15, 0.15, 0.16), 0.2, 0.0, "plastic", 2.0, 0.12, 0.1, Vector3.ZERO, 0.0],
		"ck_fabric": [Color(0.27, 0.27, 0.3), 0.92, 0.0, "fabric", 9.0, 0.8, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_stripe": [Color(0.86, 0.87, 0.9), 0.85, 0.0, "fabric", 8.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
	}},
	"x4": {"inlay": false, "psew": false, "head": Color(0.47, 0.45, 0.4), "door": Color(0.33, 0.31, 0.27), "sew": Color(0.8, 0.68, 0.46), "mats": {
		"ck_pillar": [Color(0.4, 0.375, 0.32), 0.78, 0.0, "grain", 5.0, 0.9, 0.4, Vector3(1, 0, 0), 0.1],
		"ck_vinyl": [Color(0.225, 0.225, 0.21), 0.78, 0.0, "grain", 2.6, 1.3, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_panel": [Color(0.5, 0.455, 0.375), 0.7, 0.0, "plastic", 2.2, 0.9, 0.5, Vector3(1, 0, 0), 0.35],
		"ck_plastic": [Color(0.19, 0.19, 0.18), 0.7, 0.0, "plastic", 2.2, 0.8, 0.5, Vector3(1, 0, 0), 0.45],
		"ck_fabric": [Color(0.42, 0.4, 0.28), 0.94, 0.0, "fabric", 9.0, 1.0, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_webbing": [Color(0.16, 0.16, 0.15), 0.88, 0.0, "fabric", 10.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_marker": [Color(0.93, 0.42, 0.07), 0.5, 0.0, "grain", 9.0, 0.8, 0.5, Vector3.ZERO, 0.0],
		"ck_suit": [Color(0.36, 0.38, 0.26), 0.9, 0.0, "fabric", 6.0, 1.2, 0.5, Vector3(0, 1, 0), 0.55],
		"ck_stripe": [Color(0.9, 0.42, 0.08), 0.85, 0.0, "fabric", 8.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
	}},
	"truck": {"inlay": false, "psew": false, "head": Color(0.52, 0.53, 0.53), "door": Color(0.38, 0.41, 0.43), "sew": Color(0.62, 0.68, 0.72), "mats": {
		"ck_pillar": [Color(0.4, 0.42, 0.435), 0.74, 0.0, "grain", 5.0, 0.9, 0.4, Vector3(1, 0, 0), 0.1],
		"ck_vinyl": [Color(0.225, 0.255, 0.29), 0.74, 0.0, "grain", 2.6, 1.2, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_panel": [Color(0.47, 0.49, 0.5), 0.62, 0.0, "plastic", 2.2, 0.8, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_plastic": [Color(0.235, 0.25, 0.27), 0.62, 0.0, "plastic", 2.2, 0.8, 0.5, Vector3(1, 0, 0), 0.45],
		"ck_fabric": [Color(0.19, 0.24, 0.35), 0.96, 0.0, "fabric", 7.0, 1.0, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_webbing": [Color(0.75, 0.42, 0.06), 0.85, 0.0, "fabric", 10.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_suit": [Color(0.86, 0.36, 0.06), 0.88, 0.0, "fabric", 6.0, 1.2, 0.5, Vector3(0, 1, 0), 0.55],
		"ck_stripe": [Color(0.78, 0.8, 0.76), 0.4, 0.2, "fabric", 8.0, 0.8, 0.4, Vector3(0, 1, 0), 0.4],
	}},
	"classic": {"inlay": true, "psew": true, "head": Color(0.62, 0.58, 0.49), "door": Color(0.31, 0.18, 0.105), "sew": Color(0.84, 0.76, 0.6), "mats": {
		"ck_pillar": [Color(0.33, 0.19, 0.115), 0.6, 0.0, "grain", 3.0, 1.3, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_vinyl": [Color(0.33, 0.19, 0.115), 0.6, 0.0, "grain", 3.0, 1.3, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_panel": [Color(0.33, 0.19, 0.115), 0.6, 0.0, "grain", 3.0, 1.3, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_plastic": [Color(0.15, 0.13, 0.12), 0.45, 0.0, "plastic", 2.4, 0.5, 0.5, Vector3(1, 0, 0), 0.35],
		"ck_inlay": [Color(0.42, 0.23, 0.11), 0.24, 0.0, "plastic", 2.0, 0.15, 0.1, Vector3.ZERO, 0.0],
		"ck_fabric": [Color(0.33, 0.2, 0.19), 0.94, 0.0, "fabric", 9.0, 0.9, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_pipe": [Color(0.82, 0.76, 0.62), 0.6, 0.0, "", 1.0, 0.0, 0.0, Vector3.ZERO, 0.0],
		"ck_leather": [Color(0.34, 0.17, 0.08), 0.34, 0.0, "grain", 7.0, 0.5, 0.4, Vector3(1, 0, 0), 0.2],
		"ck_marker": [Color(0.34, 0.17, 0.08), 0.34, 0.0, "grain", 7.0, 0.5, 0.4, Vector3.ZERO, 0.0],
		"ck_webbing": [Color(0.13, 0.13, 0.15), 0.85, 0.0, "fabric", 10.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_suit": [Color(0.74, 0.7, 0.6), 0.9, 0.0, "fabric", 6.0, 1.2, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_stripe": [Color(0.62, 0.1, 0.08), 0.85, 0.0, "fabric", 8.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
	}},
}
const CLOTH := ["ck_fabric", "ck_suit", "ck_stripe", "ck_webbing", "ck_foam"]   # reflet rasant du tissu
const DUSTY := ["ck_vinyl", "ck_stitch", "ck_rubber", "ck_plastic", "ck_panel"]  # poussière sur le dessus (High)

## Habitacle du modèle (clé « hab » de VehicleTypes, hab_<id>.glb, tools/blender/habitacle_ck.py) : teinte de la doublure de tôle
## derrière ses garnitures, et matières dont le noir du modèle est relevé (sinon illisible sous le toit).
const HAB_LINER := Color(0.13, 0.13, 0.135)

static var _kit := {}           # nom de pièce -> Mesh
static var _habs := {}          # type de véhicule -> {pièce: {mesh, xf, x (extras)}} de son habitacle modelé
static var _fits := {}          # type de véhicule -> mesures (voir _fit)
static var _cages := {}         # type de véhicule -> ArrayMesh de l'arceau
static var _trims := {}         # type de véhicule -> ArrayMesh de la garniture des montants (ou null)
static var _heads := {}         # type de véhicule -> ArrayMesh du ciel de toit (ou null)
static var _mats_by := {}       # famille -> matériaux communs (nom -> ShaderMaterial), pour _mats_lv
static var _mats_lv := -1
static var _tex := {}

var car: Car
var f: Dictionary               # mesures du véhicule
var truck := false
var fam := "car"                # ambiance (clé de FAMILIES)
var _mats := {}                 # matériaux communs de la famille
var _suit: ShaderMaterial       # combinaison et liserés du pilote (car.pilot)
var _stripe: ShaderMaterial
var _face: ShaderMaterial       # tôle laquée de la planche rétro, à la couleur de la caisse
var _shown := false
var _extra: Array[MeshInstance3D] = []   # doublures de la tôle et des vitres (enfants des maillages de la voiture)
var _hide: Array[MeshInstance3D] = []    # décors du modèle qui traversent l'habitacle (bandes...), cachés en vue cockpit
var _spin: Node3D               # volant (tourne avec le braquage)
var arms: CarArms               # mains, bras et angle du volant (lois du jeu web)
var _lever := {}                      # levier : nœud, base, hauteur, sens et échelle du déplacement
var mirrors: CarMirrors          # miroirs vivants des rétroviseurs
var _rim_mats: Array[ShaderMaterial] = []   # jante : ombre de contact des mains
var _needles: Array[Node3D] = []         # compte-tours, compteur, température, essence
var _gauge: ShaderMaterial
var _warn: ShaderMaterial
var _label: ShaderMaterial
var _needle_mat: ShaderMaterial
var _glass: ShaderMaterial
var _glass_mats: Array[ShaderMaterial] = []
var _cut_mats: Array[ShaderMaterial] = []
static var _windows := {} # vitres mesurées (_window), propres à chaque modèle et qualité
var _g_brk := -1                         # dernières valeurs envoyées aux vitres
var _g_dirt := -1.0
var _g_rain := -1.0
var _tach_max := 8000.0
var _spd_max := 220.0
var hab := {}                            # habitacle du modèle (_hab), vide : poste de conduite commun
var _hab_mats := {}                      # ses matières : nom dans le fichier -> ShaderMaterial
var _dials: Array[Dictionary] = []       # ses aiguilles : {n, k (rpm, kmh, temp), max, a (angles)}
var _nv := [0.0, 0.0, 0.5, 0.8]          # positions affichées des aiguilles (0 à 1)
var _chf: Array[Dictionary] = []          # vitesse chiffrée d'un habitacle modelé (pièces chf_R_D) : {n, r (rang), d (chiffre)}
var _chv := -1                            # vitesse affichée (km/h)
var _flow := Vector2.ZERO
var _lit := -1.0
var _bounce := Color(-1, -1, -1)         # lumière du ciel renvoyée par l'habitacle, dernière valeur envoyée
var _liner_mats: Array[ShaderMaterial] = []


func _init(p_car: Car) -> void:
	car = p_car
	name = "Cockpit"


## Côté du pilote : 1 à gauche (x > 0), -1 à droite (« rhd » dans VehicleTypes). Vitres et tôle sont mesurées des deux
## côtés ensemble (|x|) : seuls l'œil, ce qui s'y accroche, le filet de portière et la diagonale de l'arceau changent de côté.
static func side(id: String) -> float:
	return -1.0 if VehicleTypes.TYPES[id].get("rhd", false) else 1.0


## Œil du pilote dans le repère du véhicule (Car.eye_position).
static func eye(id: String, cockpit_fit := true) -> Vector3:
	return _fit(id, cockpit_fit)["eye"]


## Habitacle modelé du véhicule, lu une fois ; vide pour le poste de conduite commun.
static func _hab(id: String) -> Dictionary:
	if not VehicleTypes.TYPES[id].get("hab", false):
		return {}
	if not _habs.has(id):
		var out := {}
		var root := (load(TEX + "hab_%s.glb" % id) as PackedScene).instantiate()
		for n in root.find_children("*", "MeshInstance3D", true, false):
			out[String(n.name)] = {"mesh": (n as MeshInstance3D).mesh, "xf": (n as MeshInstance3D).transform, "x": n.get_meta("extras", {})}
		root.free()
		_habs[id] = out
	return _habs[id]


## Ambiance d'intérieur d'un véhicule (clé de FAMILIES). Classics et Old School : listes du catalogue, comme au garage.
static func family(id: String) -> String:
	for c: Array in Shop.CATS:
		if c[0] in ["classic", "oldschool"] and id in c[2]:
			return "classic"
	var cat: String = VehicleTypes.TYPES[id]["cat"]
	return "x4" if cat == "suv" else cat


func _ready() -> void:
	f = _fit(car.type_id)
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	truck = t["cat"] == "truck"
	fam = family(car.type_id)
	var x4: bool = t["cat"] == "x4" or t["cat"] == "suv"
	_tach_max = 8000.0 if car.red > 4000.0 else 4000.0
	_spd_max = 140.0 if truck else 220.0
	_load_kit("cockpit")
	hab = _hab(car.type_id)
	if hab.is_empty():
		_load_kit("dash_" + fam)
	_make_mats()
	var E: Vector3 = f["eye"]
	if not hab.is_empty():
		var fixe := _build_hab(E)
		_line_body()
		_add_mirrors(E, fixe)
		visible = false
		set_process(false)
		set_physics_process(false)
		return
	var fl: float = f["floor"]
	# Tableau de bord : du bas du pare-brise vers le pilote, élargi jusqu'aux portières.
	var cowl := Vector3(0.0, float(f["y0"]) - 0.005, float(f["zb"]) - 0.02)
	var sz := clampf((float(f["zb"]) - (E.z + 0.85)) / 0.55, 0.42, 1.5)
	var sy := clampf((cowl.y - fl - 0.05) / 0.62, 0.45, 1.6) if truck else 1.0
	_add("dash_" + fam, Transform3D(Basis.from_scale(Vector3(float(f["cowl_hw"]) / 0.75, sy, sz)), cowl))
	# Combiné d'instruments, tourné vers l'œil.
	var K := E + (Vector3(0.0, -0.36, 0.80) if truck else Vector3(0.0, -0.31 if x4 else -0.30, 0.78))
	var bb := Basis(Vector3.RIGHT, atan2(E.y - K.y, K.z - E.z))
	var bin := _add("binnacle", Transform3D(bb, K))
	var dials := [Vector3(0.064, 0.0, -0.0015), Vector3(-0.064, 0.0, -0.0015), Vector3(0.156, -0.0225, -0.0015), Vector3(-0.156, -0.0225, -0.0015)]
	for k in 4:
		var nd := _add("needle", Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * (1.0 if k < 2 else 0.48)), dials[k]), bin)
		_needles.append(nd)
	# Volant : pivot incliné (haut vers l'avant), colonne fixe, jante qui tourne et reçoit l'ombre des mains.
	var wc := E + (Vector3(0.0, -0.42, 0.50) if truck else Vector3(0.0, -0.33 if x4 else -0.32, 0.56))
	var tilt := deg_to_rad(38.0 if truck else (26.0 if x4 else 22.0))
	var piv := Node3D.new()
	piv.transform = Transform3D(Basis(Vector3.RIGHT, tilt), wc)
	add_child(piv)
	_add("column", Transform3D.IDENTITY, piv)
	_spin = Node3D.new()
	piv.add_child(_spin)
	var wk := "truck" if truck else "car"
	var rim := _add("wheel_" + wk, Transform3D.IDENTITY, _spin)
	for i in rim.mesh.get_surface_count():
		var sm := rim.mesh.surface_get_material(i)
		if sm and sm.resource_name in ["ck_leather", "ck_marker", "ck_bakelite", "ck_alu"]:
			rim.set_surface_override_material(i, _hand_mat(rim.get_surface_override_material(i), 0.235 if truck else 0.18))
	_add_arms("truck" if truck else ("x4" if x4 else "car"), E, 1.0, self)
	arms.position = E
	# Siège, harnais et pilote ; levier, à portée de la main du côté du centre ; plancher.
	_add("seat", Transform3D(Basis.IDENTITY, E + Vector3(0.0, -0.80, -0.22)))
	var lk := E + CarArms.lever_rest("truck" if truck else ("x4" if x4 else "car")) * Vector3(-1.0 if E.x > 0.0 else 1.0, 1.0, 1.0)
	var lb := Vector3(clampf(lk.x * 0.6, -0.05, 0.05), fl + 0.16, E.z + 0.42)
	var lm := _add("shifter", Transform3D.IDENTITY)
	lm.mesh = _lever_mesh(_kit["shifter"], lb, lk)
	_set_lever(lm, lb, lk, E, 1.0)
	var bw: float = f["body_in"]
	_add("floor", Transform3D(Basis.from_scale(Vector3(bw * 2.0, 1.0, 2.3)), Vector3(0.0, fl, E.z + 0.4)))
	# Rétroviseur au haut du pare-brise, pare-soleil repliés sous le pavillon.
	# Rétroviseur (7 cm de haut) devant le bandeau, son bas sur la ligne du haut du pare-brise ; 2 cm plus bas au plus
	# sous un toit bas.
	var zm := float(f["zt"]) - 0.12
	var ym := E.y + maxf(0.1, (float(f["y1"]) - E.y) / maxf(0.1, float(f["zt"]) - E.z)) * (zm - E.z)
	var mirror := _add("mirror", Transform3D(Basis.from_scale(Vector3.ONE * 0.65), Vector3(0.0, maxf(minf(_ceil_at(f, 0.0, zm) - 0.005, ym + 0.068), ym + 0.045), zm)))
	var vz := float(f["zt"]) - 0.07
	if (_ceil_at(f, E.x, vz) - 0.075 - E.y) / maxf(0.05, vz - E.z) > float(f["up"]):
		for sx: float in [1.0, -1.0]:
			_add("visor", Transform3D(Basis.IDENTITY, Vector3(E.x * sx, _ceil_at(f, E.x * sx, vz) - 0.005, vz)))
	# Filet de la fenêtre du pilote, juste derrière la vitre.
	var nz := minf(float(f["side_zf"]) - 0.06, E.z + 0.42)
	var nh := clampf((float(f["roof_in"]) - float(f["belt"]) - 0.1) / 0.32, 0.6, 1.0)
	var sd := side(car.type_id)
	_add("net", Transform3D(Basis.from_scale(Vector3(sd, nh, 1.0)), Vector3((float(f["side_x"]) - 0.07) * sd, float(f["belt"]) + 0.03, nz)))
	# Demi-arceau et garniture des montants.
	var tm := _trim(car.type_id)
	if tm:
		var ti := MeshInstance3D.new()
		ti.mesh = tm
		ti.material_override = _mats["ck_pillar"]
		_shadow(ti)
		add_child(ti)
	var cage := MeshInstance3D.new()
	cage.mesh = _cage(car.type_id)
	cage.set_surface_override_material(0, _cage_mat())
	if cage.mesh.get_surface_count() > 1:
		cage.set_surface_override_material(1, _mats["ck_foam"])
	_shadow(cage)
	add_child(cage)
	_line_body()
	_add_mirrors(E, mirror)
	visible = false
	set_process(false)
	set_physics_process(false)


## Mains et bras du pilote : un maillage à squelette centré sur l'œil. Le coude reste en deçà de la portière.
## k : échelle du parent (volant du modèle), ramenée au bras réel dans les distances.
func _add_arms(kind: String, E: Vector3, k: float, parent: Node3D) -> void:
	arms = CarArms.new(kind)
	# Un fichier par qualité ; xh (155 000 triangles) réservé au PC.
	var pc := not (OS.has_feature("web") or OS.has_feature("mobile"))
	var lod := "bras_" + (["lo", "md", "md", "xh" if pc else "hi"] as Array[String])[clampi(Quality.level(), 0, 3)]
	_load_kit(lod)
	arms.mesh = CarArms.arms_mesh(_kit[lod], lod)
	for i in arms.mesh.get_surface_count():
		var key := arms.mesh.surface_get_material(i).resource_name
		arms.set_surface_override_material(i, _sleeve_mat() if key == "ck_suit" else _mat_for(key))
	var room := float(f["body_in"]) - 0.06
	arms.lim = Vector2(minf((room - E.x) / k, 0.42), minf((room + E.x) / k, 0.42))
	_shadow(arms)
	parent.add_child(arms)
	# Calculés à chaque image dessinée : pas d'interpolation du moteur par-dessus.
	arms.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_spin.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


## Manche de la combinaison : tissu du pilote, galon à sa seconde couleur et coutures dessinés dans le tissu.
func _sleeve_mat() -> ShaderMaterial:
	var m := _suit.duplicate() as ShaderMaterial
	m.set_shader_parameter("gal", true)
	for k: Array in [["gal_color", "albedo"], ["gal_rough", "roughness"], ["gal_metal", "metallic"]]:
		m.set_shader_parameter(k[0], _stripe.get_shader_parameter(k[1]))
	m.set_shader_parameter("ao_light", 0.6)
	return m


## Matière de la jante : reçoit l'ombre de contact des mains.
func _hand_mat(src: ShaderMaterial, r: float) -> ShaderMaterial:
	var m := src.duplicate() as ShaderMaterial
	m.set_shader_parameter("hands", true)
	m.set_shader_parameter("hand_r", r)
	_rim_mats.append(m)
	return m


## Habitacle modelé du véhicule à la place du poste commun : pièces fixes, volant à l'échelle des mains, aiguilles, buste.
func _build_hab(E: Vector3) -> MeshInstance3D:
	var fixe := _add_hab("fixe", self)
	var piv := Node3D.new()
	piv.transform = hab["volant"]["xf"]
	add_child(piv)
	_spin = Node3D.new()
	piv.add_child(_spin)
	var rim := _add_hab("volant", _spin)
	rim.transform = Transform3D.IDENTITY
	for i in rim.mesh.get_surface_count():
		rim.set_surface_override_material(i, _hand_mat(rim.get_surface_override_material(i), 0.18))
	# Œil et bras : à l'échelle du volant modelé, les prises et les lois du volant commun restent justes.
	var x: Dictionary = hab["volant"]["x"]
	var k := float(x["echelle"])
	var body := Node3D.new()
	body.transform = Transform3D(Basis.from_scale(Vector3.ONE * k), E)
	add_child(body)
	_add_arms(x["bras"], E, k, body)
	if x.has("meplat"):
		arms.low = deg_to_rad(float(x["meplat"][2]))
	_add_hab("pilote", self)
	if hab.has("levier"):
		var lx: Dictionary = hab["levier"]["x"]
		_set_lever(_add_hab("levier", self), Vector3(lx["base"][0], lx["base"][1], lx["base"][2]),
				Vector3(lx["pommeau"][0], lx["pommeau"][1], lx["pommeau"][2]), E, k)
	for n: String in hab:
		if n.begins_with("aig_"):
			var d: Dictionary = hab[n]["x"]
			var p := Node3D.new()
			p.transform = hab[n]["xf"]
			add_child(p)
			var mi := _add_hab(n, p)
			mi.transform = Transform3D.IDENTITY
			_dials.append({"n": mi, "k": n.substr(4), "max": float(d["max"]), "a": d["a"]})
		elif n.begins_with("chf_"):
			var mi := _add_hab(n, self)
			mi.visible = false
			_chf.append({"n": mi, "r": int(n.get_slice("_", 1)), "d": int(n.get_slice("_", 2))})
	return fixe


## Levier du poste commun (pièce shifter du kit) : soufflet et tige inclinés, tige allongée jusqu'au pommeau k, embase en b
## (repère de la voiture). Même déformation que ckLevier du jeu web.
static func _lever_mesh(src: Mesh, b: Vector3, k: Vector3) -> ArrayMesh:
	var out := ArrayMesh.new()
	var d := k - b
	for s in src.get_surface_count():
		var arr := src.surface_get_arrays(s)
		var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var mat := src.surface_get_material(s)
		for i in V.size():
			var p := V[i]
			match mat.resource_name:
				"ck_rubber":
					p += Vector3(d.x, 0.0, d.z) * (p.y / d.y)
				"ck_chrome":
					var t := (p.y - 0.05) / 0.23
					p.z += 0.04 * t
					p.y = 0.05 + t * (d.y - 0.06)
					p = Vector3(p.x * 1.2 + d.x * p.y / d.y, p.y, p.z * 1.2 + d.z * p.y / d.y)
				"ck_bakelite":
					p += d - Vector3(0.0, 0.295, -0.043)
			V[i] = p + b
		arr[Mesh.ARRAY_VERTEX] = V
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out.surface_set_material(s, mat)
	return out


## Levier mi : base b et pommeau k (repère de la voiture), œil E, échelle s des bras. La main du côté du centre s'en sert.
func _set_lever(mi: MeshInstance3D, b: Vector3, k: Vector3, E: Vector3, s: float) -> void:
	var i := 1 if E.x > 0.0 else 0
	var g := -1.0 if i else 1.0
	arms.set_lever(i, (k - E) * Vector3(g, 1.0, 1.0) / s, car.gears.size())
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_lever = {"n": mi, "b": b, "h": k.y - b.y, "x": g * s, "z": s}


## Miroirs vivants ; l'habitacle passe sur un calque qu'ils ne dessinent pas. inner : pièce qui porte la glace intérieure.
func _add_mirrors(E: Vector3, inner: MeshInstance3D) -> void:
	mirrors = CarMirrors.new(car)
	add_child(mirrors)
	mirrors.setup(E, inner)
	for gi: GeometryInstance3D in find_children("*", "GeometryInstance3D", true, false):
		gi.layers = CarMirrors.L_CKPIT


func _add_hab(part: String, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = part
	mi.mesh = hab[part]["mesh"]
	mi.transform = hab[part]["xf"]
	for i in mi.mesh.get_surface_count():
		mi.set_surface_override_material(i, _hab_mat(mi.mesh.surface_get_material(i) as BaseMaterial3D))
	_shadow(mi)
	parent.add_child(mi)
	return mi


## Matière d'une pièce de l'habitacle modelé : grain de la fiche MATS du même nom, couleur et rugosité du modèle.
func _hab_mat(src: BaseMaterial3D) -> Material:
	var key := src.resource_name.get_slice(".", 0)
	if key in ["ck_suit", "ck_stripe", "ck_webbing", "ck_needle", "ck_warn"]:
		return _mat_for(key)
	var id := src.resource_name
	if not _hab_mats.has(id):
		var d: Array = (MATS.get(key, MATS["ck_plastic"]) as Array).duplicate()
		if key not in ["ck_chrome", "ck_alu", "ck_mirror"]:
			d[0] = src.albedo_color
			d[1] = src.roughness
		var m := _shader_mat(load("res://shaders/cockpit.gdshader"), d, Quality.level())
		m.set_shader_parameter("ao_light", 0.75)
		m.set_shader_parameter("cab_ao", 0.8)
		if key in CLOTH:
			m.set_shader_parameter("cloth", 0.9)
		if key == "ck_mark":                     # chiffres et graduations : rétroéclairés la nuit
			m.set_shader_parameter("emission", Color(0.75, 0.9, 0.6))
		_hab_mats[id] = m
	return _hab_mats[id]


## Montre ou cache l'habitacle (vue cockpit de la voiture suivie).
func set_shown(v: bool) -> void:
	_shown = v
	visible = v
	mirrors.set_shown(v)
	for mat in _cut_mats:
		mat.set_shader_parameter("ck_cut", v)
	for mi in _extra:
		if is_instance_valid(mi):
			mi.visible = v
	for mi in _hide:
		if is_instance_valid(mi):
			mi.visible = not v
	set_process(v)
	set_physics_process(v)
	if v:
		arms.attach()
		arms.reset(car.steer, car.gear)
		_process(0.0)
		_physics_process(0.0)


# ================================================================ animation (pas de physique)

## Volant, mains et bras (CarArms) : lit l'état de la voiture, n'y écrit rien.
func _process(dt: float) -> void:
	if not is_instance_valid(car):
		return
	var I := arms.drive
	I.steer = car.steer
	I.vf = car.speed
	I.ax = car._ax_l
	I.ay = car._ay_x
	I.yv = car._vs_yv
	I.mud = car.mud
	I.tr = maxf(0.0, 1.0 - car.tar - car.ice)
	I.slip = car.slip_r
	I.pull = _pull(0) - _pull(1) + 0.3 * (_pull(2) - _pull(3))
	I.sy_l = 0.0 if car.lost[0] else float(car.wheels[0]["sy"])
	I.sy_r = 0.0 if car.lost[1] else float(car.wheels[1]["sy"])
	I.alive = car.alive
	# Régime qu'impose la vitesse, rapporté aux seuils de la boîte : la main part avant le changement.
	var rw := absf(car.speed) / car.wr * car.fin * 9.549 / car.red * (float(car.gears[car.gear - 1]) if car.gear > 0 else 0.0)
	I.gear = car.gear
	I.up = rw / 0.92
	I.dn = rw / 0.42
	I.thr = car.in_thr
	arms.step(dt)
	_spin.rotation.z = arms.th
	if not _lever.is_empty():
		# Le levier penche depuis sa base (cisaillement) : le pommeau suit la main.
		var lx: float = arms.gk.x * float(_lever["x"]) / float(_lever["h"])
		var lz: float = arms.gk.y * float(_lever["z"]) / float(_lever["h"])
		var ly: float = (_lever["b"] as Vector3).y
		(_lever["n"] as Node3D).transform = Transform3D(Basis(Vector3.RIGHT, Vector3(lx, 1.0, lz), Vector3.BACK), Vector3(-lx * ly, 0.0, -lz * ly))
	var l := arms.hands[0]
	var r := arms.hands[1]
	var at := Vector4(l.a, PI - r.a, 1.0 - l.op, 1.0 - r.op)
	for m in _rim_mats:
		m.set_shader_parameter("hand_at", at)


## Traînée d'une roue abîmée, qui tire le volant de son côté.
func _pull(k: int) -> float:
	return 1.0 if car.lost[k] else (0.6 if car.tf[k] == 2 else (0.2 if car.tf[k] == 1 else 0.0))


## Choc reçu (Car.hurt) : direction dans le repère de la voiture, variation de vitesse (m/s).
func hit(nx: float, nz: float, dv: float) -> void:
	arms.hit(nx, nz, dv)


func _physics_process(dt: float) -> void:
	if not is_instance_valid(car):
		return
	# Aiguilles : un peu d'inertie, comme de vraies aiguilles.
	var k := minf(1.0, dt * 14.0) if dt > 0.0 else 1.0
	var tg := [
		clampf(car.rpm / _tach_max, 0.0, 1.04) if car.alive else 0.0,
		clampf(absf(car.speed) * 3.6 / _spd_max, 0.0, 1.03),
		clampf(0.48 + (1.0 - car.hp / 100.0) * 0.6, 0.0, 1.0),
		clampf(0.92 - Car.sim_t / 900.0, 0.12, 1.0),
	]
	for i in 4:
		_nv[i] += (float(tg[i]) - float(_nv[i])) * (k if i < 2 else k * 0.1)
		if not hab.is_empty():
			continue
		var a := deg_to_rad(-135.0 + 270.0 * float(_nv[i])) if i < 2 else deg_to_rad(-60.0 + 120.0 * float(_nv[i]))
		_needles[i].rotation.z = a
	for d in _dials:
		var v: float = [_nv[0] * _tach_max, _nv[1] * _spd_max, _nv[2]][["rpm", "kmh", "temp"].find(d["k"])]
		(d["n"] as Node3D).rotation.z = deg_to_rad(lerpf(d["a"][0], d["a"][1], clampf(v / float(d["max"]), 0.0, 1.02)))
	if not _chf.is_empty():
		var kmh := int(roundf(absf(car.speed) * 3.6))
		if kmh != _chv:
			_chv = kmh
			for c in _chf:
				var u: int = [1, 10, 100][c["r"]]
				(c["n"] as Node3D).visible = (c["r"] == 0 or kmh >= u) and floori(float(kmh) / u) % 10 == c["d"]
	# Témoins (bits : moteur, huile, batterie, température, pneu, frein, phares, feu).
	var w := 0
	var t := Car.sim_t
	if t < 1.2:
		w = 255
	else:
		var hp := car.hp
		if hp < 50.0 or car.mis_t > 0.0:
			w |= 1
		if hp < 25.0:
			w |= 2
		if hp < 15.0 or not car.alive:
			w |= 4
		if hp < 35.0:
			w |= 8
		for i in 4:
			if car.tf[i] >= 1 or car.lost[i]:
				w |= 16
		if car.in_hb:
			w |= 32
		if Weather.night:
			w |= 64
		var dm := car.damage
		if dm and (dm._fire_on or t < dm._ef_t) and fmod(t, 0.5) < 0.3:
			w |= 128
	_warn.set_shader_parameter("warn", w)
	# Rétroéclairage la nuit.
	var lit := 1.0 if Weather.night else 0.0
	if lit != _lit:
		_lit = lit
		_gauge.set_shader_parameter("back", lit)
		_label.set_shader_parameter("back", lit)
		_needle_mat.set_shader_parameter("emission_k", 2.2 * lit)
		for n: String in _hab_mats:
			if n.begins_with("ck_mark"):
				(_hab_mats[n] as ShaderMaterial).set_shader_parameter("emission_k", 0.55 * lit)
	_bounce_upd()
	# Vitres de dedans : fissures (brk), boue, pluie qui coule et file avec la vitesse.
	if car.damage and not _glass_mats.is_empty():
		var rain := 0.0
		var cam := CarCamera.inst
		if cam and is_instance_valid(cam) and cam.get_parent() is Main and (cam.get_parent() as Main).weather:
			rain = (cam.get_parent() as Main).weather.r
		var gs := car.damage.pn_v
		var changed := gs != _g_brk or absf(car.dirt - _g_dirt) > 0.005 or rain != _g_rain
		if rain > 0.01:
			var v := absf(car.speed)
			_flow += Vector2(0.05 - v * 0.02, v * 0.025) * dt
			_flow = Vector2(fposmod(_flow.x, 64.0), fposmod(_flow.y, 64.0))
			changed = true
		if changed:
			_g_brk = gs
			_g_dirt = car.dirt
			_g_rain = rain
			for m in _glass_mats:
				m.set_shader_parameter("pn", car.damage.pn)
				m.set_shader_parameter("dirt", car.dirt)
				m.set_shader_parameter("rain", rain)
				m.set_shader_parameter("flow", _flow)


## Lumière du ciel entrée par les vitres et renvoyée par l'habitacle : le sol n'éclaire presque pas, sans elle
## le dessous du toit et le bas de la planche sont noirs. Suit la météo et la nuit ; envoyée si elle change.
func _bounce_upd() -> void:
	var cam := CarCamera.inst
	if cam == null or not is_instance_valid(cam) or not cam.get_parent() is Main:
		return
	var w: Weather = (cam.get_parent() as Main).weather
	if w == null or w.env == null:
		return
	var b := w._hemi_s.srgb_to_linear() * w.env.ambient_light_energy
	if absf(b.b - _bounce.b) + absf(b.r - _bounce.r) < 0.01:
		return
	_bounce = b
	var v := Vector3(b.r, b.g, b.b)
	for m: ShaderMaterial in _mats.values() + _hab_mats.values() + [_suit, _stripe] + _rim_mats:
		m.set_shader_parameter("bounce", v)
	for m in _liner_mats:
		m.set_shader_parameter("bounce", v)


# ================================================================ construction

func _add(part: String, xf: Transform3D, parent: Node3D = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = part
	var mesh: Mesh = _kit[part]
	mi.mesh = mesh
	mi.transform = xf
	for s in mesh.get_surface_count():
		var sm := mesh.surface_get_material(s)
		var key := sm.resource_name if sm else ""
		mi.set_surface_override_material(s, _mat_for(key))
	_shadow(mi)
	(parent if parent else self as Node3D).add_child(mi)
	return mi


func _shadow(mi: GeometryInstance3D) -> void:
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if Quality.hq() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _mat_for(key: String) -> Material:
	match key:
		"ck_gauge":
			return _gauge
		"ck_warn":
			return _warn
		"ck_label":
			return _label
		"ck_needle":
			return _needle_mat
		"ck_cage":
			return _cage_mat()
		"ck_face":
			return _face if _face else _mats["ck_panel"]
		"ck_suit":
			return _suit
		"ck_stripe":
			return _stripe
	return _mats.get(key, _mats["ck_plastic"])


## Pièces d'un fichier du kit (commun, ou planche de bord d'une famille), lues une fois.
static func _load_kit(file: String) -> void:
	if _kit.has("@" + file):
		return
	_kit["@" + file] = true
	var root := (load(TEX + file + ".glb") as PackedScene).instantiate()
	for n in root.find_children("*", "MeshInstance3D", true, false):
		_kit[String(n.name)] = (n as MeshInstance3D).mesh
	root.free()


static func _texture(n: String) -> Texture2D:
	if not _tex.has(n):
		var t: Texture2D = load(TEX + n)
		if n.begins_with("ck_fab_") or n.begins_with("ck_in_") or n.begins_with("ck_gl_") or n.begins_with("ck_gn_"):
			# Importées avec les réglages par défaut (sans mipmaps) : les ajouter, sinon la trame scintille au loin.
			var im := t.get_image()
			if im and not im.has_mipmaps() and not im.is_compressed():
				im.generate_mipmaps()
				t = ImageTexture.create_from_image(im)
		_tex[n] = t
	return _tex[n]


func _make_mats() -> void:
	var lv := Quality.level()
	var sh: Shader = load("res://shaders/cockpit.gdshader")
	if _mats_lv != lv:
		_mats_lv = lv
		_mats_by.clear()
	if not _mats_by.has(fam):
		_mats_by[fam] = _family_mats(sh, lv)
	_mats = _mats_by[fam]
	_suit = _cloth("ck_suit", car.pilot["s"], 0.74)
	_stripe = _cloth("ck_stripe", car.pilot["a"], 0.9)
	if fam == "classic":
		_face = _shader_mat(sh, [car.paint_color, 0.22, 0.05, "plastic", 2.0, 0.1, 0.15, Vector3.ZERO, 0.0], lv)
	# Propres à cette voiture : combiné (cadrans diesel des camions, zone rouge), aiguilles, vitres.
	var gs: Shader = load("res://shaders/cockpit_gauge.gdshader")
	_gauge = ShaderMaterial.new()
	_gauge.shader = gs
	_gauge.set_shader_parameter("atlas", _texture("ck_gauges.png"))
	_gauge.set_shader_parameter("mode", 0)
	_gauge.set_shader_parameter("dial_off", Vector2(0.0, 400.0 / 1024.0) if _tach_max < 5000.0 else Vector2.ZERO)
	_gauge.set_shader_parameter("red_from", clampf(car.red / _tach_max, 0.3, 1.0))
	_warn = _gauge.duplicate() as ShaderMaterial
	_warn.set_shader_parameter("mode", 1)
	_label = _gauge.duplicate() as ShaderMaterial
	_label.set_shader_parameter("mode", 2)
	_needle_mat = _shader_mat(sh, [Color(1.0, 0.42, 0.08), 0.4, 0.0, "", 1.0, 0.0, 0.0, Vector3.ZERO, 0.0], lv)
	_needle_mat.set_shader_parameter("emission", Color(1.0, 0.35, 0.05))


## Tissu de la famille à la couleur du pilote ; l : assombri, l'éclairage de l'habitacle le rend plus clair que dehors.
func _cloth(k: String, c: int, l: float) -> ShaderMaterial:
	var m := (_mats[k] as ShaderMaterial).duplicate() as ShaderMaterial
	var v := Shop.color(c)
	m.set_shader_parameter("albedo", Color(v.r * l, v.g * l, v.b * l))
	return m


## Matériaux communs d'une famille : MATS remplacé par ses fiches ; ck_stitch, la gaine cousue, reprend ck_vinyl.
func _family_mats(sh: Shader, lv: int) -> Dictionary:
	var fd: Dictionary = FAMILIES[fam]
	var defs := MATS.duplicate()
	defs.merge(fd["mats"], true)
	defs["ck_stitch"] = defs["ck_vinyl"]
	var out := {}
	for k: String in defs:
		var m := _shader_mat(sh, defs[k], lv)
		if k in CLOTH:
			m.set_shader_parameter("cloth", 0.9)
		if k == "ck_pillar":
			m.set_shader_parameter("near_k", 0.025)
		if lv >= 1:
			if k == "ck_fabric" or (k == "ck_inlay" and fd["inlay"]):
				m.set_shader_parameter("tile", true)
				m.set_shader_parameter("tile_tex", _texture(("ck_fab_%s.jpg" if k == "ck_fabric" else "ck_in_%s.jpg") % fam))
			elif k == "ck_stitch" or (k == "ck_pillar" and fd["psew"]):
				m.set_shader_parameter("sew", true)
				m.set_shader_parameter("sew_color", fd["sew"])
			if lv >= 2 and k in DUSTY:
				m.set_shader_parameter("dust", 1.0)
		out[k] = m
	out["ck_glove"] = _glove_mat(sh, lv)
	return out


## Gant de la famille : patron cousu (couleur ; relief et rugosité), ou trois teintes sans texture en Low.
func _glove_mat(sh: Shader, lv: int) -> ShaderMaterial:
	var c := CarArms.tints(fam)
	var m := _shader_mat(sh, [Color(c[0][0], c[0][1], c[0][2]), 0.8, 0.0, "", 1.0, 1.15, 1.0, Vector3.ZERO, 0.0], lv)
	m.set_shader_parameter("glove", true)
	if lv >= 1:
		m.set_shader_parameter("hq", true)
		m.set_shader_parameter("nr_tex", _texture("ck_gn_%s.jpg" % fam))
		m.set_shader_parameter("det_tex", _texture("ck_detail.jpg"))
		m.set_shader_parameter("uv_scale", 1.0)
		m.set_shader_parameter("nr_amt", 1.15)
		m.set_shader_parameter("rough_tex", 1.0)
		m.set_shader_parameter("tile", true)
		m.set_shader_parameter("tile_scale", 1.0)
		m.set_shader_parameter("tile_tex", _texture("ck_gl_%s.jpg" % fam))
	else:
		m.set_shader_parameter("glove_1", Color(c[1][0], c[1][1], c[1][2]))
		m.set_shader_parameter("glove_2", Color(c[2][0], c[2][1], c[2][2]))
	return m


static func _shader_mat(sh: Shader, d: Array, lv: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("albedo", d[0])
	m.set_shader_parameter("roughness", d[1])
	m.set_shader_parameter("metallic", d[2])
	var tx: String = d[3]
	var hq := lv >= 1 and tx != ""
	m.set_shader_parameter("hq", hq)
	if hq:
		m.set_shader_parameter("nr_tex", _texture("ck_%s.jpg" % tx))
		m.set_shader_parameter("det_tex", _texture("ck_detail.jpg"))
		m.set_shader_parameter("uv_scale", d[4])
		m.set_shader_parameter("nr_amt", d[5])
		m.set_shader_parameter("rough_tex", d[6])
		m.set_shader_parameter("det_ch", d[7])
		m.set_shader_parameter("det_amt", d[8])
	return m


## Arceau : tubes noir satiné.
func _cage_mat() -> ShaderMaterial:
	if has_meta("cage_mat"):
		return get_meta("cage_mat")
	var m := _shader_mat(load("res://shaders/cockpit.gdshader"), [Color(0.075, 0.077, 0.082), 0.38, 0.2, "paint", 9.0, 0.25, 0.3, Vector3.ZERO, 0.0], Quality.level())
	if Quality.level() >= 1:
		m.set_shader_parameter("tri", true)
	set_meta("cage_mat", m)
	return m


## Doublure intérieure de la tôle et verre vu de dedans : un enfant de chaque maillage de la caisse
## (même maillage partagé, donc déformé en même temps par car_damage.gd).
func _line_body() -> void:
	var dm := car.damage
	if dm == null:
		return
	var liner := ShaderMaterial.new()
	liner.shader = load("res://shaders/cockpit_liner.gdshader")
	liner.set_shader_parameter("belt", float(f["belt"]))
	liner.set_shader_parameter("hq", Quality.level() >= 1)
	liner.set_shader_parameter("axis_y", (float(f["floor"]) + float(f["roof_in"])) * 0.5)
	# Garnitures de la famille : ciel de toit et panneau de portière (jusqu'à 6 cm du passage de roue avant).
	var fd: Dictionary = FAMILIES[fam]
	var pillar: Color = fd["mats"]["ck_pillar"][0] if hab.is_empty() else HAB_LINER
	# Limite de l'habitacle vers l'avant : 8 cm derrière la ligne du pare-brise [z en bas, recul par mètre de hauteur, y du bas].
	var front := Vector3(float(f["zb"]) - 0.08, maxf(0.0, float(f["zb"]) - float(f["zt"])) / maxf(0.1, float(f["y1"]) - float(f["y0"])), float(f["y0"]))
	liner.set_shader_parameter("front", front)
	liner.set_shader_parameter("pillar_color", pillar)
	var lo := float(f["floor"]) + 0.1
	var ez: float = (f["eye"] as Vector3).z
	var ax: Array = VehicleTypes.meta(car.type_id).get("axles", [9.0])
	var zf := minf(ez + 1.0, float(ax[0]) - float(VehicleTypes.TYPES[car.type_id]["wr"]) - 0.06)
	if not hab.is_empty():
		lo = 9.0                                 # garnitures de porte modelées : pas de panneau dessiné sur la tôle
	liner.set_shader_parameter("door", Vector4(lo, maxf(float(f["belt"]) - 0.012, lo + 0.05), ez - 0.62, zf))
	liner.set_shader_parameter("trim", Vector3(minf(float(f["body_in"]) - 0.16, float(f["side_x"]) - 0.1), float(f["y1"]) - 0.012, 0.04))
	liner.set_shader_parameter("head_color", fd["head"] if hab.is_empty() else HAB_LINER)
	liner.set_shader_parameter("door_color", fd["door"] if hab.is_empty() else HAB_LINER)
	liner.set_shader_parameter("sew_color", fd["sew"])
	liner.set_shader_parameter("fabric_color", fd["mats"]["ck_fabric"][0])
	if Quality.level() >= 1:
		liner.set_shader_parameter("det_tex", _texture("ck_detail.jpg"))
		liner.set_shader_parameter("tile", true)
		liner.set_shader_parameter("tile_tex", _texture("ck_fab_%s.jpg" % fam))
	var aperture := _window(car.type_id)
	var fixed := aperture.has("texture")
	if fixed:
		_set_window(liner, aperture, true)
	# Le matériau de chaque voiture est déjà indépendant. Activer la découpe seulement sur celle suivie en cockpit,
	# y compris les garnitures qui suivent les ouvrants. Tôle peinte des montants et des cadres de porte aperçue du
	# siège : à la teinte de la garniture (ck_frame), aussi sur les modèles dont la coque est déjà percée.
	for mat in dm._mats:
		var sm := mat as ShaderMaterial
		if sm == null or sm.shader == null:
			continue
		var paint := sm.shader.resource_path == "res://shaders/car_paint.gdshader"
		if not paint and not (fixed and sm.shader.resource_path == "res://shaders/car_part.gdshader"):
			continue
		if fixed:
			_set_window(sm, aperture, false)
		else:
			sm.set_shader_parameter("ck_sd", Vector2(float(f["side_x"]), 0.0))
		if paint:
			sm.set_shader_parameter("ck_tint", Color(pillar.r * 0.85, pillar.g * 0.85, pillar.b * 0.85))
			sm.set_shader_parameter("ck_front", front)
			sm.set_shader_parameter("ck_belt", float(f["belt"]) - 0.14)
		_cut_mats.append(sm)
	var hm := _headliner(car.type_id) if hab.is_empty() else null
	if hm:
		var hl := MeshInstance3D.new()
		hl.mesh = hm
		hl.material_override = liner.duplicate()
		(hl.material_override as ShaderMaterial).set_shader_parameter("ck_cut", false)
		(hl.material_override as ShaderMaterial).set_shader_parameter("trim", Vector3(9.0, -9.0, 0.0))
		_liner_mats.append(hl.material_override)
		hl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(hl)
	_glass = ShaderMaterial.new()
	_glass.shader = load("res://shaders/cockpit_glass_hq.gdshader" if Quality.hq() else "res://shaders/cockpit_glass.gdshader")
	_glass.set_shader_parameter("win", dm.win)
	_glass.set_shader_parameter("drops_tex", _texture("ck_drops.png"))
	_glass.set_shader_parameter("axis_y", (float(f["floor"]) + float(f["roof_in"])) * 0.5)
	var E: Vector3 = f["eye"]
	var cab := AABB(Vector3(-3.0, float(f["floor"]) - 0.3, E.z - 2.5), Vector3(6.0, 4.0, float(f["zb"]) - E.z + 2.9))
	var bi: float = f["body_in"]
	var inner := AABB(Vector3(-bi + 0.1, float(f["y0"]) - 0.05, E.z - 0.6), Vector3(bi * 2.0 - 0.2, float(f["roof_in"]) - float(f["y0"]), float(f["zb"]) - E.z + 0.5))
	for n in car.model.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null or not mi.visible:
			continue
		var fixed_glass: bool = fixed and mi.material_override != null and mi.material_override.get_meta("cockpit_fixed_glass", false) == true
		if not fixed_glass and String(mi.name).begins_with("static__"):
			if String(mi.name).begins_with("static__cell__"):
				continue      # cellule fixe de l'habitacle : toujours là
			# Décor posé sur la tôle qui traverse l'habitacle (bande de capot du coupé...).
			var sb := _rel(mi, car.model) * mi.get_aabb()
			if sb.intersects(inner) and maxf(absf(sb.position.x), absf(sb.end.x)) < bi:
				_hide.append(mi)
			continue
		var mat: Material
		if mi.material_override == dm.paint:
			mat = liner
		elif fixed_glass or (dm.glass_mat and mi.material_override == dm.glass_mat):
			mat = _glass
		else:
			continue
		if not cab.intersects(_rel(mi, car.model) * mi.get_aabb()) or String(mi.get_parent().name).begins_with("piece_mir"):
			continue                     # rétroviseurs extérieurs : pas de doublure
		# Une copie par maillage : rentrée vers l'habitacle et bruits dans le repère de la voiture.
		mat = mat.duplicate() as ShaderMaterial
		(mat as ShaderMaterial).set_shader_parameter("loc", Projection(_rel(mi, car.model)))
		if mat.shader == _glass.shader:
			if fixed_glass:
				_set_window(mat, aperture, true)
			_glass_mats.append(mat)
		else:
			_liner_mats.append(mat)
		var d := MeshInstance3D.new()
		d.mesh = mi.mesh
		d.material_override = mat
		d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		d.visible = false
		mi.add_child(d)
		_extra.append(d)


static func _rel(n: Node3D, root: Node) -> Transform3D:
	var x := Transform3D.IDENTITY
	var p: Node = n
	while p != null and p != root:
		if p is Node3D:
			x = (p as Node3D).transform * x
		p = p.get_parent()
	return x


# ================================================================ mesures du véhicule

## Mesures de l'habitacle, prises une fois par modèle sur ses vitres et sa tôle d'origine :
## pare-brise (bas y0 et zb au milieu, haut y1 et zt, coin bas pb et haut pt du montant),
## vitre du pilote (ceinture belt, x side_x, avant side_zf), pavillon (roof_in), largeur intérieure
## au pilote (body_in) et à l'auvent (cowl_hw), plancher et œil du pilote.
static func _fit(id: String, cockpit_fit := true) -> Dictionary:
	var cache_key := id + (("_xq" if Quality.xq() else "") if cockpit_fit else "_damage")
	if _fits.has(cache_key):
		return _fits[cache_key]
	var t: Dictionary = VehicleTypes.TYPES[id]
	var m: Dictionary = VehicleTypes.meta(id)
	var cab: Dictionary = m.get("cab", {"w": float(t["W"]) * 0.8, "yb": 0.9, "yt": 1.35, "zf": 0.4, "rf": 0.0})
	var yb: float = cab["yb"]
	var yt: float = cab["yt"]
	var zf: float = float(cab["zf"]) - float(cab.get("rf", 0.0)) * 0.62
	var ez := zf - 0.72
	var glass := PackedVector3Array()
	var paint := PackedVector3Array()
	var root := (load("res://assets/vehicles/%s.glb" % id) as PackedScene).instantiate() as Node3D
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var bits := String(mi.name).split("__")
		if bits.size() < 3 or mi.mesh == null:
			continue
		var x := _rel(mi, root)
		if bits[0] == "def" and bits[1] == "glass":
			for p in mi.mesh.get_faces():
				glass.append(x * p)
		elif bits[2] == "paint":
			for p in mi.mesh.get_faces():
				paint.append(x * p)
	root.free()
	# Vitres : faces orientées vers l'extérieur (depuis le centre de l'habitacle).
	var cc := Vector3(0.0, (yb + yt) * 0.5, zf - 0.8)
	var ws := PackedVector3Array()
	var sd := PackedVector3Array()
	var roof_pts := PackedVector3Array()   # dessous du pavillon (tôle et vitre de toit éventuelle)
	for i in range(0, glass.size() - 2, 3):
		var a := glass[i]
		var b := glass[i + 1]
		var c := glass[i + 2]
		var nr := (b - a).cross(c - a)
		if nr.length_squared() < 1e-12:
			continue
		nr = nr.normalized()
		var ce := (a + b + c) / 3.0
		if nr.dot(ce - cc) < 0.0:
			nr = -nr
		if absf(nr.y) > 0.7 and ce.y > yt - 0.25:
			roof_pts.append_array([a, b, c])
		elif nr.z > 0.4 and ce.z > zf - 0.6:
			ws.append_array([a, b, c])
		elif nr.x > 0.6 and absf(ce.z - ez) < 1.2:
			sd.append_array([a, b, c])
	var y0 := yb + 0.05
	var y1 := yt - 0.03
	var zb := zf + 0.2
	var zt := zf
	var pb := Vector3(float(cab["w"]) * 0.4, y0, zb)
	var pt := Vector3(float(cab["w"]) * 0.4, y1, zt)
	if ws.size() > 0:
		y0 = 1e9
		y1 = -1e9
		for p in ws:
			y0 = minf(y0, p.y)
			y1 = maxf(y1, p.y)
		var h := y1 - y0
		zb = -1e9
		zt = 1e9
		pb = Vector3(-1.0, 0, 0)
		pt = Vector3(-1.0, 0, 0)
		for p in ws:
			if p.y < y0 + 0.04:
				zb = maxf(zb, p.z)
			if p.y > y1 - 0.04:
				zt = minf(zt, p.z)
			var q := Vector3(absf(p.x), p.y, p.z)
			if p.y < y0 + 0.04 and q.x > pb.x:
				pb = q
			if p.y > y1 - h * 0.2 and q.x > pt.x:
				pt = q
	var aperture := _window(id) if cockpit_fit else {}
	if aperture.has("opening"):
		var op: Dictionary = aperture["opening"]
		y0 = op["y0"]
		y1 = op["y1"]
		zb = op["zb"]
		zt = op["zt"]
		pb = op["pb"]
		pt = op["pt"]
		# Œil à 1 m du milieu du pare-brise ; reculé si la vitre latérale commence à plus de 36 degrés de côté (montant
		# large), sans descendre sous 12 degrés de vue vers le haut du pare-brise (pare-brise bas : plus près).
		var h := (y1 - y0) * 0.42
		var sa := _side_at(aperture, y1 - h)
		var e0 := float(op["zm"]) - 1.0
		if sa.is_finite():
			e0 = minf(e0, sa.x - (sa.y - float(cab["w"]) * 0.21) / 0.727)
		ez = minf(zt - 0.30, maxf(ez, maxf(e0, zt - h / 0.213)))
	var belt := yb
	var side_x := float(cab["w"]) * 0.5
	var side_zf := zf
	if sd.size() > 0:
		belt = 1e9
		side_x = 0.0
		side_zf = -1e9
		for p in sd:
			belt = minf(belt, p.y)
			side_x = maxf(side_x, p.x)
			side_zf = maxf(side_zf, p.z)
	# Tôle : pavillon au-dessus de la tête, largeur au niveau de la ceinture et de l'auvent.
	var roof := -1e9
	var bw := side_x
	var cw := 0.0
	for i in range(0, paint.size() - 2, 3):
		var ce := (paint[i] + paint[i + 1] + paint[i + 2]) / 3.0
		# Pas la tôle derrière le pare-brise : le ciel de toit descendrait devant.
		if ce.y > y1 - 0.15 and absf(((paint[i + 1] - paint[i]).cross(paint[i + 2] - paint[i])).normalized().y) > 0.7 \
				and not _behind(aperture, ce) and not (_behind(aperture, paint[i]) and _behind(aperture, paint[i + 1])):
			roof_pts.append_array([paint[i], paint[i + 1], paint[i + 2]])
	for p in paint:
		if absf(p.z - ez) < 0.3 and absf(p.x) < 0.3 and p.y > y0:
			roof = maxf(roof, p.y)
		if absf(p.z - ez) < 0.25 and absf(p.y - belt) < 0.12:
			bw = maxf(bw, absf(p.x))
		if absf(p.z - (zb - 0.15)) < 0.2 and absf(p.y - y0) < 0.15:
			cw = maxf(cw, absf(p.x))
	if roof < y1:
		roof = y1 + 0.05
	var roof_in := roof - 0.04
	var body_in := bw - 0.05
	var cowl_hw := minf(cw - 0.06, body_in) if cw > 0.3 else body_in
	# Œil : derrière le volant (à gauche, ou à droite selon side), sous le pavillon, au-dessus de l'auvent.
	var e := Vector3(float(cab["w"]) * 0.21, yb + (yt - yb) * 0.62, ez)
	e.x = minf(e.x, body_in - 0.3) * side(id)
	# Pare-brise très incliné : zf recule avec le haut du pare-brise et l'œil finissait derrière la paroi
	# arrière des cabines courtes (dépanneuse). Il reste donc à 1,17 m au plus du bas du pare-brise.
	if aperture.has("opening"):
		e.y = lerpf(y0, y1, 0.58)
		e.y = clampf(minf(e.y, roof_in - 0.14), y0 + minf(0.12, (y1 - y0) * 0.3), roof_in - 0.08)
	else:
		e.z = maxf(e.z, zb - 1.17)
		e.y = clampf(minf(e.y, roof_in - 0.14), y0 + 0.12, roof_in - 0.08)
	var hx := _hab(id) if cockpit_fit else {}
	if not hx.is_empty():                        # habitacle modelé : œil à sa place derrière le volant du modèle
		var q: Array = hx["volant"]["x"]["oeil"]
		e = Vector3(q[0], q[1], q[2])
	var cat: String = t["cat"]
	var drop := 1.25 if cat == "truck" else (1.06 if cat == "x4" else (1.0 if cat == "suv" else 0.96))
	var fl := maxf(e.y - drop, float(m.get("bot", 0.2)) + 0.05)
	var r := {"eye": e, "y0": y0, "y1": y1, "zb": zb, "zt": zt, "pb": pb, "pt": pt, "belt": belt,
		"side_x": side_x, "side_zf": side_zf, "roof_in": roof_in, "body_in": body_in, "cowl_hw": cowl_hw, "floor": fl,
		"roof_pts": roof_pts,
		# Pente du regard vers le haut du pare-brise (20 degrés au plus) : les pare-soleil restent au-dessus.
		"up": clampf((y1 - e.y) / maxf(0.1, zt - e.z), 0.1, 0.36)}
	_fits[cache_key] = r
	return r


const WN := 256                 # points par côté des vitres projetées


## Vitres d'un modèle, mesurées une fois à l'ouverture du cockpit (aucune modification des GLB ; même méthode que ckWin
## du jeu web) : triées une par une, puis projetées, pare-brise sur XY (profondeur z), vitres latérales sur ZY
## (profondeur |x|). rim, side : grilles {lo, span, d} (_raster) ; opening : mesures du pare-brise devant le conducteur.
## Coque pleine sous un vitrage posé dessus : aussi la découpe (rect, rect_s, fd, sd, texture : rg = pare-brise,
## profondeur et présence ; ba = côtés). Pas de découpe si la coque est déjà percée.
static func _window(id: String) -> Dictionary:
	var path := "res://assets/vehicles/%s.glb" % id
	var xq := "res://assets/vehicles/xq/%s.glb" % id
	if Quality.xq() and ResourceLoader.exists(xq):
		path = xq
	if _windows.has(path):
		return _windows[path]
	var cab: Dictionary = VehicleTypes.meta(id).get("cab", {})
	var yb := float(cab.get("yb", 0.9))
	var yt := float(cab.get("yt", 1.35))
	var zf := float(cab.get("zf", 0.4)) - float(cab.get("rf", 0.0)) * 0.62
	var out := {}
	_windows[path] = out
	var panes: Array[Dictionary] = []
	var root := (load(path) as PackedScene).instantiate() as Node3D
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var bits := String(mi.name).split("__")
		if bits.size() < 3 or bits[2] != "glass" or mi.mesh == null or not (bits[0] == "static" or bits[0] == "def"):
			continue
		_panes(mi.mesh, _rel(mi, root), bits[0] == "static", panes)
	root.free()
	# Pare-brise : la vitre la plus en avant de la cabine (et sa voisine : deux parties sur le car) ; phares, lunette
	# et toit vitré exclus.
	var fr: Array[Dictionary] = []
	var sides := PackedVector3Array()
	for q in panes:
		if q["a"] < 0.08 or q["y"] < yb - 0.1 or q["y"] > yt + 0.1:
			continue
		if q["a"] > 0.5 and q["nz"] > 0.25 and q["nz"] > q["nx"] and q["z"] > zf - 0.2:
			fr.append(q)
		elif q["nx"] > q["nz"] and q["nx"] > 0.4:
			for v: Vector3 in q["t"]:
				sides.append(Vector3(v.z, v.y, absf(v.x)))
	if fr.is_empty():
		return out
	fr.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["z"] > b["z"])
	var ws := PackedVector3Array()
	for q in fr:
		if float(fr[0]["z"]) - float(q["z"]) < 0.3:
			ws.append_array(q["t"])
	var r := _raster(ws)
	if r.is_empty():
		return out
	_notch(r["d"])
	out["rim"] = r
	var sr := _raster(sides)
	if not sr.is_empty():
		out["side"] = sr
	# Mesures sur la colonne du conducteur.
	var d: PackedFloat32Array = r["d"]
	var lo: Vector2 = r["lo"]
	var span: Vector2 = r["span"]
	var col := clampi(int((float(cab.get("w", 1.5)) * 0.21 - lo.x) / span.x * WN), 0, WN - 1)
	var ba := 0
	var bb := WN - 1
	while ba < WN and d[ba * WN + col] < -999.0:
		ba += 1
	while bb > ba and d[bb * WN + col] < -999.0:
		bb -= 1
	if bb - ba < 12:
		return out
	bb += 1
	var y0 := lo.y + float(ba) / WN * span.y
	var y1 := lo.y + float(bb) / WN * span.y
	var zb := d[(ba + 2) * WN + col]
	var zt := d[(bb - 3) * WN + col]
	var rb := ba + int((bb - ba) * 0.12)
	var rt := ba + int((bb - ba) * 0.76)
	var xb := 0.0
	var xt := 0.0
	for x in WN:
		var px := absf(lo.x + (x + 0.5) / WN * span.x)
		if d[rb * WN + x] > -999.0:
			xb = maxf(xb, px)
		if d[rt * WN + x] > -999.0:
			xt = maxf(xt, px)
	out["opening"] = {"y0": y0, "y1": y1, "zb": zb, "zt": zt, "zm": d[((ba + bb) >> 1) * WN + col],
		"pb": Vector3(xb, y0, zb), "pt": Vector3(xt, y1, zt)}
	if not fr[0]["cut"]:
		return out
	var px8 := PackedByteArray()
	px8.resize(WN * WN * 4)
	out["rect"] = Vector4(lo.x, lo.y, span.x, span.y)
	out["fd"] = _pack(r, px8, 0)
	out["rect_s"] = Vector4(1e4, 1e4, 1.0, 1.0)
	out["sd"] = Vector2.ZERO
	if not sr.is_empty():
		var sl: Vector2 = sr["lo"]
		var ss: Vector2 = sr["span"]
		out["rect_s"] = Vector4(sl.x, sl.y, ss.x, ss.y)
		out["sd"] = _pack(sr, px8, 2)
	out["texture"] = ImageTexture.create_from_image(Image.create_from_data(WN, WN, false, Image.FORMAT_RGBA8, px8))
	return out


## Ajoute à out les vitres du maillage (morceaux soudés à 2 mm) : t triangles, a aire doublée, nx et nz orientation
## moyenne, y et z du centre, cut (posée sur une coque pleine). Pare-brise et vitres latérales d'un seul tenant (Titan
## en xHigh) : séparés d'après l'orientation des facettes.
static func _panes(mesh: Mesh, xf: Transform3D, cut: bool, out: Array[Dictionary]) -> void:
	for si in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(si)
		var P: PackedVector3Array = xf * (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		var I: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(P.size()))
		var par := PackedInt32Array()
		par.resize(P.size())
		var seen := {}
		for i in P.size():
			par[i] = seen.get_or_add(Vector3i((P[i] * 500.0).round()), i)
		for t in range(0, I.size() - 2, 3):
			for e in 2:
				var a := CarGlass._root(par, I[t])
				var b := CarGlass._root(par, I[t + 1 + e])
				if a != b:
					par[b] = a
		var by := {}
		for t in range(0, I.size() - 2, 3):
			var k := CarGlass._root(par, I[t])
			if not by.has(k):
				by[k] = []
			(by[k] as Array).append_array([P[I[t]], P[I[t + 1]], P[I[t + 2]]])
		for k: int in by:
			var q := _pane(PackedVector3Array(by[k]), cut)
			if q["a"] > 1.0 and q["nx"] > 0.25 and q["nz"] > 0.25:
				var T: PackedVector3Array = q["t"]
				var front := PackedVector3Array()
				var side := PackedVector3Array()
				for i in range(0, T.size(), 3):
					var n := (T[i + 1] - T[i]).cross(T[i + 2] - T[i]).abs()
					if n.x > n.z:
						side.append_array(T.slice(i, i + 3))
					else:
						front.append_array(T.slice(i, i + 3))
				var sq := _pane(side, cut)
				if float(sq["a"]) < 0.12 * float(q["a"]):          # bords d'un pare-brise enveloppant (o1), pas une vitre latérale
					out.append(q)
					continue
				out.append(_pane(front, cut))
				out.append(sq)
			else:
				out.append(q)


static func _pane(t: PackedVector3Array, cut: bool) -> Dictionary:
	var a := 0.0
	var n := Vector3.ZERO
	var c := Vector3.ZERO
	for i in range(0, t.size(), 3):
		var x := (t[i + 1] - t[i]).cross(t[i + 2] - t[i])
		var l := x.length()
		a += l
		n += x.abs()
		c += (t[i] + t[i + 1] + t[i + 2]) * (l / 3.0)
	var k := 1.0 / maxf(a, 1e-9)
	return {"t": t, "a": a, "nx": n.x * k, "nz": n.z * k, "y": c.y * k, "z": c.z * k, "cut": cut}


## Triangles (u, v, profondeur) dessinés dans une grille WN x WN, la plus grande profondeur gagne (-1000 : vide).
static func _raster(t: PackedVector3Array) -> Dictionary:
	if t.is_empty():
		return {}
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for v in t:
		lo = lo.min(Vector2(v.x, v.y))
		hi = hi.max(Vector2(v.x, v.y))
	if hi.x - lo.x < 0.05 or hi.y - lo.y < 0.05:
		return {}
	lo -= Vector2.ONE * 0.02
	var span := hi + Vector2.ONE * 0.02 - lo
	var g := Vector2(WN, WN) / span
	var d := PackedFloat32Array()
	d.resize(WN * WN)
	d.fill(-1000.0)
	for i in range(0, t.size(), 3):
		var p := (Vector2(t[i].x, t[i].y) - lo) * g
		var q := (Vector2(t[i + 1].x, t[i + 1].y) - lo) * g - p
		var r := (Vector2(t[i + 2].x, t[i + 2].y) - lo) * g - p
		var det := q.cross(r)
		if absf(det) < 1e-5:
			continue
		var dq := t[i + 1].z - t[i].z
		var dr := t[i + 2].z - t[i].z
		var ku := r.y / det
		var kv := -q.y / det
		for y in range(maxi(0, floori(p.y + minf(0.0, minf(q.y, r.y)))), mini(WN, ceili(p.y + maxf(0.0, maxf(q.y, r.y))))):
			# Sur la ligne : poids u, v et 1 - u - v affines en x, tous positifs dans le triangle.
			var ty := y + 0.5 - p.y
			var mu := -ty * r.x / det
			var mv := q.x * ty / det
			var a := -1e9
			var b := 1e9
			for e: Vector2 in [Vector2(ku, mu), Vector2(kv, mv), Vector2(-ku - kv, 1.0 - mu - mv)]:
				if absf(e.x) < 1e-9:
					if e.y < 0.0:
						b = -1e9
				elif e.x > 0.0:
					a = maxf(a, -e.y / e.x)
				else:
					b = minf(b, -e.y / e.x)
			var x0 := maxi(0, ceili(a + p.x - 0.5001))
			var x1 := mini(WN - 1, floori(b + p.x - 0.4999))
			var tx := x0 + 0.5 - p.x
			var z := t[i].z + (ku * tx + mu) * dq + (kv * tx + mv) * dr
			var dz := ku * dq + kv * dr
			for k in range(y * WN + x0, y * WN + x1 + 1):
				if z > d[k]:
					d[k] = z
				z += dz
	return {"lo": lo, "span": span, "d": d}


## Échancrure du verre en haut du pare-brise (embase de rétroviseur) comblée : point vide avec du verre à gauche, à
## droite et plus bas ; le montant central du car, sans verre au-dessous, reste.
static func _notch(d: PackedFloat32Array) -> void:
	var low := PackedByteArray()
	low.resize(WN)
	for o in range(0, WN * WN, WN):
		var l := -1
		for x in WN:
			var v := d[o + x]
			if v < -999.0:
				continue
			if l >= 0 and x - l > 1:
				for k in range(l + 1, x):
					if low[k]:
						d[o + k] = lerpf(d[o + l], v, float(k - l) / (x - l))
			l = x
			low[x] = 1


## Écrit une grille dans deux canaux de px (o, o + 1) : profondeur sur 8 bits (moins de 1 cm), prolongée de 4 points
## autour des vitres pour rester juste après le lissage, et présence adoucie sur le bord. Rend [mini, étendue].
static func _pack(r: Dictionary, px: PackedByteArray, o: int) -> Vector2:
	var d: PackedFloat32Array = r["d"]
	var lo := 1e9
	var hi := -1e9
	for v in d:
		if v > -999.0:
			lo = minf(lo, v)
			hi = maxf(hi, v)
	if hi < lo:
		return Vector2.ZERO
	var sp := maxf(hi - lo, 0.01)
	var k := 255.0 / sp
	var edge := {}
	for y in range(1, WN - 1):
		for i in range(y * WN + 1, y * WN + WN - 1):
			if d[i] > -999.0:
				px[i * 4 + o] = int((d[i] - lo) * k)
				px[i * 4 + o + 1] = 255
				if d[i - 1] < -999.0 or d[i + 1] < -999.0 or d[i - WN] < -999.0 or d[i + WN] < -999.0:
					edge[i] = true
	# Bord : présence = part de verre des 9 points voisins (contour lisse au seuil de 0,5).
	var rim := {}
	for i: int in edge:
		for y in [-WN, 0, WN]:
			for x in [-1, 0, 1]:
				rim[i + x + y] = true
	for i: int in rim:
		if i < WN + 1 or i >= WN * WN - WN - 1:
			continue
		var c := 0
		for y in [-WN, 0, WN]:
			for x in [-1, 0, 1]:
				c += int(d[i + x + y] > -999.0)
		px[i * 4 + o + 1] = c * 255 / 9
	var done := {}
	for n in 4:
		var nx := {}
		for i: int in edge:
			for j: int in [i - 1, i + 1, i - WN, i + WN]:
				if j >= 0 and j < WN * WN and d[j] < -999.0 and not done.has(j):
					done[j] = true
					px[j * 4 + o] = px[i * 4 + o]
					nx[j] = true
		edge = nx
	return Vector2(lo, sp)


## Point à moins de 22 cm du pare-brise d'une coque pleine (tôle retirée par la découpe).
static func _behind(w: Dictionary, p: Vector3) -> bool:
	if not w.has("texture"):
		return false
	var r: Dictionary = w["rim"]
	var c := ((Vector2(p.x, p.y) - (r["lo"] as Vector2)) / (r["span"] as Vector2) * WN).floor()
	if c.x < 0.0 or c.y < 0.0 or c.x >= WN or c.y >= WN:
		return false
	var d: float = (r["d"] as PackedFloat32Array)[int(c.y) * WN + int(c.x)]
	return d > -999.0 and absf(p.z - d) < 0.22


## Bord avant de la vitre latérale à la hauteur y : (z, |x|), ou INF s'il n'y en a pas.
static func _side_at(w: Dictionary, y: float) -> Vector2:
	if not w.has("side"):
		return Vector2.INF
	var r: Dictionary = w["side"]
	var d: PackedFloat32Array = r["d"]
	var lo: Vector2 = r["lo"]
	var span: Vector2 = r["span"]
	var j := floori((y - lo.y) / span.y * WN)
	if j < 0 or j >= WN:
		return Vector2.INF
	for i in range(WN - 1, -1, -1):
		if d[j * WN + i] > -999.0:
			return Vector2(lo.x + float(i) / WN * span.x, d[j * WN + i])
	return Vector2.INF


static func _set_window(mat: ShaderMaterial, aperture: Dictionary, active: bool) -> void:
	mat.set_shader_parameter("ck_rect", aperture["rect"])
	mat.set_shader_parameter("ck_rect_s", aperture["rect_s"])
	mat.set_shader_parameter("ck_fd", aperture["fd"])
	mat.set_shader_parameter("ck_sd", aperture["sd"])
	mat.set_shader_parameter("ck_win", aperture["texture"])
	mat.set_shader_parameter("ck_cut", active)


## Hauteur du ciel de toit en (x, z) : dessous du pavillon (tôle ou vitre) moins 15 mm, assez
## haut au-dessus de l'œil (même règle que _headliner).
static func _ceil_at(f: Dictionary, x: float, z: float) -> float:
	var pts: PackedVector3Array = f["roof_pts"]
	var y := 1e9
	for p in pts:
		if absf(p.x - x) < 0.22 and absf(p.z - z) < 0.22:
			y = minf(y, p.y)
	if y > 1e8:
		return float(f["roof_in"])
	return maxf(minf(y - 0.015, float(f["roof_in"])), (f["eye"] as Vector3).y + 0.1)


## Ciel de toit : tôle mince sous le point le plus bas du pavillon (certains modèles ont une vitre
## de toit sous la tôle, visible de dedans), grille de 9 x 9 points qui suit sa courbure.
static func _headliner(id: String) -> ArrayMesh:
	var cache_key := id + ("_xq" if Quality.xq() else "")
	if _heads.has(cache_key):
		return _heads[cache_key]
	var f: Dictionary = _fit(id)
	var pts: PackedVector3Array = f["roof_pts"]
	var E: Vector3 = f["eye"]
	if pts.size() < 3:
		_heads[cache_key] = null
		return null
	var hx := 0.0
	var za := 1e9
	var zc := -1e9
	for p in pts:
		hx = maxf(hx, absf(p.x))
		za = minf(za, p.z)
		zc = maxf(zc, p.z)
	hx = minf(hx - 0.04, float(f["body_in"]))
	za = maxf(za + 0.03, E.z - 1.4)
	zc = minf(zc - 0.03, float(f["zt"]) - 0.02)
	if zc - za < 0.3 or hx < 0.3:
		_heads[cache_key] = null
		return null
	const N := 8
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var grid := PackedVector3Array()
	for j in N + 1:
		for i in N + 1:
			var x := -hx + 2.0 * hx * i / N
			var z := za + (zc - za) * j / N
			# jamais devant le haut du pare-brise
			grid.append(Vector3(x, maxf(_ceil_at(f, x, z), E.y + (float(f["up"]) + 0.03) * (z - E.z) if z > E.z + 0.15 else -9.0), z))
	for j in N:
		for i in N:
			var a := grid[j * (N + 1) + i]
			var b := grid[j * (N + 1) + i + 1]
			var c := grid[(j + 1) * (N + 1) + i]
			var d := grid[(j + 1) * (N + 1) + i + 1]
			for v in [a, b, d, a, d, c]:
				st.set_color(Color.WHITE)
				st.add_vertex(v)
	st.generate_normals()
	var mesh := st.commit()
	_heads[cache_key] = mesh
	return mesh


## Demi-arceau noir : arceau principal derrière le pilote, diagonale, barre de harnais et une barre de seuil par côté.
## Aucun tube devant les yeux.
static func _cage(id: String) -> ArrayMesh:
	var cache_key := id + ("_xq" if Quality.xq() else "")
	if _cages.has(cache_key):
		return _cages[cache_key]
	_load_kit("cockpit")
	var f: Dictionary = _fit(id)
	var E: Vector3 = f["eye"]
	var bi: float = f["body_in"]
	var fl: float = f["floor"]
	var zh := E.z - 0.4
	var st := SurfaceTool.new()
	var sp := SurfaceTool.new()
	var tube: Mesh = _kit["tube"]
	var bt := {}
	for sx: float in [1.0, -1.0]:
		var t := Vector3(sx * (bi - 0.12), float(f["roof_in"]) - 0.04, zh)
		t.y = minf(t.y, _ceil_at(f, t.x, t.z) - 0.03)
		bt[sx] = t
		_tube(st, tube, t, Vector3(sx * (bi - 0.05), fl, zh))
		st.append_from(_kit["joint"], 0, Transform3D(Basis.IDENTITY, t))
		_tube(st, tube, Vector3(sx * (bi - 0.07), fl + 0.3, zh), Vector3(sx * (bi - 0.07), fl + 0.06, E.z + 0.75))
	_tube(st, tube, bt[1.0], bt[-1.0])
	var sd := side(id)
	_tube(st, tube, bt[sd], Vector3(-(bi - 0.05) * sd, fl, zh))
	var yh := E.y - 0.3
	_tube(st, tube, Vector3(bi - 0.08, yh, zh), Vector3(-(bi - 0.08), yh, zh))
	_tube(sp, _kit["pad"], Vector3(0.5, yh, zh), Vector3(-0.5, yh, zh))
	var mesh := st.commit()
	sp.commit(mesh)
	_cages[cache_key] = mesh
	return mesh


## Profil de la garniture, de la vitre vers l'extérieur : retrait (m), part de la largeur, relief (m), occlusion.
const PROFILE: Array[Vector4] = [Vector4(-0.012, 0.0, 0.0, 0.5), Vector4(-0.013, 0.0, 0.016, 0.75), Vector4(0.008, 0.0, 0.026, 1.0),
	Vector4(0.0, 0.36, 0.031, 1.0), Vector4(0.0, 0.68, 0.03, 1.0), Vector4(-0.01, 1.0, 0.022, 0.9), Vector4(0.012, 1.0, 0.012, 0.7),
	Vector4(0.013, 1.0, -0.004, 0.5)]


## Garniture moulée des montants et du haut de pare-brise (même construction que ckTrim du jeu web) : bande galbée balayée
## le long du bord mesuré de la vitre (_window), d'une base de montant à l'autre. Elle couvre le bord du pare-brise, puis
## rejoint la vitre latérale (montants) ou le ciel de toit (haut). UV en mètres : x le long, y en travers, centré sur 1.
static func _trim(id: String) -> ArrayMesh:
	var cache_key := id + ("_xq" if Quality.xq() else "")
	if _trims.has(cache_key):
		return _trims[cache_key]
	_trims[cache_key] = null
	var w := _window(id)
	if not w.has("rim"):
		return null
	var f: Dictionary = _fit(id)
	var r: Dictionary = w["rim"]
	var d: PackedFloat32Array = r["d"]
	var lo: Vector2 = r["lo"]
	var span: Vector2 = r["span"]
	var mn := Vector2(INF, INF)
	var mx := Vector2(-INF, -INF)
	for y in WN:
		for x in WN:
			if d[y * WN + x] > -999.0:
				mn = Vector2(minf(mn.x, x), minf(mn.y, y))
				mx = Vector2(maxf(mx.x, x), maxf(mx.y, y))
	var cy := lo.y + ((mn.y + mx.y) * 0.5 + 0.5) / WN * span.y
	var hh := (mx.y - mn.y) * 0.5 / WN * span.y
	var hw := lo.x + (mx.x + 0.5) / WN * span.x
	# Bord extérieur du verre, moitié gauche (x > 0), de la base du montant au milieu du haut, cherché de dehors vers le centre.
	var C := PackedVector3Array()
	const M := 44
	for i in M + 1:
		var th := deg_to_rad(-42.0 + 132.0 * i / M)
		var q := 1.45
		while q > 0.2:
			var x := cos(th) * hw * q
			var y := cy + sin(th) * hh * q
			var a := floori((x - lo.x) / span.x * WN)
			var b := floori((y - lo.y) / span.y * WN)
			if a >= 0 and b >= 0 and a < WN and b < WN and d[b * WN + a] > -999.0:
				C.append(Vector3(0.0 if i == M else x, y, d[b * WN + a]))
				break
			q -= 0.004
	if C.size() < 20:
		return null
	for k in 3:
		C = _smooth(C)
	C.insert(0, C[0] + (C[0] - C[3]).normalized() * 0.09)
	var n := C.size()
	var T := PackedVector3Array()
	for i in n:
		T.append(Vector3.LEFT if i == n - 1 else (C[i + 1] - C[maxi(i - 1, 0)]).normalized())
	# Vers l'extérieur : bord avant de la vitre latérale à la même hauteur, ou ciel de toit.
	var S := PackedVector3Array()
	var last := Vector3.INF
	for c in C:
		var q := _side_at(w, c.y)
		var o := Vector3(q.y - 0.004, c.y, q.x) - c if q.is_finite() else Vector3.INF
		if o.is_finite() and (o.z > 0.03 or o.length() > 0.34):
			o = Vector3.INF
		S.append(o)
		if o.is_finite() and not last.is_finite():
			last = o
	if not last.is_finite():
		last = Vector3(0.04, 0.0, -0.1)
	var O := PackedVector3Array()
	for i in n:
		if S[i].is_finite():
			last = S[i]
		var o := last.normalized() * clampf(last.length(), 0.05, 0.2)
		var up := Vector3(0.0, clampf(_ceil_at(f, C[i].x, C[i].z - 0.085) + 0.02 - C[i].y, 0.02, 0.11), -0.085)
		var k := smoothstep(0.45, 0.9, absf(T[i].x))
		O.append(o.lerp(up, k) * (1.0 + 1.4 * k * (1.0 - k)))          # plus large dans l'angle
	for k in 12:
		O = _smooth(O)
	var np := PROFILE.size()
	var mid := Vector3(0.0, cy - 0.1, (f["eye"] as Vector3).z)
	var V := PackedVector3Array()
	var UV := PackedVector2Array()
	var col := PackedColorArray()
	var tg := PackedFloat32Array()
	var u := 0.0
	for i in n:
		if i > 0:
			u += C[i].distance_to(C[i - 1])
		var len := O[i].length()
		var dir := O[i] / len
		var nr := T[i].cross(dir).normalized()
		if nr.dot(mid - C[i]) < 0.0:
			nr = -nr
		var sg := 1.0 if nr.cross(T[i]).dot(dir) > 0.0 else -1.0
		# En haut, bande droite jusqu'au ciel de toit : pas de retour arrondi.
		var top := smoothstep(0.45, 0.9, absf(T[i].x))
		for k in np:
			var pf := PROFILE[k]
			if k > 4:
				pf.x = lerpf(pf.x, 0.006 * (k - 6), top)
				pf.z = lerpf(pf.z, 0.034 - 0.002 * k, top)
			var e := pf.x + pf.y * len
			var q := C[i] + dir * e + nr * (pf.z + 0.004)
			if i == n - 1:
				q.x = 0.0
			V.append(q)
			UV.append(Vector2(u, 1.0 + e - len * 0.5))
			var ao := pf.w * (0.6 + 0.1 * i if i < 4 else 1.0)
			col.append(Color(ao, ao, ao))
			tg.append_array([T[i].x, T[i].y, T[i].z, sg])
	var half := V.size()
	for i in half:
		V.append(V[i] * Vector3(-1.0, 1.0, 1.0))
		UV.append(UV[i])
		col.append(col[i])
		tg.append_array([-tg[i * 4], tg[i * 4 + 1], tg[i * 4 + 2], -tg[i * 4 + 3]])
	# Faces avant vers l'habitacle (sens des aiguilles d'une montre) ; normales douces, communes aux deux moitiés au milieu.
	var I := PackedInt32Array()
	var N := PackedVector3Array()
	N.resize(V.size())
	var m0 := np * (n >> 1) + 3
	var flip := (V[m0 + np] - V[m0]).cross(V[m0 + 1] - V[m0]).dot(mid - V[m0]) > 0.0
	for i in n - 1:
		for k in np - 1:
			var a := i * np + k
			for h in 2:
				var o := half * h
				for tr: Array in [[a, a + np, a + 1], [a + 1, a + np, a + np + 1]]:
					var p0: int = tr[0] + o
					var p1: int = tr[1] + o
					var p2: int = tr[2] + o
					if flip == (h == 0):
						var x := p1
						p1 = p2
						p2 = x
					I.append_array([p0, p1, p2])
					var fn := (V[p2] - V[p0]).cross(V[p1] - V[p0])
					N[p0] += fn
					N[p1] += fn
					N[p2] += fn
	for i in half:
		var v := N[i]
		if i >= half - np:
			v.x = 0.0
		N[i] = v.normalized()
		N[i + half] = N[i] * Vector3(-1.0, 1.0, 1.0)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = V
	arr[Mesh.ARRAY_NORMAL] = N
	arr[Mesh.ARRAY_TANGENT] = tg
	arr[Mesh.ARRAY_COLOR] = col
	arr[Mesh.ARRAY_TEX_UV] = UV
	arr[Mesh.ARRAY_INDEX] = I
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_trims[cache_key] = mesh
	return mesh


## Points adoucis (1, 2, 1), extrémités fixes.
static func _smooth(p: PackedVector3Array) -> PackedVector3Array:
	var o := p.duplicate()
	for i in range(1, p.size() - 1):
		o[i] = (p[i - 1] + p[i] * 2.0 + p[i + 1]) * 0.25
	return o


static func _tube(st: SurfaceTool, m: Mesh, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var up := Vector3.UP if absf(d.normalized().y) < 0.95 else Vector3.FORWARD
	st.append_from(m, 0, Transform3D(Basis.looking_at(-d, up) * Basis.from_scale(Vector3(1.0, 1.0, d.length())), a))
