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
## plancher, filet de fenêtre et arceau-cage soudé (construit ici en tubes, à la couleur de la caisse).
## Variantes : volant plat et combiné bas des voitures, plus haut pour les 4x4, grand volant de
## camion presque à plat et cadrans diesel (4000 tr/min, 140 km/h) pour les camions et le car.
##
## Animé sans reconstruire de maillage : aiguilles (vitesse, régime, température, essence), volant
## et bras (braquage), témoins (moteur, huile, batterie, température, pneu, frein à main, phares, feu),
## rétroéclairage la nuit : rotations de nœuds et paramètres de shaders seulement.
## La tôle et les vitres de la voiture sont doublées par l'intérieur (même maillage, déformé par
## car_damage.gd) : tôle peinte (cockpit_liner) et verre vu de dedans, fissuré comme dehors
## (cockpit_glass, lit brk et dirt sans rien modifier), avec les gouttes de pluie en High et plus.
## Low : sans textures ; Low et Standard : sans ombres portées.

const TEX := "res://assets/vehicles/cockpit/"
const LOCK_CAR := 1.75          # rotation du volant en butée (rad) : voitures, 4x4
const LOCK_TRUCK := 2.6         # camions, car
const ARM_U := 0.30             # bras et avant-bras (m)
const ARM_F := 0.29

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
	"ck_glove": [Color(0.2, 0.2, 0.22), 0.6, 0.0, "grain", 12.0, 0.9, 0.6, Vector3.ZERO, 0.0],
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
## sew : fil des coutures. Tissu : ck_fab_*. Seule l'ambiance du véhicule suivi est chargée.
const FAMILIES := {
	"car": {"inlay": true, "head": Color(0.4, 0.4, 0.42), "door": Color(0.17, 0.17, 0.18), "sew": Color(0.8, 0.1, 0.07), "mats": {
		"ck_vinyl": [Color(0.215, 0.215, 0.235), 0.66, 0.0, "grain", 3.4, 1.15, 0.5, Vector3(1, 0, 0), 0.35],
		"ck_panel": [Color(0.15, 0.15, 0.165), 0.58, 0.0, "grain", 4.2, 1.1, 0.5, Vector3(1, 0, 0), 0.3],
		"ck_plastic": [Color(0.2, 0.2, 0.215), 0.52, 0.0, "plastic", 2.6, 0.7, 0.5, Vector3(1, 0, 0), 0.45],
		"ck_inlay": [Color(0.15, 0.15, 0.16), 0.2, 0.0, "plastic", 2.0, 0.12, 0.1, Vector3.ZERO, 0.0],
		"ck_fabric": [Color(0.27, 0.27, 0.3), 0.92, 0.0, "fabric", 9.0, 0.8, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_stripe": [Color(0.86, 0.87, 0.9), 0.85, 0.0, "fabric", 8.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
	}},
	"x4": {"inlay": false, "head": Color(0.47, 0.45, 0.4), "door": Color(0.33, 0.31, 0.27), "sew": Color(0.8, 0.68, 0.46), "mats": {
		"ck_vinyl": [Color(0.225, 0.225, 0.21), 0.78, 0.0, "grain", 2.6, 1.3, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_panel": [Color(0.5, 0.455, 0.375), 0.7, 0.0, "plastic", 2.2, 0.9, 0.5, Vector3(1, 0, 0), 0.35],
		"ck_plastic": [Color(0.19, 0.19, 0.18), 0.7, 0.0, "plastic", 2.2, 0.8, 0.5, Vector3(1, 0, 0), 0.45],
		"ck_fabric": [Color(0.42, 0.4, 0.28), 0.94, 0.0, "fabric", 9.0, 1.0, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_webbing": [Color(0.16, 0.16, 0.15), 0.88, 0.0, "fabric", 10.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_marker": [Color(0.93, 0.42, 0.07), 0.5, 0.0, "grain", 9.0, 0.8, 0.5, Vector3.ZERO, 0.0],
		"ck_suit": [Color(0.36, 0.38, 0.26), 0.9, 0.0, "fabric", 6.0, 1.2, 0.5, Vector3(0, 1, 0), 0.55],
		"ck_stripe": [Color(0.9, 0.42, 0.08), 0.85, 0.0, "fabric", 8.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_glove": [Color(0.45, 0.34, 0.2), 0.68, 0.0, "grain", 8.0, 1.1, 0.6, Vector3(1, 0, 0), 0.3],
	}},
	"truck": {"inlay": false, "head": Color(0.52, 0.53, 0.53), "door": Color(0.38, 0.41, 0.43), "sew": Color(0.62, 0.68, 0.72), "mats": {
		"ck_vinyl": [Color(0.225, 0.255, 0.29), 0.74, 0.0, "grain", 2.6, 1.2, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_panel": [Color(0.47, 0.49, 0.5), 0.62, 0.0, "plastic", 2.2, 0.8, 0.5, Vector3(1, 0, 0), 0.4],
		"ck_plastic": [Color(0.235, 0.25, 0.27), 0.62, 0.0, "plastic", 2.2, 0.8, 0.5, Vector3(1, 0, 0), 0.45],
		"ck_fabric": [Color(0.19, 0.24, 0.35), 0.96, 0.0, "fabric", 7.0, 1.0, 0.4, Vector3(0, 1, 0), 0.25],
		"ck_webbing": [Color(0.75, 0.42, 0.06), 0.85, 0.0, "fabric", 10.0, 1.0, 0.5, Vector3(0, 1, 0), 0.5],
		"ck_suit": [Color(0.86, 0.36, 0.06), 0.88, 0.0, "fabric", 6.0, 1.2, 0.5, Vector3(0, 1, 0), 0.55],
		"ck_stripe": [Color(0.78, 0.8, 0.76), 0.4, 0.2, "fabric", 8.0, 0.8, 0.4, Vector3(0, 1, 0), 0.4],
		"ck_glove": [Color(0.3, 0.31, 0.32), 0.7, 0.0, "grain", 8.0, 1.1, 0.6, Vector3(1, 0, 0), 0.3],
	}},
	"classic": {"inlay": true, "head": Color(0.62, 0.58, 0.49), "door": Color(0.31, 0.18, 0.105), "sew": Color(0.84, 0.76, 0.6), "mats": {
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
		"ck_glove": [Color(0.36, 0.2, 0.1), 0.55, 0.0, "grain", 8.0, 1.1, 0.6, Vector3(1, 0, 0), 0.3],
	}},
}
const CLOTH := ["ck_fabric", "ck_suit", "ck_stripe", "ck_webbing", "ck_foam"]   # reflet rasant du tissu
const DUSTY := ["ck_vinyl", "ck_stitch", "ck_rubber", "ck_plastic", "ck_panel"]  # poussière sur le dessus (High)

static var _kit := {}           # nom de pièce -> Mesh
static var _fits := {}          # type de véhicule -> mesures (voir _fit)
static var _cages := {}         # type de véhicule -> ArrayMesh de l'arceau
static var _heads := {}         # type de véhicule -> ArrayMesh du ciel de toit (ou null)
static var _mats_by := {}       # famille -> matériaux communs (nom -> ShaderMaterial), pour _mats_lv
static var _mats_lv := -1
static var _tex := {}

var car: Car
var f: Dictionary               # mesures du véhicule
var truck := false
var fam := "car"                # ambiance (clé de FAMILIES)
var _mats := {}                 # matériaux communs de la famille
var _face: ShaderMaterial       # tôle laquée de la planche rétro, à la couleur de la caisse
var _shown := false
var _extra: Array[MeshInstance3D] = []   # doublures de la tôle et des vitres (enfants des maillages de la voiture)
var _hide: Array[MeshInstance3D] = []    # décors du modèle qui traversent l'habitacle (bandes...), cachés en vue cockpit
var _spin: Node3D               # volant et gants (tourne avec le braquage)
var _lock := LOCK_CAR
var _needles: Array[Node3D] = []         # compte-tours, compteur, température, essence
var _arms: Array[MeshInstance3D] = []    # bras G, avant-bras G, bras D, avant-bras D
var _sh: Array[Vector3] = []             # épaules (repère de la voiture)
var _wr: Array[Vector3] = []             # attaches des manches (repère du volant)
var _gauge: ShaderMaterial
var _warn: ShaderMaterial
var _label: ShaderMaterial
var _needle_mat: ShaderMaterial
var _glass: ShaderMaterial
var _glass_mats: Array[ShaderMaterial] = []
var _cut_mats: Array[ShaderMaterial] = []
static var _windows := {} # masque du pare-brise, propre à chaque modèle et qualité
var _g_brk := Vector4(-1, -1, -1, -1)    # dernières valeurs envoyées aux vitres
var _g_dirt := -1.0
var _g_rain := -1.0
var _tach_max := 8000.0
var _spd_max := 220.0
var _nv := [0.0, 0.0, 0.5, 0.8]          # positions affichées des aiguilles (0 à 1)
var _flow := Vector2.ZERO
var _lit := -1.0
var _bounce := Color(-1, -1, -1)         # lumière du ciel renvoyée par l'habitacle, dernière valeur envoyée
var _liner_mats: Array[ShaderMaterial] = []


func _init(p_car: Car) -> void:
	car = p_car
	name = "Cockpit"


## Œil du pilote dans le repère du véhicule (Car.eye_position).
static func eye(id: String, cockpit_fit := true) -> Vector3:
	return _fit(id, cockpit_fit)["eye"]


## Ambiance d'intérieur d'un véhicule (clé de FAMILIES). Classics : liste du catalogue, comme au garage.
static func family(id: String) -> String:
	for c: Array in Shop.CATS:
		if c[0] == "classic" and id in c[2]:
			return "classic"
	var cat: String = VehicleTypes.TYPES[id]["cat"]
	return "x4" if cat == "suv" else cat


func _ready() -> void:
	f = _fit(car.type_id)
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	truck = t["cat"] == "truck"
	fam = family(car.type_id)
	var x4: bool = t["cat"] == "x4" or t["cat"] == "suv"
	_lock = LOCK_TRUCK if truck else LOCK_CAR
	_tach_max = 8000.0 if car.red > 4000.0 else 4000.0
	_spd_max = 140.0 if truck else 220.0
	_load_kit("cockpit")
	_load_kit("dash_" + fam)
	_make_mats()
	var E: Vector3 = f["eye"]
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
	# Volant : pivot incliné (haut vers l'avant), colonne fixe, volant et gants qui tournent.
	var wc := E + (Vector3(0.0, -0.42, 0.50) if truck else Vector3(0.0, -0.33 if x4 else -0.32, 0.56))
	var tilt := deg_to_rad(38.0 if truck else (26.0 if x4 else 22.0))
	var piv := Node3D.new()
	piv.transform = Transform3D(Basis(Vector3.RIGHT, tilt), wc)
	add_child(piv)
	_add("column", Transform3D.IDENTITY, piv)
	_spin = Node3D.new()
	piv.add_child(_spin)
	var wk := "truck" if truck else "car"
	_add("wheel_" + wk, Transform3D.IDENTITY, _spin)
	_add("glove_%s_L" % wk, Transform3D.IDENTITY, _spin)
	_add("glove_%s_R" % wk, Transform3D.IDENTITY, _spin)
	# Bras : de l'épaule à la manchette du gant (pliés au coude à chaque pas, _arms_upd).
	var R := 0.235 if truck else 0.18
	for s in 2:
		var th := deg_to_rad(6.0) if s == 0 else PI - deg_to_rad(6.0)
		var out := Vector3(cos(th), sin(th), 0.0)
		var tg := Vector3(-sin(th), cos(th), 0.0) if s == 0 else Vector3(sin(th), -cos(th), 0.0)
		_wr.append(out * (R + 0.064) - tg * 0.008 + Vector3(0.0, 0.0, -0.12))
		_sh.append(E + Vector3(0.19 if s == 0 else -0.19, -0.25, -0.06))
		for j in 2:
			var a := _add("sleeve", Transform3D.IDENTITY)
			_arms.append(a)
	# Siège, harnais et pilote ; levier ; plancher.
	_add("seat", Transform3D(Basis.IDENTITY, E + Vector3(0.0, -0.80, -0.22)))
	_add("shifter", Transform3D(Basis.IDENTITY, Vector3(0.02, fl + 0.16, E.z + 0.42)))
	var bw: float = f["body_in"]
	_add("floor", Transform3D(Basis.from_scale(Vector3(bw * 2.0, 1.0, 2.3)), Vector3(0.0, fl, E.z + 0.4)))
	# Rétroviseur au haut du pare-brise, pare-soleil repliés sous le pavillon.
	var zm := float(f["zt"]) - 0.045
	var mirror_scale := 1.0
	var mirror_y := minf(float(f["y1"]) - 0.035, _ceil_at(f, 0.0, zm) - 0.01)
	if _window(car.type_id).has("opening"):
		mirror_y = minf(float(f["roof_in"]) - 0.01, maxf(float(f["y1"]) + 0.06, _ceil_at(f, 0.0, zm) - 0.01))
		mirror_scale = 0.65
	_add("mirror", Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * mirror_scale), Vector3(0.0, mirror_y, zm)))
	for sx: float in [1.0, -1.0]:
		var vz := float(f["zt"]) - 0.07
		_add("visor", Transform3D(Basis.IDENTITY, Vector3(E.x * sx, _ceil_at(f, E.x * sx, vz) - 0.005, vz)))
	# Filet de la fenêtre du pilote, juste derrière la vitre.
	var nz := minf(float(f["side_zf"]) - 0.06, E.z + 0.42)
	var nh := clampf((float(f["roof_in"]) - float(f["belt"]) - 0.1) / 0.32, 0.6, 1.0)
	_add("net", Transform3D(Basis.from_scale(Vector3(1.0, nh, 1.0)), Vector3(float(f["side_x"]) - 0.07, float(f["belt"]) + 0.03, nz)))
	# Arceau-cage.
	var cage := MeshInstance3D.new()
	cage.mesh = _cage(car.type_id)
	cage.set_surface_override_material(0, _cage_mat())
	if cage.mesh.get_surface_count() > 1:
		cage.set_surface_override_material(1, _mats["ck_foam"])
	_shadow(cage)
	add_child(cage)
	_line_body()
	_arms_upd()
	visible = false
	set_physics_process(false)


## Montre ou cache l'habitacle (vue cockpit de la voiture suivie).
func set_shown(v: bool) -> void:
	_shown = v
	visible = v
	for mat in _cut_mats:
		mat.set_shader_parameter("ck_cut", v)
	for mi in _extra:
		if is_instance_valid(mi):
			mi.visible = v
	for mi in _hide:
		if is_instance_valid(mi):
			mi.visible = not v
	set_physics_process(v)
	if v:
		_physics_process(0.0)


# ================================================================ animation (pas de physique)

func _physics_process(dt: float) -> void:
	if not is_instance_valid(car):
		return
	# Volant et bras.
	_spin.rotation.z = car.steer * _lock
	_arms_upd()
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
		var a := deg_to_rad(-135.0 + 270.0 * float(_nv[i])) if i < 2 else deg_to_rad(-60.0 + 120.0 * float(_nv[i]))
		_needles[i].rotation.z = a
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
	_bounce_upd()
	# Vitres de dedans : fissures (brk), boue, pluie qui coule et file avec la vitesse.
	if car.damage and not _glass_mats.is_empty():
		var rain := 0.0
		var cam := CarCamera.inst
		if cam and is_instance_valid(cam) and cam.get_parent() is Main and (cam.get_parent() as Main).weather:
			rain = (cam.get_parent() as Main).weather.r
		var gs := Vector4(car.damage.brk.x, car.damage.brk.y, car.damage.brk.z, car.damage.brk.w)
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
				m.set_shader_parameter("brk", gs)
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
	for m: ShaderMaterial in _mats.values():
		m.set_shader_parameter("bounce", v)
	for m in _liner_mats:
		m.set_shader_parameter("bounce", v)


## Bras pliés au coude : de l'épaule (fixe) à la manchette (qui suit le volant).
func _arms_upd() -> void:
	var wx: Transform3D = (_spin.get_parent() as Node3D).transform * _spin.transform
	for s in 2:
		var sh: Vector3 = _sh[s]
		var wr: Vector3 = wx * _wr[s]
		var pole := Vector3(0.7 if s == 0 else -0.7, -1.0, -0.1).normalized()
		var el := _ik(sh, wr, pole)
		_seg(_arms[s * 2], sh, el, 1.06)
		_seg(_arms[s * 2 + 1], el, wr, 0.96)


static func _ik(s: Vector3, w: Vector3, pole: Vector3) -> Vector3:
	var d := w - s
	var l := clampf(d.length(), 0.05, ARM_U + ARM_F - 0.002)
	var dir := d.normalized()
	var a := (ARM_U * ARM_U - ARM_F * ARM_F + l * l) / (2.0 * l)
	var h := sqrt(maxf(ARM_U * ARM_U - a * a, 0.0))
	var pn := (pole - dir * pole.dot(dir)).normalized()
	return s + dir * a + pn * h


## Manche (longueur 1 suivant +z dans le kit) étirée de a à b.
static func _seg(mi: MeshInstance3D, a: Vector3, b: Vector3, r: float) -> void:
	var d := b - a
	var l := maxf(d.length(), 0.01)
	var up := Vector3.UP if absf(d.normalized().y) < 0.95 else Vector3.FORWARD
	mi.transform = Transform3D(Basis.looking_at(-d, up) * Basis.from_scale(Vector3(r, r, l)), a)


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
		if n.begins_with("ck_fab_") or n.begins_with("ck_in_"):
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
		if lv >= 1:
			if k == "ck_fabric" or (k == "ck_inlay" and fd["inlay"]):
				m.set_shader_parameter("tile", true)
				m.set_shader_parameter("tile_tex", _texture(("ck_fab_%s.jpg" if k == "ck_fabric" else "ck_in_%s.jpg") % fam))
			elif k == "ck_stitch":
				m.set_shader_parameter("sew", true)
				m.set_shader_parameter("sew_color", fd["sew"])
			if lv >= 2 and k in DUSTY:
				m.set_shader_parameter("dust", 1.0)
		out[k] = m
	return out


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


## Arceau peint à la bombe de la couleur de la caisse, écaillé (High : éclats et triplanaire).
func _cage_mat() -> ShaderMaterial:
	if has_meta("cage_mat"):
		return get_meta("cage_mat")
	var c := car.paint_color.lerp(Color(0.2, 0.2, 0.2), 0.25)
	var m := _shader_mat(load("res://shaders/cockpit.gdshader"), [c, 0.42, 0.15, "paint", 9.0, 0.5, 0.5, Vector3(0, 0, 0.6), 0.3], Quality.level())
	if Quality.level() >= 1:
		m.set_shader_parameter("tri", true)
		m.set_shader_parameter("chips", 0.7 if Quality.hq() else 0.0)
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
	liner.set_shader_parameter("paint_color", car.paint_color)
	liner.set_shader_parameter("belt", float(f["belt"]))
	liner.set_shader_parameter("hq", Quality.level() >= 1)
	liner.set_shader_parameter("axis_y", (float(f["floor"]) + float(f["roof_in"])) * 0.5)
	# Garnitures de la famille : ciel de toit et panneau de portière (jusqu'à 6 cm du passage de roue avant).
	var fd: Dictionary = FAMILIES[fam]
	var lo := float(f["floor"]) + 0.1
	var ez: float = (f["eye"] as Vector3).z
	var ax: Array = VehicleTypes.meta(car.type_id).get("axles", [9.0])
	var zf := minf(ez + 1.0, float(ax[0]) - float(VehicleTypes.TYPES[car.type_id]["wr"]) - 0.06)
	liner.set_shader_parameter("door", Vector4(lo, maxf(float(f["belt"]) - 0.012, lo + 0.05), ez - 0.62, zf))
	liner.set_shader_parameter("trim", Vector3(minf(float(f["body_in"]) - 0.16, float(f["side_x"]) - 0.1), float(f["y1"]) - 0.012, 0.04))
	liner.set_shader_parameter("head_color", fd["head"])
	liner.set_shader_parameter("door_color", fd["door"])
	liner.set_shader_parameter("sew_color", fd["sew"])
	liner.set_shader_parameter("fabric_color", fd["mats"]["ck_fabric"][0])
	if Quality.level() >= 1:
		liner.set_shader_parameter("det_tex", _texture("ck_detail.jpg"))
		liner.set_shader_parameter("tile", true)
		liner.set_shader_parameter("tile_tex", _texture("ck_fab_%s.jpg" % fam))
	var aperture := _window(car.type_id)
	var fixed := not aperture.is_empty()
	if fixed:
		_set_window(liner, aperture, true)
		# Le matériau de chaque voiture est déjà indépendant. Activer la découpe seulement
		# sur celle suivie en cockpit, y compris les garnitures qui suivent les ouvrants.
		for mat in dm._mats:
			if mat is ShaderMaterial and mat.shader and mat.shader.resource_path in [
				"res://shaders/car_paint.gdshader", "res://shaders/car_part.gdshader"]:
				_set_window(mat, aperture, false)
				_cut_mats.append(mat)
	var hm := _headliner(car.type_id)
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
	if dm.glass_mat:
		var wn: Variant = dm.glass_mat.get_shader_parameter("win")
		if wn is Vector3:
			_glass.set_shader_parameter("win", wn)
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
		if not cab.intersects(_rel(mi, car.model) * mi.get_aabb()):
			continue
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
	if not aperture.is_empty() and aperture.has("opening"):
		var op: Dictionary = aperture["opening"]
		y0 = op["y0"]
		y1 = op["y1"]
		zb = op["zb"]
		zt = op["zt"]
		pb = op["pb"]
		pt = op["pt"]
		# Ni devant le vitrage, ni contre la paroi arrière : l'œil est placé
		# par rapport à la surface réellement visible du pare-brise.
		ez = minf(zt - 0.30, maxf(ez, float(op["zm"]) - 0.82))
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
		if ce.y > y1 - 0.15 and absf(((paint[i + 1] - paint[i]).cross(paint[i + 2] - paint[i])).normalized().y) > 0.7:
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
	# Œil : derrière le volant à gauche, sous le pavillon, au-dessus de l'auvent.
	var e := Vector3(float(cab["w"]) * 0.21, yb + (yt - yb) * 0.62, ez)
	e.x = minf(e.x, body_in - 0.3)
	# Pare-brise très incliné : zf recule avec le haut du pare-brise et l'œil finissait derrière la paroi
	# arrière des cabines courtes (dépanneuse). Il reste donc à 1,17 m au plus du bas du pare-brise.
	if aperture.has("opening"):
		e.y = lerpf(y0, y1, 0.58)
		e.y = clampf(minf(e.y, roof_in - 0.14), y0 + minf(0.12, (y1 - y0) * 0.3), roof_in - 0.08)
	else:
		e.z = maxf(e.z, zb - 1.17)
		e.y = clampf(minf(e.y, roof_in - 0.14), y0 + 0.12, roof_in - 0.08)
	var cat: String = t["cat"]
	var drop := 1.25 if cat == "truck" else (1.06 if cat == "x4" else (1.0 if cat == "suv" else 0.96))
	var fl := maxf(e.y - drop, float(m.get("bot", 0.2)) + 0.05)
	var r := {"eye": e, "y0": y0, "y1": y1, "zb": zb, "zt": zt, "pb": pb, "pt": pt, "belt": belt,
		"side_x": side_x, "side_zf": side_zf, "roof_in": roof_in, "body_in": body_in, "cowl_hw": cowl_hw, "floor": fl,
		"roof_pts": roof_pts}
	_fits[cache_key] = r
	return r


## Masque de profondeur du pare-brise posé sur la coque (aucune modification des GLB).
## Rasterisé une seule fois à l'ouverture du cockpit. Les faces latérales et les phares
## sont exclus par leur orientation, la hauteur et la position de la cabine.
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
	var root := (load(path) as PackedScene).instantiate() as Node3D
	var faces := PackedVector3Array()
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var bits := String(mi.name).split("__")
		if bits.size() < 3 or bits[2] != "glass" or mi.mesh == null:
			continue
		# Sur g1 le pare-brise posé sur la coque appartient au verre déformable.
		if bits[0] != "static" and not (id == "g1" and bits[0] == "def" and bits[1] == "glass"):
			continue
		var xf := _rel(mi, root)
		var pts := mi.mesh.get_faces()
		for i in range(0, pts.size() - 2, 3):
			var a := xf * pts[i]
			var b := xf * pts[i + 1]
			var c := xf * pts[i + 2]
			var ce := (a + b + c) / 3.0
			var nr := (b - a).cross(c - a).normalized()
			if absf(nr.z) < 0.35 or ce.z < zf - 0.6 or ce.z > zf + 1.4 or ce.y < yb - 0.14 or ce.y > yt + 0.12:
				continue
			faces.append_array([a, b, c])
			for v: Vector3 in [a, b, c]:
				lo = lo.min(Vector2(v.x, v.y))
				hi = hi.max(Vector2(v.x, v.y))
	root.free()
	_windows[path] = {}
	if faces.is_empty() or (hi - lo).x < 0.05 or (hi - lo).y < 0.05:
		return {}
	const N := 256
	lo -= Vector2.ONE * 0.02
	hi += Vector2.ONE * 0.02
	var span := hi - lo
	var depth := PackedFloat32Array()
	depth.resize(N * N)
	depth.fill(-1000.0)
	for i in range(0, faces.size(), 3):
		var a := faces[i]
		var b := faces[i + 1]
		var c := faces[i + 2]
		var p := (Vector2(a.x, a.y) - lo) / span * N
		var q := (Vector2(b.x, b.y) - lo) / span * N
		var r := (Vector2(c.x, c.y) - lo) / span * N
		var det := (q - p).cross(r - p)
		if absf(det) < 0.00001:
			continue
		var mn := p.min(q).min(r)
		var mx := p.max(q).max(r)
		for y in range(maxi(0, floori(mn.y)), mini(N, ceili(mx.y))):
			for x in range(maxi(0, floori(mn.x)), mini(N, ceili(mx.x))):
				var t := Vector2(x + 0.5, y + 0.5) - p
				var u := t.cross(r - p) / det
				var v := (q - p).cross(t) / det
				if u >= 0.0 and v >= 0.0 and u + v <= 1.0:
					depth[y * N + x] = maxf(depth[y * N + x], a.z + u * (b.z - a.z) + v * (c.z - a.z))
	_windows[path] = {"rect": Vector4(lo.x, lo.y, span.x, span.y)}
	# Choisir la partie continue du vitrage devant le conducteur (évite les
	# autres vitres, phares et petits reflets éventuellement dans le masque).
	var col := clampi(int((float(cab.get("w", 1.5)) * 0.21 - lo.x) / span.x * N), 0, N - 1)
	var start := 0
	var best_a := 0
	var best_b := 0
	for j in range(N + 1):
		if j < N and depth[j * N + col] > -999.0:
			continue
		if j - start > best_b - best_a:
			best_a = start
			best_b = j
		start = j + 1
	if best_b - best_a >= 12:
		var low := mini(best_a + 2, best_b - 1)
		var high := maxi(best_a, best_b - 3)
		var mid := (best_a + best_b) >> 1
		# Conserver la composante connexe traversée par le regard du pilote.
		# Les fines bandes de vitres latérales disjointes ne sont pas un pare-brise.
		var visited := PackedByteArray()
		visited.resize(N * N)
		var queue := PackedInt32Array([mid * N + col])
		visited[mid * N + col] = 1
		var head := 0
		while head < queue.size():
			var index := queue[head]
			head += 1
			for offset: int in [-1, 1, -N, N]:
				if (offset == -1 and index % N == 0) or (offset == 1 and index % N == N - 1):
					continue
				var next := index + offset
				if next < 0 or next >= depth.size() or visited[next] != 0:
					continue
				if depth[next] < -999.0 or absf(depth[next] - depth[index]) > 0.12:
					continue
				visited[next] = 1
				queue.append(next)
		for index in depth.size():
			if visited[index] == 0:
				depth[index] = -1000.0
		var b_y := lo.y + float(best_a) / N * span.y
		var t_y := lo.y + float(best_b) / N * span.y
		var bottom_z := depth[low * N + col]
		var top_z := depth[high * N + col]
		var bottom_x := 0.0
		var top_x := 0.0
		var row_b := best_a + int((best_b - best_a) * 0.12)
		var row_t := best_a + int((best_b - best_a) * 0.76)
		var z_b := depth[row_b * N + col]
		var z_t := depth[row_t * N + col]
		for x in N:
			var px := absf(lo.x + (float(x) + 0.5) / N * span.x)
			if absf(depth[row_b * N + x] - z_b) < 0.35:
				bottom_x = maxf(bottom_x, px)
			if absf(depth[row_t * N + x] - z_t) < 0.35:
				top_x = maxf(top_x, px)
		_windows[path]["opening"] = {"y0": b_y, "y1": t_y, "zb": bottom_z, "zt": top_z,
			"zm": depth[mid * N + col], "pb": Vector3(bottom_x, b_y, bottom_z),
			"pt": Vector3(top_x, t_y, top_z)}
	var im := Image.create_from_data(N, N, false, Image.FORMAT_RF, depth.to_byte_array())
	_windows[path]["texture"] = ImageTexture.create_from_image(im)
	return _windows[path]


static func _set_window(mat: ShaderMaterial, aperture: Dictionary, active: bool) -> void:
	mat.set_shader_parameter("ck_rect", aperture["rect"])
	mat.set_shader_parameter("ck_depth", aperture["texture"])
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
			grid.append(Vector3(x, _ceil_at(f, x, z), z))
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


## Arceau-cage soudé : montants de pare-brise (le long des montants de la caisse), arceau
## principal derrière le pilote, barres de pavillon, traverse de pare-brise, barres de portière
## (3 côté pilote dont une gainée de mousse, 2 côté passager), nœuds aux angles.
static func _cage(id: String) -> ArrayMesh:
	var cache_key := id + ("_xq" if Quality.xq() else "")
	if _cages.has(cache_key):
		return _cages[cache_key]
	_load_kit("cockpit")
	var f: Dictionary = _fit(id)
	var E: Vector3 = f["eye"]
	var pb: Vector3 = f["pb"]
	var pt: Vector3 = f["pt"]
	var bi: float = f["body_in"]
	var ri: float = f["roof_in"]
	var fl: float = f["floor"]
	var belt: float = f["belt"]
	var zh := E.z - 0.4
	var st := SurfaceTool.new()
	var sp := SurfaceTool.new()
	var tube: Mesh = _kit["tube"]
	var joint: Mesh = _kit["joint"]
	var pad: Mesh = _kit["pad"]
	var at := {}
	var bt := {}
	for sx: float in [1.0, -1.0]:
		var top_lift := 0.04 if _window(id).has("opening") else 0.0
		var a_t := Vector3(sx * minf(pt.x + 0.01, bi - 0.03), minf(pt.y + top_lift, ri) - 0.04, pt.z - 0.07)
		a_t.y = minf(a_t.y, _ceil_at(f, a_t.x, a_t.z) - 0.03)
		var a_b := Vector3(sx * minf(pb.x + 0.03, bi - 0.03), pb.y - 0.02, pb.z - 0.12)
		var b_t := Vector3(sx * minf(absf(a_t.x) + 0.06, bi - 0.05), ri - 0.04, zh)
		b_t.y = minf(b_t.y, _ceil_at(f, b_t.x, b_t.z) - 0.03)
		var b_b := Vector3(sx * (bi - 0.05), fl, zh)
		at[sx] = a_t
		bt[sx] = b_t
		_tube(st, tube, a_t, a_b + (a_b - a_t) * 0.7)
		_tube(st, tube, a_t, b_t)
		_tube(st, tube, b_t, b_b)
		st.append_from(joint, 0, Transform3D(Basis.IDENTITY, a_t))
		st.append_from(joint, 0, Transform3D(Basis.IDENTITY, b_t))
		var xd := sx * (bi - 0.07)
		var z0 := minf(pb.z - 0.3, E.z + 0.8)
		var ys := [belt - 0.06, belt - 0.22, belt - 0.38] if sx > 0.0 else [belt - 0.1, belt - 0.3]
		for y: float in ys:
			_tube(st, tube, Vector3(xd, y, z0), Vector3(xd, y, zh))
		if sx > 0.0:
			_tube(sp, pad, Vector3(xd, ys[0], E.z + 0.35), Vector3(xd, ys[0], zh + 0.08))
			_tube(sp, pad, a_t.lerp(b_t, 0.35), a_t.lerp(b_t, 0.85))
	_tube(st, tube, at[1.0], at[-1.0])
	_tube(st, tube, bt[1.0], bt[-1.0])
	_tube(st, tube, bt[1.0], Vector3(-(bi - 0.05), fl, zh))
	var mesh := st.commit()
	sp.commit(mesh)
	_cages[cache_key] = mesh
	return mesh


static func _tube(st: SurfaceTool, m: Mesh, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var up := Vector3.UP if absf(d.normalized().y) < 0.95 else Vector3.FORWARD
	st.append_from(m, 0, Transform3D(Basis.looking_at(-d, up) * Basis.from_scale(Vector3(1.0, 1.0, d.length())), a))
