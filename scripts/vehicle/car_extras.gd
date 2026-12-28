class_name CarExtras
extends RefCounted
## Éléments du jeu web ajoutés aux modèles 3D des voitures (Car.build, underbody, mkBeams et vis
## dans reference/web/index.html) :
## - dessous de caisse : longerons, boîte, arbre de transmission, différentiels et réservoir (l. 1586-1599) ;
##   l'échappement est celui de chaque modèle 3D, les trains roulants sont dans car_corners.gd ;
## - faisceaux des phares la nuit, avec un halo devant chaque phare (l. 1830, 479-482), ceux de toutes les voitures
##   dessinés en deux fois (BeamPool) ;
## - rampe de gyrophares des skins, gyrophares de toit et flashs de calandre qui clignotent
##   (l. 1564-1570 et 1839) ;
## - petits phares ronds (rampe de phares du garage).

static var _ub := {}
static var _ub_mat: StandardMaterial3D
static var _beam_mesh: ArrayMesh
static var _beam_mat: ShaderMaterial
static var _glow_tex: GradientTexture2D
static var _glow_mats := {}

# Skins avec gyrophares de toit (dome) et flashs dans la calandre (grille), comme SKN du jeu web.
const DOME := ["ambu", "fire"]
const GRILLE := ["police", "gend", "ambu", "fire"]
## Modèles dont l'arrière du châssis est modelé : longerons communs arrêtés à l'essieu (web : OWNTAIL).
const OWN_TAIL := ["rd", "jp", "pk", "rm", "sd", "ji"]
## Châssis commun affiché plus haut (m) sous une caisse à garde au sol élevée, sans effet sur les dégâts (web : UBUP).
const UB_UP := {"ji": 0.2, "cp": 0.2, "p9": 0.16}
## Dessous de caisse complet dans le modèle : châssis commun non dessiné (web : UBOWN).
const OWN_UNDER := ["g1", "sp", "u3"]
## Châssis commun tenu sous le plancher de l'habitacle : hauteur maximale (m), de z à z (web : UBMAX, mesurés par
## tools/regression/chassis_web.js).
const UB_MAX := {
	"a6": [0.291, -1.13, 1.34], "cp": [0.241, -1.21, 1.21], "cy": [0.394, -2.1, 1.51], "cz": [0.286, -1.0, 1.42], "d1": [0.287, -2.07, 1.31],
	"dt": [0.307, -1.25, 1.25], "e3": [0.258, -0.78, 1.48], "ec": [0.241, -0.98, 1.39], "gt": [0.231, -1.32, 1.32], "ht": [0.188, -1.05, 1.35],
	"jp": [0.82, -0.98, 0.93], "mk": [0.682, -1.88, 1.48], "ml": [0.482, -1.61, 1.72], "mu": [0.205, -1.38, 1.38], "mv": [0.229, -1.18, 1.29],
	"my": [0.302, -1.33, 1.33], "o1": [0.358, -1.14, 0.6], "o2": [0.253, -0.78, 1.21], "o3": [0.392, -1.04, 1.23], "o5": [0.375, -1.08, 1.17],
	"o6": [0.326, -1.11, 1.15], "o7": [0.417, -1.1, 1.22], "p9": [0.303, -1.05, 1.26], "pk": [0.739, -0.51, 1.76], "ra": [0.437, -1.79, 1.51],
	"rd": [0.457, -0.47, 1.72], "rr": [0.334, -2.16, 1.92], "rv": [0.355, -2.18, 1.59], "s5": [0.193, -0.97, 1.31], "sd": [0.288, -1.39, 1.39],
	"sp": [0.197, -0.91, 1.29], "tg": [0.402, -1.33, 1.33], "u1": [0.282, -0.58, 1.64], "u4": [0.365, -1.93, 2.13], "u5": [0.536, -1.69, 2.67],
	"u6": [0.396, 0.51, 2.57], "u8": [0.122, 0.06, 1.9], "w2": [0.226, -1.82, 1.61], "wg": [0.337, -1.63, 1.4], "x3": [0.324, -1.37, 1.37],
	"x4": [0.78, -1.8, 1.53],
}
## Moteur et boîte à l'arrière du dessous de caisse, réservoir devant, pas d'arbre de transmission (web : UBR).
const UB_REAR := ["rc", "o2", "o3"]


# ================================================================ dessous de caisse

## Dessous de caisse (un seul maillage par modèle de véhicule, couleurs linéaires du jeu web).
static func underbody(car: Car) -> void:
	var id := car.type_id
	if id in OWN_UNDER:
		return
	if not _ub.has(id):
		_ub[id] = _build_underbody(car)
		Quality.srgb_mesh(_ub[id])
	if _ub_mat == null:
		_ub_mat = StandardMaterial3D.new()
		_ub_mat.vertex_color_use_as_albedo = true
		_ub_mat.roughness = 0.8
		_ub_mat.metallic = 0.35
	var mi := MeshInstance3D.new()
	mi.name = "DessousDeCaisse"
	mi.mesh = _ub[id]
	mi.material_override = car.damage._part_mat(_ub_mat)      # suit les bosses et l'écrasement des bouts
	mi.extra_cull_margin = 0.6
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 30.0      # sous la caisse : visible de près seulement (tonneau, saut)
	car.model.add_child(mi)


## Supports ajoutés sous la caisse, là où le modèle laisse un vide au repos : [largeur, hauteur, longueur, x, y, z, des deux côtés].
## Barres des bavettes du bus.
const BRACES := {
	"bs": [[0.42, 0.04, 0.12, 1.25, 0.665, -2.8, true], [0.3, 0.04, 0.1, 1.33, 0.665, 3.55, true]],
}


static func _build_underbody(car: Car) -> ArrayMesh:
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var W: float = t["W"]
	var L: float = t["L"]
	var rd: float = t["ride"]
	var wr: float = car.wr
	var a: float = car.a
	var b: float = car.b
	var big: bool = t["cat"] != "car" and t["cat"] != "suv"
	var DK := Color(0.03, 0.03, 0.033)
	var GR := Color(0.1, 0.1, 0.1)
	var RU := Color(0.19, 0.085, 0.035)
	var ST := Color(0.28, 0.27, 0.26)
	var BK := Color(0.018, 0.018, 0.02)
	var yb := rd - 0.01 + float(t.get("ub", 0.0)) + float(UB_UP.get(car.type_id, 0.0))      # ub : mécanique remontée dans une caisse basse à fond plat (sp)
	var k := KitMesh.new()
	var bx := func(w: float, h: float, l: float, x: float, y: float, z: float, c: Color) -> void:
		k.box(Vector3(w, h, l), Transform3D(Basis(), Vector3(x, y, z)), c)
	var cyl_z := func(r: float, l: float, x: float, y: float, z: float, c: Color, n: int) -> void:
		k.cone(Vector3(x, y, z - l * 0.5), Vector3(0, 0, 1), r, r, l, c, n)
	if big:
		var r0 := -b if car.type_id in OWN_TAIL else -L * 0.42
		var r1 := L * 0.42
		for sx in [-1.0, 1.0]:
			bx.call(0.11, 0.16, r1 - r0, sx * W * 0.3, yb - 0.07, (r0 + r1) * 0.5, DK)
	else:
		for sx in [-1.0, 1.0]:
			bx.call(0.08, 0.06, L * 0.7, sx * W * 0.33, yb - 0.03, 0.0, DK)
		bx.call(W * 0.18, 0.07, L * 0.5, 0.0, yb - 0.035, -0.1, DK)
	# Traverses : des longerons jusqu'au plancher.
	var bot: Variant = VehicleTypes.meta(car.type_id).get("bot")
	var yt := maxf(yb - 0.01, float(bot) + 0.05 if bot != null else 0.0)
	for z in [a * 0.85, -b * 0.6, (a - b) * 0.2]:
		bx.call(W * 0.66, yt - yb + 0.09, 0.1, 0.0, (yt + yb - 0.09) * 0.5, z, DK)
	var ar := car.type_id in UB_REAR
	if ar:
		bx.call(W * 0.32, 0.18, 0.62, 0.0, yb - 0.01, -b - 0.83, GR)
		bx.call(0.28, 0.16, 0.55, 0.0, yb - 0.05, -b + 0.12, GR)
	else:
		bx.call(W * 0.32, 0.18, 0.62, 0.0, yb - 0.1, a - 0.05, GR)
		bx.call(0.28, 0.16, 0.55, 0.0, yb - 0.08, a - 0.72, GR)
	if t["drive"] != "fwd" and not ar:
		var z0 := a - 1.02
		var z1 := -b + 0.14
		cyl_z.call(0.045, z0 - z1, 0.0, minf(yb - 0.09, wr * 1.05), (z0 + z1) * 0.5, ST, 8)
	# Différentiels : ceux d'un pont rigide au milieu de l'essieu, ceux d'une voiture sous le plancher (le reste : car_corners.gd).
	for e in CarCorners.axles(car, t):
		var z: float = e[0]
		var q := CarCorners.axle(t, e[1])
		if q["live"]:
			k.sphere(Vector3(0.0, wr, z), Vector3.ONE * 0.15, GR, 10, 8)
		elif q["drv"]:
			var xi: float = q["xi"]
			var yi: float = q["yi"]
			k.cone(Vector3(-xi - 0.03, yi, z), Vector3.RIGHT, 0.07, 0.07, 2.0 * xi + 0.06, GR, 10)
			bx.call(0.18, absf(yb - 0.04 - yi) + 0.12, 0.22, 0.0, (yb - 0.04 + yi) * 0.5, z, GR)
	if ar:
		bx.call(W * 0.36, 0.2, 0.55, 0.0, yb - 0.1, a - 0.66, BK)
	else:
		bx.call(W * 0.36, 0.2, 0.55, W * 0.16, yb - 0.1, -b + (1.2 if big else 0.75), BK)
	for q: Array in BRACES.get(car.type_id, []):
		for sx: float in ([-1.0, 1.0] if q[6] else [1.0]):
			# Mailles de 12 cm : le support se creuse avec ce qu'il porte (leviers de la dépanneuse).
			k.box(Vector3(q[0], q[1], q[2]), Transform3D(Basis(), Vector3(sx * float(q[3]), q[4], q[5])), DK, 0.12)
	return CarDamage._fine(k.commit(), 0.6, true, UB_MAX.get(car.type_id, []))     # longerons, tunnel et arbre en tronçons : ils plient


# ================================================================ phares

## Petit phare rond (rampe de phares du garage) : disque face à l'avant, compté parmi les phares.
static func lamp(car: Car, pos: Vector3, w: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = WheelMesh._cyl(w * 0.5, w * 0.5, 0.06, 18, true)
	mi.material_override = CarMats.head()
	mi.position = pos
	mi.rotation.y = -PI * 0.5
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	car.model.add_child(mi)
	car.damage.add_light(mi, true)
	return mi


## Faisceaux des phares la nuit (mkBeams) : un cône additif et un halo devant le phare le plus à
## gauche et le plus à droite ; ils s'éteignent avec le phare ou quand la voiture est éliminée.
static func beams(car: Car) -> void:
	var fr: Array = car.damage.lights().filter(func(l: Dictionary) -> bool:
		return l["front"] and absf((l["mi"] as Node3D).position.x) > 0.15)
	if fr.is_empty():
		return
	var lft: Dictionary = fr[0]
	var rgt: Dictionary = fr[0]
	for l in fr:
		if (l["mi"] as Node3D).position.x > (lft["mi"] as Node3D).position.x:
			lft = l
		if (l["mi"] as Node3D).position.x < (rgt["mi"] as Node3D).position.x:
			rgt = l
	var bn := Beams.new()
	bn.name = "Faisceaux"
	bn.car = car
	bn.add_to_group(BEAMS)
	car.model.add_child(bn)
	for l in ([lft] if lft == rgt else [lft, rgt]):
		var b := Node3D.new()
		b.position = (l["mi"] as Node3D).position + Vector3(0.0, 0.0, 0.05)
		bn.add_child(b)
		bn.items.append([b, l])
	bn.refresh()


## Cône ouvert du jeu web (ConeGeometry(2,7, 15, 18) : pointe au phare, ouvert vers l'avant,
## incliné de 0,06 rad vers le bas) ; UV.y = 1 à la pointe, 0 au bout.
static func _cone_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tilt := Basis(Vector3.RIGHT, -0.06)
	var seg := 18
	for i in seg:
		var a0 := TAU * i / seg
		var a1 := TAU * (i + 1) / seg
		var p0 := tilt * Vector3(cos(a0) * 2.7, sin(a0) * 2.7, 15.0)
		var p1 := tilt * Vector3(cos(a1) * 2.7, sin(a1) * 2.7, 15.0)
		var n0 := (tilt * Vector3(cos(a0), sin(a0), -0.18)).normalized()
		var n1 := (tilt * Vector3(cos(a1), sin(a1), -0.18)).normalized()
		for v in [[Vector3.ZERO, (n0 + n1).normalized(), Vector2(float(i) / seg, 1.0)], [p1, n1, Vector2(float(i + 1) / seg, 0.0)], [p0, n0, Vector2(float(i) / seg, 0.0)]]:
			st.set_normal(v[1])
			st.set_uv(v[2])
			st.add_vertex(v[0])
	return st.commit()


## Halo additif toujours face à la caméra (NFX.glow du jeu web), de taille s.
static func glow(col: Color, s: float) -> MeshInstance3D:
	if _glow_tex == null:
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.25, 1.0])
		g.colors = PackedColorArray([Color(1.0, 0.94, 0.78, 1.0), Color(1.0, 0.82, 0.55, 0.6), Color(1.0, 0.78, 0.47, 0.0)])
		_glow_tex = GradientTexture2D.new()
		_glow_tex.gradient = g
		_glow_tex.fill = GradientTexture2D.FILL_RADIAL
		_glow_tex.fill_from = Vector2(0.5, 0.5)
		_glow_tex.fill_to = Vector2(1.0, 0.5)
		_glow_tex.width = 64
		_glow_tex.height = 64
	var key := col.to_html()
	if not _glow_mats.has(key):
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.albedo_texture = _glow_tex
		m.albedo_color = col
		m.disable_fog = true
		_glow_mats[key] = m
	var q := QuadMesh.new()
	q.size = Vector2(s, s)
	var mi := MeshInstance3D.new()
	mi.mesh = q
	mi.material_override = _glow_mats[key]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


# ================================================================ gyrophares des skins

## Rampe de gyrophares (bleue ou orange) des skins, gyrophares de toit et flashs de calandre.
static func skin_bar(car: Car, sk: String) -> void:
	var old := car.model.get_node_or_null("Gyrophares")
	if old:
		old.queue_free()
	var s := Shop.skin(sk) if sk != "" else {}
	if not s.has("bar"):
		return
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var m: Dictionary = VehicleTypes.meta(car.type_id)
	var W: float = t["W"]
	var L: float = t["L"]
	var rd: float = t["ride"]
	var bus: bool = t.get("shape", "") == "bus"
	var roof: Array = m.get("roof", [rd + float(t["H"]) + float(t["cabH"]), 0.0])
	var c := Color.hex(0x2a62ffff) if s["bar"] == "blue" else Color.hex(0xff8a00ff)
	var bw := minf(1.25, W * 0.62)
	var fl := Flash.new()
	fl.name = "Gyrophares"
	fl.car = car
	car.model.add_child(fl)
	# Rampe : barre sombre et deux grands feux (ils alternent).
	var g := Node3D.new()
	g.position = Vector3(0.0, float(roof[0]) + 0.035, float(roof[1]) + (L * 0.36 if bus else 0.25))
	fl.add_child(g)
	var base := MeshInstance3D.new()
	base.mesh = _box(Vector3(bw, 0.07, 0.24))
	base.material_override = CarMats.dark()
	g.add_child(base)
	for i in 2:
		fl.lens(_box(Vector3(bw * 0.46, 0.09, 0.2)), Vector3((1.0 if i else -1.0) * bw * 0.25, 0.07, 0.0), g, "a", float(i), c)
	car.damage.add_part(g, 1, 55.0, 0.2)
	if DOME.has(sk):
		for sx in [-1.0, 1.0]:
			var d := Node3D.new()
			d.position = Vector3(sx * minf(W * 0.4, 1.0), float(roof[0]), float(roof[1]) - (L * 0.38 if bus else 0.55))
			fl.add_child(d)
			var db := MeshInstance3D.new()
			var cb := CylinderMesh.new()
			cb.top_radius = 0.11
			cb.bottom_radius = 0.11
			cb.height = 0.04
			cb.radial_segments = 16
			db.mesh = cb
			db.material_override = CarMats.dark()
			d.add_child(db)
			var cl := CylinderMesh.new()
			cl.top_radius = 0.085
			cl.bottom_radius = 0.095
			cl.height = 0.13
			cl.radial_segments = 16
			fl.lens(cl, Vector3(0.0, 0.08, 0.0), d, "r", 0.0 if sx > 0.0 else PI, c)
			car.damage.add_part(d, 1, 45.0, 0.1)
	if GRILLE.has(sk):
		var fz: float = m.get("fz", L * 0.5)
		for sx in [-1.0, 1.0]:
			fl.lens(_box(Vector3(0.12, 0.05, 0.03)), Vector3(sx * W * 0.18, rd + 0.42, fz + 0.04), fl, "g", 1.0 if sx > 0.0 else 0.0, c)


static func _box(size: Vector3) -> BoxMesh:
	var b := BoxMesh.new()
	b.size = size
	return b


## Feux d'un véhicule de secours : ils clignotent (Car.vis du jeu web) et s'éteignent sur l'épave.
class Flash extends Node3D:
	var car: Car
	var items: Array = []         # [matériau, sorte, phase, halo ou null]

	func lens(mesh: Mesh, pos: Vector3, parent: Node3D, kind: String, ph: float, c: Color) -> void:
		var m := StandardMaterial3D.new()
		m.albedo_color = c
		m.roughness = 0.25
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = 0.2
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = m
		mi.position = pos
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mi)
		var sp: MeshInstance3D = null
		if Quality.hq():
			sp = CarExtras.glow(c, 0.7 if kind == "g" else 1.4)
			sp.position = pos + Vector3(0.0, 0.03, 0.0)
			sp.transparency = 1.0
			parent.add_child(sp)
		items.append([m, kind, ph, sp])

	func _process(_dt: float) -> void:
		if car == null:
			return
		var st := Car.sim_t
		var tt := st * 7.0
		var f := int(floor(tt)) % 2
		var g := int(floor(tt * 2.5)) % 2
		for it in items:
			var kind: String = it[1]
			var ph: float = it[2]
			var k := 0.0
			if car.alive:
				if kind == "r":
					k = pow(maxf(0.0, sin(st * 9.0 + ph)), 6.0)
				elif kind == "g":
					k = 1.0 if (g == int(ph) and f == int(ph)) else 0.0
				else:
					k = 1.0 if f == int(ph) else 0.0
			(it[0] as StandardMaterial3D).emission_energy_multiplier = 0.2 + k * 3.2
			if is_instance_valid(it[3]):      # la pièce qui portait ce feu a pu être arrachée puis retirée (Fx._sink)
				var sp: MeshInstance3D = it[3]
				sp.transparency = 1.0 - k * (0.9 if Weather.night else 0.55)


## Faisceaux de nuit d'une voiture : visibles tant qu'elle roule et que son phare est intact.
class Beams extends Node3D:
	var car: Car
	var items: Array = []         # [place du faisceau, phare]

	## Le dessin commun naît avec la première voiture entrée en scène (à sa construction, elle n'a pas encore de parent).
	func _ready() -> void:
		var host := car.get_parent()
		if host and not host.has_meta(BEAMS):
			host.set_meta(BEAMS, true)
			host.add_child.call_deferred(BeamPool.new())

	func refresh() -> void:
		for it in items:
			(it[0] as Node3D).visible = Weather.night and car.alive and not (it[1] as Dictionary)["off"]

	func _process(_dt: float) -> void:
		if car:
			refresh()


## Groupe des faisceaux allumables (Beams), et marque du nœud qui porte leur dessin commun.
const BEAMS := &"faisceaux"


## Cônes et halos des phares de toutes les voitures, en deux dessins au lieu de quatre par voiture (bmUpd du jeu web).
class BeamPool extends Node3D:
	const MAX := 64
	var cones: MultiMesh
	var halos: MultiMesh

	func _init() -> void:
		name = "FaisceauxCommuns"
		physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF     # places déjà interpolées
		process_priority = 10
		if CarExtras._beam_mesh == null:
			CarExtras._beam_mesh = CarExtras._cone_mesh()
			CarExtras._beam_mat = ShaderMaterial.new()
			CarExtras._beam_mat.shader = load("res://shaders/car_beam.gdshader")
			CarExtras._beam_mat.render_priority = 1
		cones = _pool(CarExtras._beam_mesh, CarExtras._beam_mat)
		var gl := CarExtras.glow(Color(1.0, 0.94, 0.78), 1.3)
		var gm := gl.material_override.duplicate() as StandardMaterial3D
		gm.render_priority = 1
		halos = _pool(gl.mesh, gm)
		gl.free()

	func _pool(mesh: Mesh, m: Material) -> MultiMesh:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh
		mm.instance_count = MAX
		mm.visible_instance_count = 0
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.layers = Reflections.L_CARS                # pas dans la capture des reflets
		mi.custom_aabb = AABB(Vector3(-200.0, -20.0, -200.0), Vector3(400.0, 60.0, 400.0))
		add_child(mi)
		return mm

	func _process(_dt: float) -> void:
		var n := 0
		for bn: Beams in get_tree().get_nodes_in_group(BEAMS):
			if not is_instance_valid(bn.car) or not bn.is_visible_in_tree():
				continue
			var xf := bn.car.get_global_transform_interpolated() * bn.car.global_transform.affine_inverse() * bn.global_transform
			for it: Array in bn.items:
				var b := it[0] as Node3D
				if b.visible and n < MAX:
					var t := xf * b.transform
					cones.set_instance_transform(n, t)
					halos.set_instance_transform(n, t.translated_local(Vector3(0.0, 0.0, 0.08)))
					n += 1
		cones.visible_instance_count = n
		halos.visible_instance_count = n
		visible = n > 0


# ================================================================ toupie béton

static var _mix_mat: StandardMaterial3D
static var _mix_mesh := {}


## Skin « Toupie béton » sur un fourgon, une benne ou une dépanneuse : la caisse arrière est
## remplacée par une toupie rayée qui tourne (mixer du jeu web, 1,5 rad/s).
static func mixer(car: Car) -> void:
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var shape: String = t.get("shape", "")
	if not shape in ["box", "dump", "tow"]:
		return
	var m: Dictionary = VehicleTypes.meta(car.type_id)
	var L: float = t["L"]
	var W: float = t["W"]
	var wr: float = t["wr"]
	# La caisse, la benne ou la grue disparaissent.
	for n in car.model.find_children("*", "MeshInstance3D", true, false):
		var key := String(n.name).split("__")
		if key.size() >= 3 and (key[1] in ["cargo", "boom", "arceau", "levr"] or key[2] in ["cargo", "bed", "gravel", "deckm"]):
			(n as MeshInstance3D).visible = false
	var bx: Dictionary = m.get("boxes", {})
	# Vitrages : groupe « glass » (caisse) ou « static » (vitres rapportées des modèles relevés sur photos).
	var g: Array = bx.get("glass", bx.get("static", [0.0, 0.0, 0.0, 0.0, 0.0, L * 0.5]))
	var z0: float = float(g[2]) - 0.1 - (0.2 if shape == "tow" else 0.0)
	# mixcab : la toupie part derrière la cabine, pas derrière la dernière vitre ;
	# plateau et montants tiennent entre les ailes arrière du modèle, qui restent.
	var mixcab: bool = t.get("mixcab", false)
	var wd := 0.42 if mixcab else 0.55
	var wp := 0.22 if mixcab else 0.28
	if mixcab and bx.has("paint"):
		z0 = float(bx["paint"][2]) - 0.64
	var z1 := -L * 0.5 + 0.25
	var y0 := 2.0 * wr + (0.06 if shape == "dump" else 0.1)
	var ld := z0 - z1
	var zc := (z0 + z1) * 0.5
	var R := minf(W * 0.46, 1.12)
	# Toupie : profil tourné du jeu web, texture rayée.
	if not _mix_mesh.has(car.type_id):
		_mix_mesh[car.type_id] = _lathe([[0.0, 0.42], [0.14, 0.64], [0.38, 0.96], [0.65, 1.0], [0.88, 0.62], [1.0, 0.3]], R, ld, 28)
	if _mix_mat == null:
		var img := Image.create(256, 256, false, Image.FORMAT_RGB8)
		img.fill(Color.html("#f2f2ee"))
		for y in 256:
			for x in 256:
				# Bandes en biais (parallélogrammes de 26 px tous les 64 px).
				if posmod(x - y, 64) < 26:
					img.set_pixel(x, y, Color.html("#ee7414"))
		img.generate_mipmaps()
		_mix_mat = StandardMaterial3D.new()
		_mix_mat.albedo_texture = ImageTexture.create_from_image(img)
		_mix_mat.roughness = 0.42
		_mix_mat.metallic = 0.25
		_mix_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var piv := Node3D.new()
	piv.position = Vector3(0.0, y0 + R + 0.14, zc)
	piv.rotation.x = 0.17           # avant de la toupie plus bas que l'arrière (jeu web)
	car.model.add_child(piv)
	var drum := Drum.new()
	drum.car = car
	drum.mesh = _mix_mesh[car.type_id]
	drum.material_override = _mix_mat
	piv.add_child(drum)
	# Châssis, supports, rouleau, goulotte et échelle.
	var k := KitMesh.new()
	k.box(Vector3(W * wd, 0.24, ld + 0.3), Transform3D(Basis(), Vector3(0.0, y0, zc)), KitMesh.DARK)
	for sx in [-1.0, 1.0]:
		k.tube(Vector3(sx * W * wp, y0, z0 - 0.15), Vector3(sx * R * 0.3, y0 + R * 1.05, z0 - 0.35), 0.07, KitMesh.STEEL)
		k.tube(Vector3(sx * W * 0.32, y0, z1 + 0.45), Vector3(sx * R * 0.5, y0 + R * 1.1 + 0.25, z1 + 0.55), 0.07, KitMesh.STEEL)
	k.tube(Vector3(-W * 0.31, y0 + R * 1.75, z0 + 0.05), Vector3(W * 0.31, y0 + R * 1.75, z0 + 0.05), 0.22, KitMesh.STEEL)
	k.tube(Vector3(0.0, y0 + R * 1.25 + 0.35, z1 + 0.05), Vector3(0.0, y0 + R * 0.55, z1 - 0.5), 0.11, KitMesh.STEEL)
	k.box(Vector3(0.36, 0.06, 0.8), Transform3D(Basis(Vector3.RIGHT, -0.5), Vector3(0.0, y0 + R * 0.45, z1 - 0.75)), KitMesh.STEEL)
	for i in 6:
		k.box(Vector3(0.3, 0.03, 0.04), Transform3D(Basis(), Vector3(W * 0.32, y0 + 0.2 + i * 0.25, z1 + 0.3)), KitMesh.DARK)
	var mi := MeshInstance3D.new()
	mi.mesh = k.commit()
	car.model.add_child(mi)
	car.damage.add_part(piv, 1, 72.0, R * 0.8)


## Maillage tourné autour de Z : profil [t, r] (t de l'arrière à l'avant, r × R), longueur ld.
static func _lathe(prof: Array, R: float, ld: float, seg: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := prof.size()
	for i in n - 1:
		var p0: Array = prof[i]
		var p1: Array = prof[i + 1]
		var za := (float(p0[0]) - 0.5) * ld
		var zb := (float(p1[0]) - 0.5) * ld
		var ra := float(p0[1]) * R
		var rb := float(p1[1]) * R
		# Normale du profil (perpendiculaire au segment, vers l'extérieur).
		var nz := -(rb - ra) / maxf(Vector2(zb - za, rb - ra).length(), 1e-4)
		var nr := (zb - za) / maxf(Vector2(zb - za, rb - ra).length(), 1e-4)
		for j in seg:
			var a0 := TAU * j / seg
			var a1 := TAU * (j + 1) / seg
			var c0 := Vector2(cos(a0), sin(a0))
			var c1 := Vector2(cos(a1), sin(a1))
			var v := [Vector3(c0.x * ra, c0.y * ra, za), Vector3(c1.x * ra, c1.y * ra, za), Vector3(c1.x * rb, c1.y * rb, zb), Vector3(c0.x * rb, c0.y * rb, zb)]
			var nn := [Vector3(c0.x * nr, c0.y * nr, nz), Vector3(c1.x * nr, c1.y * nr, nz), Vector3(c1.x * nr, c1.y * nr, nz), Vector3(c0.x * nr, c0.y * nr, nz)]
			var uv := [Vector2(float(j) / seg, float(i) / (n - 1)), Vector2(float(j + 1) / seg, float(i) / (n - 1)), Vector2(float(j + 1) / seg, float(i + 1) / (n - 1)), Vector2(float(j) / seg, float(i + 1) / (n - 1))]
			for q in [0, 1, 2, 0, 2, 3]:
				st.set_normal(nn[q])
				st.set_uv(uv[q])
				st.add_vertex(v[q])
	return st.commit()


## Toupie qui tourne tant que la voiture roule encore.
class Drum extends MeshInstance3D:
	var car: Car

	func _process(dt: float) -> void:
		if car and car.alive:
			rotate_object_local(Vector3.BACK, dt * 1.5)
