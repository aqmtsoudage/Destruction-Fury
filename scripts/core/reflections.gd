class_name Reflections
extends Node3D
## Reflets (étape 7), comme l'envMap ENV du jeu web (reference/web/index.html l. 442-447) :
## - Seuls les objets qui ont un envMap dans le jeu web en reçoivent : voitures, sol, flaques,
##   particules… Le décor (gradins, toits, plafond du Dôme…) n'en reçoit pas. Godot en donnerait
##   à tous les matériaux avec les reflets du ciel : ils sont coupés dans l'Environment (main.gd)
##   et seule la sonde d'ici en donne, à tout sauf au décor (calque 4).
## - « Simples » (rf 0) : la bande de l'arène (Backdrop.arena_cube), une boîte vue de
##   l'intérieur par la sonde, loin sous l'arène (la caméra ne la voit jamais).
## - « Nets » / « Ultra » (rf 1 et 2) : l'arène capturée une fois depuis (0, 8, 0) (7 au Dôme),
##   sans les voitures ni les particules (calque 2) (envCap du jeu web). main.gd la recrée, donc
##   la recapture, à chaque changement de qualité.

const L_CARS := 2          # calque 2 : voitures et particules (reçoivent, pas capturées)
const L_DECOR := 8         # calque 4 : décor (capturé, ne reçoit pas)
const L_ENV := 1 << 19     # calque 20 : boîte du cube peint (vue seulement par la sonde)
const DEPTH := 2000.0      # profondeur de la boîte du cube peint sous l'arène

var probe: ReflectionProbe
## Cube des reflets « Simples » (bande de l'arène), lu directement par les
## shaders des voitures quand le moteur ne fait pas de reflets (car_env.gdshaderinc).
static var env_tex: Cubemap
static var _live: ReflectionProbe
static var _gain := 1.0    # voir follow


func _init(arena: Arena, cube: Cubemap) -> void:
	name = "Reflets"
	env_tex = cube
	CarMats.refresh_env()
	if arena.ground_mat and arena.beton():      # béton du Skatepark : pas de bande peinte sur le sol (voile bleu)
		arena.ground_mat.set_shader_parameter("reflet", 0.5 if Quality.value("rf") >= 1 else 0.0)
	var y := 7.0 if arena.kind == Arena.DOME else 8.0
	var sz := Vector3(arena.data.half_x * 2.0 + 140.0, 120.0, arena.data.half_z * 2.0 + 140.0)
	probe = ReflectionProbe.new()
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	probe.reflection_mask = 0xFFFFF & ~(L_DECOR | L_ENV | Arena.NEAR_LAYER | CarMirrors.L_FIN)
	probe.blend_distance = 4.0
	probe.position = Vector3(0.0, y, 0.0)
	if Quality.value("rf") >= 1:
		if arena.decor != null:
			arena.decor.roof_hold()      # la photo se prend toit entier
		probe.size = sz
		probe.cull_mask = 0xFFFFF & ~(L_CARS | L_ENV)
		probe.max_distance = 900.0
		probe.enable_shadows = true
		probe.mesh_lod_threshold = 4.0
	else:
		# La sonde couvre l'arène mais capture depuis la boîte peinte, DEPTH mètres plus bas.
		sz.y = 2.0 * (DEPTH + 60.0)
		probe.size = sz
		probe.origin_offset = Vector3(0.0, -DEPTH, 0.0)
		probe.cull_mask = L_ENV
		probe.interior = true
		probe.max_distance = 50.0
		var box := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(20.0, 20.0, 20.0)
		box.mesh = bm
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/env_box.gdshader")
		m.set_shader_parameter("env_cube", cube)
		box.material_override = m
		box.layers = L_ENV
		box.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		box.position = Vector3(0.0, y - DEPTH, 0.0)
		add_child(box)
	add_child(probe)
	_live = probe
	probe.intensity = _gain


## La sonde, capturée une seule fois, suit la lumière du ciel (g : gain par couleur, voir Weather._set_hemi).
static func follow(g: Vector3) -> void:
	_gain = g.x * 0.2126 + g.y * 0.7152 + g.z * 0.0722
	if is_instance_valid(_live):
		_live.intensity = _gain


## 1 si les voitures doivent faire leurs reflets elles-mêmes (rendu Compatibilité : navigateur et
## téléphone, sans sonde de reflets), sinon 0 (la sonde s'en charge).
static func env_k() -> float:
	return 1.0 if env_tex != null and RenderingServer.get_current_rendering_method() == "gl_compatibility" else 0.0


## Donne à un matériau de voiture (shader qui inclut car_env.gdshaderinc) le cube des reflets.
static func give_env(m: ShaderMaterial) -> void:
	m.set_shader_parameter("env_cube", env_tex)
	m.set_shader_parameter("env_k", env_k())


## Range voitures et particules (enfants de main) sur le calque 2 et le décor de l'arène sur le
## calque 4 ; le sol et ce qui arrive plus tard (flaques, débris…) restent sur le calque 1. Le décor marqué « pres »
## (Casse auto, bord de piste) garde en plus Arena.NEAR_LAYER : les phares l'éclairent.
static func tag(main: Node, arena: Arena) -> void:
	for n in main.get_children():
		if n is Car or n is Fx:
			_set_layers(n, L_CARS)
	if arena:
		for n in arena.get_children():
			if n.name != "Sol":
				_set_layers(n, L_DECOR)


static func _set_layers(n: Node, l: int) -> void:
	if n.has_meta("sol"):      # talus de la Casse auto : un morceau de sol, il garde son calque
		return
	if n is VisualInstance3D and (n as VisualInstance3D).layers != CarMirrors.L_CKPIT:      # habitacle : gardé hors des miroirs
		if n.name == &"Cailloux":
			l = CarMirrors.L_FIN      # décor aussi, mais absent des miroirs du cockpit
		(n as VisualInstance3D).layers = l | (Arena.NEAR_LAYER if l == L_DECOR and n.get_meta("pres", false) else 0)
	for ch in n.get_children():
		_set_layers(ch, l)
