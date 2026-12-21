class_name GroundMarks
extends Node
## Sol vivant pendant le match, repris du jeu web (stamp, rutLine, scorch, gUp, CHURN, RUT) :
## - traces noires de pneus qui patinent et traits clairs des jantes sur le goudron ;
## - sillons dans la terre : bord clair puis creux sombre dans le relief, terre marron ou
##   noire dans la couleur ; la terre retournée (CHURN) rend le sol plus boueux (mud_at) ;
## - ornières (RUT, 4 cases par mètre) : les roues s'y enfoncent (Arena.rut_at) ;
## - brûlures sous les moteurs en feu, les explosions, etc. (scorch).
## Les traces sont dessinées par la carte graphique dans la peinture du sol (DrawableTexture2D
## initialisées avec les images de tools/gen_ground.py, shaders/ground_blit.gdshader) ; CHURN
## et RUT restent sur le processeur (petites grilles). Tout repart de zéro à chaque match
## (l'arène est reconstruite, ou clear() entre deux matchs d'IA des menus).
## Ombre de contact (blob.png) sous chaque voiture à l'endroit.

const RQ := 4                 # cases d'ornière par mètre
const MAXS := 20              # traits par appel de dessin (voir ground_blit.gdshader)
const STAMP_DT := 1.0 / 30.0  # cadence des traces (stampAcc du jeu web)
const MIP_DT := 0.2           # envoi des traces aux niveaux de détail (gUp du jeu web)
const FLAT_DT := 0.4          # touffes couchées (tuftUpd du jeu web)

var arena: Arena
var col_tex: DrawableTexture2D
var bump_tex: DrawableTexture2D
var gs := 12.0                # pixels par mètre de la peinture (24 en xHigh sur ordinateur)
var gw := 0
var gh := 0
var ox := 0.0
var oz := 0.0
var cw := 0
var ch := 0
var rw := 0
var rh := 0
var rutk := 1.0
var churn := PackedFloat32Array()
var rut := PackedFloat32Array()
## Touffes couchées : 1 là où la terre est retournée ou creusée (RQ pixels par mètre).
var flat_img: Image
var flat_tex: ImageTexture

var _mat: ShaderMaterial
var _up: ShaderMaterial       # agrandissement bicubique des images précalculées (xHigh)
var _fine := false
var _src: ImageTexture
var _pts := PackedVector4Array()
var _cols := PackedVector4Array()
var _prm := PackedVector4Array()
var _n := 0
var _bb := Rect2()
var _tick := 0
var _gt := 0.0
var _ft := 0.0
var _col_dirty := false
var _bump_dirty := false
var _flat_dirty := false
var _flat_on := false
var _prev := {}               # voiture -> positions des 4 roues au dernier tampon
var _blobs := {}              # voiture -> ombre de contact
var _blob_op := {}            # voiture -> opacité envoyée à la carte graphique
var _blob_mat: ShaderMaterial
var _blob_mesh: PlaneMesh


## Prépare les textures du sol de l'arène (à appeler avant d'en construire le matériau).
func setup(p_arena: Arena) -> void:
	arena = p_arena
	name = "Traces"
	var d := arena.data
	gs = 9.0 if arena.kind == Arena.STADE_XL else 12.0
	# xHigh sur ordinateur : peinture deux fois plus fine (traces, lignes et texte plus nets). Les
	# images précalculées sont agrandies par un filtre bicubique (ground_up.gdshader). Pas dans le
	# navigateur : la mémoire d'un téléphone n'y suffirait pas.
	_fine = Quality.xq() and not OS.has_feature("web")
	if _fine:
		gs *= 2.0
		_up = ShaderMaterial.new()
		_up.shader = preload("res://shaders/ground_up.gdshader")
	ox = d.origin_x
	oz = d.origin_z
	cw = d.cells_x
	ch = d.cells_z
	gw = int(cw * gs)
	gh = int(ch * gs)
	rw = cw * RQ
	rh = ch * RQ
	rutk = 1.5 if arena.is_dirt() else 1.0
	churn.resize(cw * ch)
	rut.resize(rw * rh)
	var f: String = Arena.FILES[arena.kind]
	col_tex = _drawable(load("res://assets/arenas/ground/%s_c.webp" % f))
	bump_tex = _drawable(load("res://assets/arenas/ground/%s_b.webp" % f))
	var im := Image.create(1, 1, false, Image.FORMAT_RGBA8)
	im.fill(Color.WHITE)
	_src = ImageTexture.create_from_image(im)
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/ground_blit.gdshader")
	_pts.resize(MAXS)
	_cols.resize(MAXS)
	_prm.resize(MAXS)
	# Touffes : seulement dans les arènes en herbe, si le réglage Herbe les montre.
	_flat_on = arena.kind in [Arena.STADE, Arena.CLAIRIERE, Arena.STADE_XL, Arena.MAIS] and Quality.value("gr") > 0
	flat_img = Image.create(rw, rh, false, Image.FORMAT_L8)
	flat_tex = ImageTexture.create_from_image(flat_img)
	_blob_mesh = PlaneMesh.new()
	_blob_mesh.size = Vector2.ONE
	_blob_mat = ShaderMaterial.new()
	_blob_mat.shader = preload("res://shaders/car_blob.gdshader")
	_blob_mat.set_shader_parameter("blob", preload("res://assets/textures/blob.png"))
	_blob_mat.render_priority = -1


## Texture modifiable, remplie avec l'image précalculée (puis ses niveaux de détail).
func _drawable(src: Texture2D) -> DrawableTexture2D:
	var t := DrawableTexture2D.new()
	t.setup(gw, gh, DrawableTexture2D.DRAWABLE_FORMAT_RGBA8, Color.BLACK, true)
	t.blit_rect(Rect2i(0, 0, gw, gh), src, Color.WHITE, 0, _up)
	t.generate_mipmaps()
	return t


## Efface tout ce que le match a laissé au sol (clearMatch du jeu web) : peinture d'origine,
## terre retournée, ornières, touffes redressées.
func clear() -> void:
	var f: String = Arena.FILES[arena.kind]
	for p in [[col_tex, "c"], [bump_tex, "b"]]:
		var t: DrawableTexture2D = p[0]
		t.blit_rect(Rect2i(0, 0, gw, gh), load("res://assets/arenas/ground/%s_%s.webp" % [f, p[1]]), Color.WHITE, 0, _up)
		t.generate_mipmaps()
	churn.fill(0.0)
	rut.fill(0.0)
	flat_img.fill(Color.BLACK)
	flat_tex.update(flat_img)
	_prev.clear()
	_n = 0
	_col_dirty = false
	_bump_dirty = false
	_flat_dirty = false
	# Les voitures du match précédent (et leurs ombres) viennent d'être retirées.
	_blobs.clear()
	_blob_op.clear()


# ---------------------------------------------------------------- requêtes

## Profondeur d'ornière (m), interpolée entre les cases (rutAt du jeu web).
func rut_at(x: float, z: float) -> float:
	var fx := clampf((x + ox) * RQ - 0.5, 0.0, rw - 1.001)
	var fz := clampf((z + oz) * RQ - 0.5, 0.0, rh - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var k := j * rw + i
	return lerpf(lerpf(rut[k], rut[k + 1], u), lerpf(rut[k + rw], rut[k + rw + 1], u), v)


## Brûlure ronde de rayon r (m) sur la couleur du sol (scorch du jeu web).
func scorch(x: float, z: float, r: float) -> void:
	var X := (x + ox) * gs
	var Y := (z + oz) * gs
	var R := r * gs
	var rc := Rect2i(floori(X - R) - 1, floori(Y - R) - 1, ceili(2.0 * R) + 3, ceili(2.0 * R) + 3).intersection(Rect2i(0, 0, gw, gh))
	if rc.size.x <= 0 or rc.size.y <= 0:
		return
	_pts[0] = Vector4(X, Y, R, 0.0)
	_cols[0] = Vector4(10.0 / 255.0, 8.0 / 255.0, 6.0 / 255.0, 0.6)
	_prm[0] = Vector4(0.0, 0.0, 2.0, 0.0)
	_flush(rc, 1, false)


# ---------------------------------------------------------------- tampons (stamp du jeu web)

func _physics_process(_dt: float) -> void:
	var cars := _cars()
	_tick += 1
	# Ombres de contact : 60 fois par seconde suffisent (elles suivent la voiture).
	if _tick % maxi(1, roundi(Engine.physics_ticks_per_second / 60.0)) == 0:
		_update_blobs(cars)
	# Traces : 30 fois par seconde pour chaque voiture, les voitures étant réparties sur les
	# pas de physique pour lisser le coût.
	var per := maxi(1, roundi(Engine.physics_ticks_per_second * STAMP_DT))
	for i in cars.size():
		if (_tick + i) % per == 0 and is_instance_valid(cars[i]):
			_stamp_car(cars[i] as Car)


func _process(dt: float) -> void:
	_gt += dt
	if _gt > MIP_DT and (_col_dirty or _bump_dirty):
		_gt = 0.0
		if _col_dirty:
			col_tex.generate_mipmaps()
		if _bump_dirty:
			bump_tex.generate_mipmaps()
		_col_dirty = false
		_bump_dirty = false
	_ft += dt
	if _ft >= FLAT_DT:
		_ft = 0.0
		if _flat_dirty:
			_flat_dirty = false
			flat_tex.update(flat_img)


func _cars() -> Array:
	var m := arena.get_parent()
	var cs: Variant = m.get("cars") if m else null
	return cs if cs is Array else []


func _stamp_car(c: Car) -> void:
	var xf := c.global_transform
	var lv := c.linear_velocity
	var sp := Vector2(lv.x, lv.z).length()
	var mf := pow(c.mass_kg / 2000.0, 0.3)
	var air := c.gnd < 0.05
	_n = 0
	# Moteur en feu : petites brûlures sous la voiture.
	if c.alive and not air and (c.hp < 45.0 or float(c.zd[0]) > 65.0) and randf() < (0.3 if sp > 0.5 else 0.04):
		var e: Variant = c.damage.get("_eng") if c.damage else null
		var ev: Vector3 = e if e is Vector3 else Vector3(0.0, 0.0, 1.0)
		var ep := xf * Vector3(ev.x + randf_range(-0.2, 0.2), 0.0, ev.z)
		var R := randf_range(0.15, 0.32) * gs
		_add(Vector4((ep.x + ox) * gs, (ep.z + oz) * gs, R, 0.0), Vector4(10.0 / 255.0, 8.0 / 255.0, 6.0 / 255.0, 0.6), Vector4(0.0, 0.0, 2.0, 0.0), R)
	var id := c.get_instance_id()
	var prev: PackedVector2Array = _prev.get(id, PackedVector2Array())
	var had := prev.size() == 4
	if not had:
		prev.resize(4)
	var awd := c.drive_type == "awd"
	var fwd := c.drive_type == "fwd"
	var slip_r := minf(1.0, absf(c.slip_r) * 0.15)
	var ww := c.ww * gs
	for k in 4:
		var w: Dictionary = c.wheels[k]
		var wp := xf * Vector3(float(w["x"]), 0.0, float(w["z"]))
		var p := Vector2(wp.x, wp.z)
		var pr := prev[k]
		prev[k] = p
		if not had or air or (sp < 0.3 and c.spin < 0.05):
			continue
		var ci := clampi(floori(p.y + oz), 0, ch - 1) * cw + clampi(floori(p.x + ox), 0, cw - 1)
		var m := minf(1.0, arena.data.mud[ci] + churn[ci])
		var driven := awd or (k < 2 if fwd else k >= 2)
		var slip := (c.spin if driven else 0.0) + slip_r
		var lost: bool = c.lost[k]
		var seg := Vector4((pr.x + ox) * gs, (pr.y + oz) * gs, (p.x + ox) * gs, (p.y + oz) * gs)
		if arena.data.tar[ci] > 0.5:
			# Goudron : trait clair de la jante (pneu arraché), trace noire du pneu qui patine.
			if c.tf[k] == 2 and not lost and sp > 2.0:
				_add(seg, Vector4(205.0 / 255.0, 200.0 / 255.0, 190.0 / 255.0, 0.4), Vector4(0.1 * gs, 0.0, 0.0, 0.0), 0.1 * gs)
			if slip > 0.4:
				_add(seg, Vector4(14.0 / 255.0, 14.0 / 255.0, 14.0 / 255.0, clampf((slip - 0.3) * 0.3, 0.0, 0.35)), Vector4(ww * 0.9, 0.0, 0.0, 0.0), ww * 0.9)
			continue
		# Terre : boue retournée, ornière, sillon (relief puis couleur).
		var nc := minf(0.55, churn[ci] + 0.0016 * mf + slip * 0.012)
		if _flat_on and churn[ci] <= 0.1 and nc > 0.1:
			_flat_cell(ci)
		churn[ci] = nc
		var a := clampf((0.06 + m * 0.1 + slip * 0.22) * mf, 0.0, 0.45) * (1.8 if lost else 1.0)
		_rut_line(pr.x, pr.y, p.x, p.y, (0.0016 + m * 0.0065) * rutk * mf * (1.0 + slip * 1.6) * (1.6 if lost else 1.0), (0.03 + m * 0.075) * rutk)
		_add(seg, Vector4(1.0, 1.0, 1.0, a * 0.4), Vector4(ww * 1.9, 1.0, 1.0, 0.0), ww * 1.9)
		_add(seg, Vector4(0.0, 0.0, 0.0, minf(0.75, a * 1.6)), Vector4(ww * 0.75, 1.0, 1.0, 0.0), ww * 0.75)
		var cc := Vector4(86.0 / 255.0, 66.0 / 255.0, 40.0 / 255.0, a) if m < 0.35 else Vector4(30.0 / 255.0, 23.0 / 255.0, 16.0 / 255.0, a)
		var lw := ww * (0.6 if lost else 1.0)
		_add(seg, cc, Vector4(lw, 0.0, 0.0, 0.0), lw)
	_prev[id] = prev
	if _n > 0:
		var rc := Rect2i(Vector2i(_bb.position.floor()), Vector2i(_bb.size.ceil()) + Vector2i.ONE).intersection(Rect2i(0, 0, gw, gh))
		if rc.size.x > 0 and rc.size.y > 0:
			_flush(rc, _n, true)


## Ajoute un trait au lot de la voiture (s : segment ou brûlure, w : largeur pour l'encadrement).
func _add(s: Vector4, col: Vector4, prm: Vector4, w: float) -> void:
	if _n >= MAXS:
		return
	var h := w * 0.5 + 2.0
	var r := Rect2(minf(s.x, s.z) - h, minf(s.y, s.w) - h, absf(s.z - s.x) + 2.0 * h, absf(s.w - s.y) + 2.0 * h)
	if prm.z > 1.5:
		r = Rect2(s.x - s.z - 2.0, s.y - s.z - 2.0, 2.0 * s.z + 4.0, 2.0 * s.z + 4.0)
	_bb = r if _n == 0 else _bb.merge(r)
	_pts[_n] = s
	_cols[_n] = col
	_prm[_n] = prm
	_n += 1


## Dessine le lot de traits dans la couleur (et le relief si both).
func _flush(rc: Rect2i, n: int, both: bool) -> void:
	_mat.set_shader_parameter("rect", Vector4(rc.position.x, rc.position.y, rc.size.x, rc.size.y))
	_mat.set_shader_parameter("count", n)
	_mat.set_shader_parameter("pts", _pts)
	_mat.set_shader_parameter("cols", _cols)
	_mat.set_shader_parameter("prm", _prm)
	if both:
		col_tex.blit_rect_multi(rc, [_src], [bump_tex], Color.WHITE, 0, _mat)
		_bump_dirty = true
	else:
		col_tex.blit_rect(rc, _src, Color.WHITE, 0, _mat)
	_col_dirty = true


## Ornière le long du trajet d'une roue (rutLine du jeu web) : pas de 12 cm, noyau 3 x 3
## (1 / 0,4 / 0,2), profondeur plafonnée à mx. Les pas qui tombent dans la même case sont
## regroupés (même résultat, moins de calculs).
func _rut_line(x0: float, z0: float, x1: float, z1: float, d: float, mx: float) -> void:
	var L := Vector2(x1 - x0, z1 - z0).length()
	var n := maxi(1, ceili(L / 0.12))
	var li := -99999
	var lj := -99999
	var mult := 0
	for s in n + 1:
		var t := float(s) / n
		var ci := floori((x0 + (x1 - x0) * t + ox) * RQ)
		var cj := floori((z0 + (z1 - z0) * t + oz) * RQ)
		if ci == li and cj == lj:
			mult += 1
			continue
		if mult > 0:
			_rut_add(li, lj, d * 0.5 * mult, mx)
		li = ci
		lj = cj
		mult = 1
	_rut_add(li, lj, d * 0.5 * mult, mx)


const _RUT_W := [0.2, 0.4, 0.2, 0.4, 1.0, 0.4, 0.2, 0.4, 0.2]


func _rut_add(ci: int, cj: int, a: float, mx: float) -> void:
	var m2 := mx * 0.7
	for n in 9:
		var i := ci + n % 3 - 1
		var j := cj + n / 3 - 1
		if i < 0 or j < 0 or i >= rw or j >= rh:
			continue
		var k := j * rw + i
		var r0 := rut[k]
		var v := minf(mx if n == 4 else m2, r0 + a * float(_RUT_W[n]))
		if v > 0.006 and r0 <= 0.006 and _flat_on:
			flat_img.set_pixel(i, j, Color.WHITE)
			_flat_dirty = true
		rut[k] = v


## Case de terre retournée : les touffes de ce mètre carré se couchent.
func _flat_cell(ci: int) -> void:
	var i := (ci % cw) * RQ
	var j := (ci / cw) * RQ
	flat_img.fill_rect(Rect2i(i, j, RQ, RQ), Color.WHITE)
	_flat_dirty = true


# ---------------------------------------------------------------- ombres de contact

## Ombre ronde sous chaque voiture (jeu web : blob.png, W x 1,3 sur L x 1,12, opacité 0,72,
## 0,52 pour une épave, qui s'efface quand la voiture s'éloigne du sol).
func _update_blobs(cars: Array) -> void:
	for o in cars:
		if not is_instance_valid(o):
			continue
		var c: Car = o
		var b: MeshInstance3D = _blobs.get(c.get_instance_id())
		if b == null or not is_instance_valid(b):
			b = MeshInstance3D.new()
			b.name = "OmbreContact"
			b.mesh = _blob_mesh
			b.material_override = _blob_mat
			b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var t: Dictionary = VehicleTypes.TYPES[c.type_id]
			b.scale = Vector3(float(t["W"]) * 1.3, 1.0, float(t["L"]) * 1.12)
			c.add_child(b)
			_blobs[c.get_instance_id()] = b
		var xf := c.global_transform
		var p := xf.origin
		var up := p.y - arena.ground_y(p.x, p.z, p.y)
		var vis := xf.basis.y.y > 0.6 and up < 3.5
		if b.visible != vis:
			b.visible = vis
		if vis:
			b.position.y = 0.05 - maxf(0.0, up)
			var op := (0.72 if c.alive else 0.5236) * clampf(1.0 - up / 3.5, 0.0, 1.0)
			if absf(op - float(_blob_op.get(c.get_instance_id(), -1.0))) > 0.004:
				_blob_op[c.get_instance_id()] = op
				b.set_instance_shader_parameter("opacity", op)
