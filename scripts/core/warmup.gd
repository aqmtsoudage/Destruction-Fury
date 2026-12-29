class_name Warmup
extends RefCounted
## Préchauffage pendant les écrans de chargement (arène, réglages de qualité, début de match).
## Ce qui ferait saccader le jeu la première fois qu'il sert est fait ici, caché par l'écran de
## chargement : compilation des shaders et des pipelines (surtout dans le navigateur et en
## OpenGL, où chaque nouveau matériau, chaque lumière et chaque ombre compile au premier dessin),
## envoi des textures à la carte graphique, glyphes des grands textes du HUD.
## - échantillonnage de la vue du dessus et des vues à hauteur de voiture :
##   les variantes sont préparées avec leurs ombres ;
## - une lumière ponctuelle et un projecteur pendant le balayage (variantes éclairées) ;
## - échantillons des matériaux qui n'apparaissent qu'en cours de match (phares cassés, éclats,
##   matériaux ajoutés par d'autres scripts dans extra), particules de chaque sorte, lumières de
##   feu et d'explosion, traces au sol ;
## - vue cockpit dessinée une fois (voiture du joueur).

## Matériaux à préchauffer en plus (ajoutés par les scripts qui en créent en cours de match).
static var extra: Array[Material] = []
# Dernière configuration entièrement préchauffée dans cette session.
static var _last_setup: Array = []
const DAMAGE_SHADERS := ["res://shaders/car_part.gdshader", "res://shaders/car_lamp_crack.gdshader",
	"res://shaders/car_socket.gdshader", "res://shaders/car_lot.gdshader", "res://shaders/car_socket_lot.gdshader"]
## Morceaux de texte des grands messages du HUD (compte à rebours, fin de match).
const TEXTS := "0123456789 GO ! VAINQUEUR ÉLIMINÉ HS DISQUALIFIÉ TERMINÉ PERDU GAGNÉ"


## Préchauffe la scène de main avec la caméra cam ; fait avancer ld de p0 à p1.
static func run(main: Node, cam: Camera3D, ld: LoadingScreen, p0: float, p1: float) -> void:
	var tree := main.get_tree()
	var arena: Arena = main.get("arena")
	if arena == null or cam == null:
		return
	var xf := cam.global_transform
	var far := cam.far
	var fov := cam.fov
	var was_proc := cam.is_processing()
	cam.set_process(false)
	cam.far = maxf(far, 1500.0)
	cam.fov = 75.0
	var root := Node3D.new()
	root.name = "Prechauffage"
	main.add_child(root)

	# Lumières : une ponctuelle et un projecteur, sans ombre, sur toute l'arène.
	var omni := OmniLight3D.new()
	omni.omni_range = 600.0
	omni.light_energy = 0.05
	root.add_child(omni)
	omni.position = Vector3(0.0, arena.height_at(0.0, 0.0) + 12.0, 0.0)
	var spot := SpotLight3D.new()
	spot.spot_range = 600.0
	spot.spot_angle = 80.0
	spot.light_energy = 0.05
	root.add_child(spot)
	spot.position = omni.position + Vector3(0.0, 8.0, 0.0)
	spot.rotation = Vector3(-PI * 0.5, 0.0, 0.0)

	# Pacific Fury : la grande vague du tsunami, cachée jusqu'à l'alerte.
	var wave: Node3D = arena.decor.cote.vague if arena.decor and arena.decor.cote else null
	if wave:
		wave.visible = true

	# Échantillons de matériaux, devant la caméra (minuscules, cachés par l'écran de chargement).
	var samples := Node3D.new()
	cam.add_child(samples)
	samples.position = Vector3(0.0, 0.0, -2.0)
	CarMats.off()
	var mats: Array[Material] = []
	for m: Variant in CarMats._m.values():
		if m is Material:
			mats.append(m)
	mats.append_array(extra)
	# Dégâts qui n'apparaissent qu'au premier choc : pièces arrachées, phares fêlés, logements vides.
	for sh in DAMAGE_SHADERS:
		var dm := ShaderMaterial.new()
		dm.shader = load(sh)
		mats.append(dm)
	var box := BoxMesh.new()
	box.size = Vector3.ONE * 0.02
	for i in mats.size():
		var mi := MeshInstance3D.new()
		mi.mesh = box
		mi.material_override = mats[i]
		mi.position = Vector3((i % 10) * 0.03 - 0.15, (i / 10) * 0.03 - 0.1, 0.0)
		samples.add_child(mi)

	# Grands textes du HUD : glyphes rendus une fois.
	var lay := CanvasLayer.new()
	lay.layer = 9
	root.add_child(lay)
	var vp := main.get_viewport().get_visible_rect().size
	var fs := clampi(int(vp.x * 0.14), 56, 110)
	var lb := Label.new()
	lb.text = TEXTS
	lb.add_theme_font_override("font", UiTheme.anton_lh(fs))
	lb.add_theme_font_size_override("font_size", fs)
	lay.add_child(lb)

	# Traces au sol : les deux façons de dessiner (couleur seule, couleur et relief), à vide.
	var marks: Variant = arena.get("marks")
	if marks and marks.has_method("_flush"):
		marks._flush(Rect2i(0, 0, 4, 4), 0, false)
		marks._flush(Rect2i(0, 0, 4, 4), 0, true)

	# Le passage menu → course réutilise les programmes déjà compilés.
	# Conserver les échantillons, les feux et le cockpit, même à la revanche.
	var setup := [arena.kind, main.get("game_mode"), Weather.night, Quality.data().duplicate(true)]
	var repeat_setup := setup == _last_setup
	var directions := 1 if repeat_setup else 4
	var c := Vector3(0.0, arena.height_at(0.0, 0.0), 0.0)
	var s := 1.6 if arena.kind == Arena.STADE_XL else 1.0
	var views: Array[Transform3D] = []
	for k in directions:
		views.append(_view(c + Vector3(0.0, 30.0 * s, 0.0), k * TAU / directions, -0.45))
	views.append(_view(c + Vector3(0.0, 60.0 * s, 0.0), 0.0, -1.45))
	for k in directions:
		var a := k * TAU / directions + PI / 8.0
		var p := c + Vector3(sin(a), 0.0, cos(a)) * 25.0 * s
		p.y = arena.height_at(p.x, p.z) + 2.5
		views.append(_view(p, a + PI, -0.08))
	var fx := Fx.inst
	for i in views.size():
		cam.global_transform = views[i]
		var front := cam.global_transform * Vector3(0.0, 0.0, -6.0)
		if fx and is_instance_valid(fx):
			fx.fire_light(front, 1.0)
			if i == 0:
				fx.flash_light(front, 1.0, 0.25)
				for pool: ParticlePool in [fx.fire, fx.smoke, fx.spark, fx.fw, fx.mud, fx.conf]:
					if pool:
						pool.emit(front, Vector3.ZERO, 0.2, 0.05, 0.0, Color(1, 1, 1, 0.01), 0.0)
		for f in (2 if i == 0 else 1):
			await tree.process_frame
		if ld:
			ld.set_progress(lerpf(p0, p1, float(i + 1) / float(views.size() + 2)))

	# Vue cockpit de la voiture du joueur.
	var player: Variant = main.get("player")
	if player is Car and is_instance_valid(player) and (player as Car).alive:
		var car := player as Car
		car.set_interior_visible(true)
		cam.global_transform = car.global_transform * Transform3D(Basis(Vector3.UP, PI), car.eye_position())
		if car.cockpit:
			car.cockpit.mirrors.warm(true)      # les trois miroirs, un par image
		for f in 3:
			await tree.process_frame
		if car.cockpit:
			car.cockpit.mirrors.warm(false)
		car.set_interior_visible(cam is CarCamera and (cam as CarCamera).mode == 3)

	if wave:
		wave.visible = false
	_last_setup = setup
	root.queue_free()
	samples.queue_free()
	cam.global_transform = xf
	cam.far = far
	cam.fov = fov
	cam.set_process(was_proc)
	if ld:
		ld.set_progress(p1)


## Transformation d'une caméra en p, cap a (0 = vers +Z), inclinaison pitch (rad, négative vers le bas).
static func _view(p: Vector3, a: float, pitch: float) -> Transform3D:
	var b := Basis(Vector3.UP, a + PI) * Basis(Vector3.RIGHT, pitch)
	return Transform3D(b, p)
