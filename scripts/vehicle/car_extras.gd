class_name CarExtras
extends RefCounted
## Éléments du jeu web ajoutés aux modèles 3D des voitures (Car.build, underbody, mkBeams et vis
## dans reference/web/index.html) :
## - dessous de caisse : longerons, boîte, arbre de transmission, différentiels, échappement et
##   réservoir (l. 1586-1599) ; les trains roulants sont dans car_corners.gd ;
## - numéro de course sur le toit (l. 1572) ;
## - faisceaux des phares la nuit, avec un halo devant chaque phare (l. 1830, 479-482) ;
## - rampe de gyrophares des skins, gyrophares de toit et flashs de calandre qui clignotent
##   (l. 1564-1570 et 1839) ;
## - petits phares ronds (rampe de phares du garage).

static var _ub := {}
static var _ub_mat: StandardMaterial3D
static var _beam_mesh: ArrayMesh
static var _beam_mat: ShaderMaterial
static var _glow_tex: GradientTexture2D
static var _glow_mats := {}
static var _num_shader: Shader

# Skins avec gyrophares de toit (dome) et flashs dans la calandre (grille), comme SKN du jeu web.
const DOME := ["ambu", "fire"]
const GRILLE := ["police", "gend", "ambu", "fire"]
## Modèles dont la ligne d'échappement arrière est modelée : ni silencieux ni tube générique, longerons arrêtés à l'essieu (web : OWNTAIL).
const OWN_TAIL := ["rd", "jp", "pk"]


# ================================================================ dessous de caisse

## Dessous de caisse (un seul maillage par modèle de véhicule, couleurs linéaires du jeu web).
static func underbody(car: Car) -> void:
	var id := car.type_id
	if not _ub.has(id):
		_ub[id] = _build_underbody(car)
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
## Pupitre des leviers de la dépanneuse, console du marchepied de la citerne, barres des bavettes du bus.
const BRACES := {
	"tw": [[0.56, 0.3, 0.24, 1.205, 1.75, -3.705, true]],
	"ct": [[0.25, 0.36, 0.3, 0.83, 0.82, 1.72, false]],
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
	var yb := rd - 0.01 + float(t.get("ub", 0.0))      # ub : mécanique remontée dans une caisse basse à fond plat (sp)
	var k := KitMesh.new()
	var bx := func(w: float, h: float, l: float, x: float, y: float, z: float, c: Color) -> void:
		k.box(Vector3(w, h, l), Transform3D(Basis(), Vector3(x, y, z)), c)
	var cyl_z := func(r: float, l: float, x: float, y: float, z: float, c: Color, n: int) -> void:
		k.cone(Vector3(x, y, z - l * 0.5), Vector3(0, 0, 1), r, r, l, c, n)
	var own: bool = car.type_id in OWN_TAIL
	if big:
		var r0 := -b if own else -L * 0.42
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
	bx.call(W * 0.32, 0.18, 0.62, 0.0, yb - 0.1, a - 0.05, GR)
	bx.call(0.28, 0.16, 0.55, 0.0, yb - 0.08, a - 0.72, GR)
	if t["drive"] != "fwd":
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
	var ex := -W * 0.22
	var m0 := -b + 0.65
	var e0 := a - 0.45
	var e1 := m0 + 0.28
	var t0 := m0 - 0.28
	# pot : retrait (m) du bout de tube, pour un modèle dont l'échappement est caché (rr)
	var t1 := -L * 0.5 + float(t.get("pot", 0.04))
	cyl_z.call(0.035, e0 - e1, ex, yb - 0.08, (e0 + e1) * 0.5, ST, 6)
	if not own:
		cyl_z.call(0.12, 0.56, ex, yb - 0.1, m0, RU, 12)
	if t0 > t1 and not own and not t.get("xo", false):      # xo : sortie d'échappement déjà dans le modèle, silencieux générique gardé
		cyl_z.call(0.04, t0 - t1, ex, yb - 0.08, (t0 + t1) * 0.5, ST, 6)
	bx.call(W * 0.36, 0.2, 0.55, W * 0.16, yb - 0.1, -b + (1.2 if big else 0.75), BK)
	for q: Array in BRACES.get(car.type_id, []):
		for sx: float in ([-1.0, 1.0] if q[6] else [1.0]):
			bx.call(q[0], q[1], q[2], sx * float(q[3]), q[4], q[5], DK)
	return CarDamage._fine(k.commit(), 0.6, true)     # longerons, tunnel et arbre en tronçons : ils plient


# ================================================================ numéro sur le toit

## Rond crème et numéro noir posés sur le toit (0,8 m, 1,3 m pour les longs véhicules).
static func roof_number(car: Car, num: int) -> void:
	var old := car.model.get_node_or_null("NumeroToit")
	if old:
		old.queue_free()
	if num <= 0:
		return
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var m: Dictionary = VehicleTypes.meta(car.type_id)
	var roof: Array = m.get("roof", [float(t["ride"]) + float(t["H"]) + float(t["cabH"]), 0.0])
	var ds := 1.3 if float(t["L"]) > 6.0 else 0.8
	if _num_shader == null:
		_num_shader = load("res://shaders/car_num.gdshader")
	var mat := ShaderMaterial.new()
	mat.shader = _num_shader
	mat.set_shader_parameter("digits", LiveryArt.digits())
	mat.set_shader_parameter("num", num)
	var q := QuadMesh.new()
	q.size = Vector2(ds, ds)
	var mi := MeshInstance3D.new()
	mi.name = "NumeroToit"
	mi.mesh = q
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Couché sur le toit, le haut du numéro vers l'avant (rotation (-π/2, 0, π) du jeu web).
	mi.transform = Transform3D(Basis(Vector3(-1, 0, 0), Vector3(0, 0, 1), Vector3(0, 1, 0)), Vector3(0.0, float(roof[0]) + 0.012, float(roof[1])))
	mi.set_meta("p0", mi.position)
	car.model.add_child(mi)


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
	if _beam_mesh == null:
		_beam_mesh = _cone_mesh()
		_beam_mat = ShaderMaterial.new()
		_beam_mat.shader = load("res://shaders/car_beam.gdshader")
	var bn := Beams.new()
	bn.name = "Faisceaux"
	bn.car = car
	car.model.add_child(bn)
	for l in ([lft] if lft == rgt else [lft, rgt]):
		var b := MeshInstance3D.new()
		b.mesh = _beam_mesh
		b.material_override = _beam_mat
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b.position = (l["mi"] as Node3D).position + Vector3(0.0, 0.0, 0.05)
		b.sorting_offset = 4.0
		var gl := glow(Color(1.0, 0.94, 0.78), 1.3)
		gl.position = Vector3(0.0, 0.0, 0.08)
		b.add_child(gl)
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
			var sp: MeshInstance3D = it[3]
			if sp and is_instance_valid(sp):
				sp.transparency = 1.0 - k * (0.9 if Weather.night else 0.55)


## Faisceaux de nuit : visibles tant que la voiture roule et que son phare est intact.
class Beams extends Node3D:
	var car: Car
	var items: Array = []         # [faisceau, phare]

	func refresh() -> void:
		for it in items:
			(it[0] as Node3D).visible = Weather.night and car.alive and not (it[1] as Dictionary)["off"]

	func _process(_dt: float) -> void:
		if car:
			refresh()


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
		if key.size() >= 3 and (key[1] in ["cargo", "boom"] or key[2] in ["cargo", "bed", "gravel", "deckm"]):
			(n as MeshInstance3D).visible = false
	var bx: Dictionary = m.get("boxes", {})
	# Vitrages : groupe « glass » (caisse) ou « static » (vitres rapportées des modèles relevés sur photos).
	var g: Array = bx.get("glass", bx.get("static", [0.0, 0.0, 0.0, 0.0, 0.0, L * 0.5]))
	var z0: float = float(g[2]) - 0.1 - (0.2 if shape == "tow" else 0.0)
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
	k.box(Vector3(W * 0.55, 0.24, ld + 0.3), Transform3D(Basis(), Vector3(0.0, y0, zc)), KitMesh.DARK)
	for sx in [-1.0, 1.0]:
		k.tube(Vector3(sx * W * 0.28, y0, z0 - 0.15), Vector3(sx * R * 0.3, y0 + R * 1.05, z0 - 0.35), 0.07, KitMesh.STEEL)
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
