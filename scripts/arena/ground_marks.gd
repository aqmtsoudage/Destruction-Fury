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
## Dôme, « Pleins feux » : les ornières sont une carte de profondeur (dep, 1 octet = 1 mm, DQ pixels par
## mètre) creusée en U sous chaque roue (_dig : fond plat, talus). La physique (rut_at) et
## le rendu (dep_tex, shaders/ground_dome.gdshader) lisent cette même carte ; le relief et la couleur
## peints ne reçoivent plus de sillons. Des lignes de course y sont déjà creusées au départ (DOME_LINES,
## même formule que tools/gen_arenas.py et docs/index.html).
## Alaska : même carte de profondeur pour la neige (DQ_SNOW pixels par mètre, aire plus grande) : la roue tasse la
## neige et s'y enfonce dès le premier passage, davantage dans la neige fraîche des chutes de neige (Weather.snow) ;
## rien sur la glace vive. Rendu : shaders/ground_snow.gdshader.
## Pacific Fury : même carte de profondeur (COTE_DQ pixels par mètre, shaders/ground_cote.gdshader).
## Sable (Pacific Fury et Dôme), même loi : un pneu est toujours enfoncé d'au moins 10 cm, à l'arrêt (_sand_sit, dès la
## grille de départ) comme en roulant, un peu plus dans le sable meuble et sous un véhicule lourd (_sand_eq) ;
## passages et patinages creusent ensuite jusqu'au plafond (SABLE_TOP). Rien sur la roche. Le creux précède la roue
## (elle roule toujours au fond) et son talus ne dépend que du sable. À Pacific Fury, la trace peinte reste, en plus
## clair : elle se lit de loin, là où le creux devient plus fin qu'un pixel. L'ombre de contact reste posée sur le
## sable quand la voiture s'y enfonce.
## Arènes à boue (mire : Stade, Clairière, Casse auto, Champ de maïs, Une promenade dans les bois) : même carte de
## profondeur et même calcul que le sable, moins profond (COTE_EQ0 à COTE_TOP1) ; rendu dans shaders/ground.gdshader. Le relief peint ne garde un
## sillon que sur l'herbe et la terre ferme, là où le creux ne fait que quelques millimètres.

const RQ := 4                 # cases d'ornière par mètre
const MAXS := 20              # traits par appel de dessin (voir ground_blit.gdshader)
const STAMP_DT := 1.0 / 30.0  # cadence des traces (stampAcc du jeu web)
const MIP_DT := 0.2           # envoi des traces aux niveaux de détail (gUp du jeu web)
const FLAT_DT := 0.4          # touffes couchées (tuftUpd du jeu web)
const DQ := 12                # Dôme : pixels par mètre de la carte de profondeur
const DQ_SNOW := 8            # Alaska : la même carte, à 8 pixels par mètre (aire de 204 x 160 m)
const COTE_DQ := 8            # Pacific Fury : idem (arène 2,6 fois plus grande : même poids de carte que le Dôme)
const LQ := 16                # pixels de dep par case de la carte grossière dlo (Dôme, Pacific Fury)
const SNOW_TILE := 8          # cases de profondeur par côté d'une tuile de neige (1 m)
const SNOW_FILL_RATE := 4.0   # mm/s par fortes chutes
const SNOW_FILL_GRACE := 12   # mm de neige tombée avant de commencer à combler une trace
const SNOW_FILL_BUDGET := 96  # tuiles examinées par pas de physique
## Sable (Pacific Fury, Dôme) : enfoncement des pneus (mm), à l'arrêt comme en roulant ; e = sable meuble de 0,05 (rivage
## ferme) à 1 (dune retournée). Au moins 10 cm partout, sauf sur la roche : 138 mm ici, les voitures étant dessinées à
## 1,38 fois leur taille, creusés à 142 parce que la carte (mailles de 12,5 cm) en rend jusqu'à 4 de moins sous un pneu étroit. Passages et patinages creusent ensuite jusqu'au plafond.
const SABLE_MIN := 142.0
const SABLE_MAX := 152.0      # à l'arrivée de la roue
const SABLE_TOP := 160.0      # plafond
const SABLE_EQ0 := 134.0      # véhicule de 2 t : SABLE_EQ0 + SABLE_EQ1 * e
const SABLE_EQ1 := 30.0
## Boue (mire), enfoncement (mm).
const COTE_EQ0 := 6.0         # profondeur d'équilibre d'un véhicule de 2 t : COTE_EQ0 + COTE_EQ1 * m
const COTE_EQ1 := 80.0
const COTE_TOP0 := 25.0       # plafond après passages et patinages : COTE_TOP0 + COTE_TOP1 * m
const COTE_TOP1 := 85.0
const COTE_PAD := 0.2         # le creux précède la roue d'un tampon de trajet (1/30 s) plus cette marge (m) :
const COTE_LEAD := 2.0        # elle n'en atteint jamais le bout ; au plus cette longueur (m)
const DOME_TRACK := 0.78      # demi-voie des lignes de course du départ (m)
## Lignes de course du départ : ellipse (cx, cz, a, b), profondeur de base (mm), ondes et phase.
const DOME_LINES := [
	[0.0, 0.0, 34.3, 19.4, 46.0, 3.0, 0.7],
	[0.0, 0.0, 56.8, 35.2, 38.0, 5.0, 2.1],
	[-14.0, 5.0, 5.5, 5.5, 60.0, 2.0, 0.0],
	[16.0, -6.0, 4.5, 4.5, 55.0, 2.0, 1.3],
]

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
## Dôme et Pacific Fury : carte de profondeur des ornières (mm), sa texture et son état au départ.
var dome := false
var snow := false           # Alaska : traces creusées dans la neige, rayures sur la glace
var cote := false           # Pacific Fury : traces creusées dans le sable
var _vert := PackedFloat32Array()      # Pacific Fury : dune verte par case, 0 (sable) à 1 (GVK du jeu web)
var vif := false            # sable à mottes et à grains (Arena.sable_vif) : trace peinte plus claire
var mire := false           # arènes à boue : mêmes traces creusées
var terre := false          # sol entièrement en terre nue et humide : ornières franches partout, plus profondes dans la boue
var wood := false           # Une promenade dans les bois : ni trace ni ornière sur le pont et dans la rivière
var deep := false           # carte de profondeur (Dôme, Alaska, Pacific Fury)
var dpx := DQ               # ses pixels par mètre
var dw := 0
var dh := 0
var dep := PackedByteArray()
var dep_tex: ImageTexture
var _dep0 := PackedByteArray()
var _dep_img: Image
var _dep_dirty := false
## Carte grossière (une case = LQ pixels de dep, 255 là où une ornière existe ou passe dans une case
## voisine). Le shader du sol la lit d'abord et saute toutes ses lectures de profondeur sur le sable intact.
var lw := 0
var lh := 0
var dlo := PackedByteArray()
var dlo_tex: ImageTexture
var _dlo0 := PackedByteArray()
var _dlo_img: Image
var _dt := 0.0
var _snow_cols := 0
var _snow_tiles := PackedInt32Array()
var _snow_touched := PackedInt32Array()
var _snow_filled := PackedInt32Array()
var _snow_cursor := 0
var _snow_elapsed := 0       # neige tombée en mm entiers
var _snow_fraction := 0.0
var _dep_neuf := false        # sable vif : creux neuf près de la caméra, à envoyer sans attendre MIP_DT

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
	dome = arena.kind == Arena.DOME
	snow = arena.kind == Arena.ALASKA
	cote = arena.kind == Arena.COTE
	if cote:
		_vert.resize(cw * ch)
		for i in cw * ch:
			_vert[i] = CoteData.lawn(i % cw - ox + 0.5, floorf(float(i) / cw) - oz + 0.5)
	vif = arena.sable_vif()
	wood = arena.kind == Arena.BOIS
	mire = arena.kind in [Arena.STADE, Arena.CLAIRIERE, Arena.CASSE, Arena.MAIS, Arena.BOIS]
	terre = arena.kind in [Arena.CASSE, Arena.MAIS, Arena.BOIS]
	deep = dome or snow or cote or mire
	dpx = DQ_SNOW if snow else COTE_DQ if cote or mire else DQ
	if deep:
		dw = cw * dpx
		dh = ch * dpx
		dep.resize(dw * dh)
		@warning_ignore("integer_division")
		lw = dw / LQ
		@warning_ignore("integer_division")
		lh = dh / LQ
		dlo.resize(lw * lh)
		if snow:
			@warning_ignore("integer_division")
			_snow_cols = dw / SNOW_TILE
			@warning_ignore("integer_division")
			_snow_touched.resize(_snow_cols * (dh / SNOW_TILE))
			_snow_filled.resize(_snow_touched.size())
			_snow_filled.fill(-1)
		if dome:
			_dome_lines()
		_dep0 = dep.duplicate()
		_dlo0 = dlo.duplicate()
		_dlo_img = Image.create_from_data(lw, lh, false, Image.FORMAT_R8, dlo)
		dlo_tex = ImageTexture.create_from_image(_dlo_img)
		_dep_img = Image.create_from_data(dw, dh, false, Image.FORMAT_R8, dep)
		dep_tex = ImageTexture.create_from_image(_dep_img)
	col_tex = _drawable(_paint("c"))
	bump_tex = _drawable(_paint("b"))
	var im := Image.create(1, 1, false, Image.FORMAT_RGBA8)
	im.fill(Color.WHITE)
	_src = ImageTexture.create_from_image(im)
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/ground_blit.gdshader")
	_pts.resize(MAXS)
	_cols.resize(MAXS)
	_prm.resize(MAXS)
	# Touffes : seulement dans les arènes en herbe, si le réglage Herbe les montre.
	_flat_on = arena.kind in [Arena.STADE, Arena.CLAIRIERE, Arena.STADE_XL, Arena.COTE] and Quality.value("gr") > 0
	flat_img = Image.create(rw, rh, false, Image.FORMAT_L8)
	flat_tex = ImageTexture.create_from_image(flat_img)
	_blob_mesh = PlaneMesh.new()
	_blob_mesh.size = Vector2.ONE
	_blob_mat = ShaderMaterial.new()
	_blob_mat.shader = Arena.creux(preload("res://shaders/car_blob.gdshader")) if vif else preload("res://shaders/car_blob.gdshader")
	_blob_mat.set_shader_parameter("blob", preload("res://assets/textures/blob.png"))
	_blob_mat.render_priority = -1


## Peinture du sol : « c » couleur, « b » relief ; à 24 pixels par mètre pour le préréglage PC, là où elle existe (arènes à
## lignes et marques peintes, tools/gen_ground.py pc).
func _paint(k: String) -> Texture2D:
	var p := "res://assets/arenas/ground/%s%s_%s" % [Arena.FILES[arena.kind], "_beton" if arena.beton() else "", k]
	return load(p + ("_pc.webp" if Quality.pc() and ResourceLoader.exists(p + "_pc.webp") else ".webp"))


## Filtre bicubique, seulement pour une image à agrandir.
func _up_for(src: Texture2D) -> ShaderMaterial:
	return _up if src.get_width() < gw else null


## Texture modifiable, remplie avec l'image précalculée (puis ses niveaux de détail).
func _drawable(src: Texture2D) -> DrawableTexture2D:
	var t := DrawableTexture2D.new()
	t.setup(gw, gh, DrawableTexture2D.DRAWABLE_FORMAT_RGBA8, Color.BLACK, true)
	t.blit_rect(Rect2i(0, 0, gw, gh), src, Color.WHITE, 0, _up_for(src))
	t.generate_mipmaps()
	return t


## Efface tout ce que le match a laissé au sol (clearMatch du jeu web) : peinture d'origine,
## terre retournée, ornières, touffes redressées.
func clear() -> void:
	for p in [[col_tex, "c"], [bump_tex, "b"]]:
		var t: DrawableTexture2D = p[0]
		var src := _paint(p[1])
		t.blit_rect(Rect2i(0, 0, gw, gh), src, Color.WHITE, 0, _up_for(src))
		t.generate_mipmaps()
	churn.fill(0.0)
	rut.fill(0.0)
	if deep:
		dep = _dep0.duplicate()
		dlo = _dlo0.duplicate()
		_dep_dirty = true
		_dt = MIP_DT
	if snow:
		_snow_tiles.clear()
		_snow_filled.fill(-1)
		_snow_cursor = 0
		_snow_elapsed = 0
		_snow_fraction = 0.0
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
	if deep:
		var gx := clampf((x + ox) * dpx - 0.5, 0.0, dw - 1.001)
		var gz := clampf((z + oz) * dpx - 0.5, 0.0, dh - 1.001)
		var a := int(gx)
		var b := int(gz)
		var q := b * dw + a
		return lerpf(lerpf(float(dep[q]), float(dep[q + 1]), gx - a), lerpf(float(dep[q + dw]), float(dep[q + dw + 1]), gx - a), gz - b) * 0.001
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


## Sol assombri sous les pieds de la banque d'herbes (x, z, rayon), par lots de MAXS taches voisines.
func assombrir(taches: Array[Vector3]) -> void:
	for d in range(0, taches.size(), MAXS):
		_n = 0
		for t in taches.slice(d, d + MAXS):
			_add(Vector4((t.x + ox) * gs, (t.y + oz) * gs, t.z * gs, 0.0), Vector4(18.0 / 255.0, 15.0 / 255.0, 6.0 / 255.0, 0.42), Vector4(0.0, 0.0, 2.0, 0.0), 0.0)
		var rc := Rect2i(_bb).grow(1).intersection(Rect2i(0, 0, gw, gh))
		if rc.size.x > 0 and rc.size.y > 0:
			_flush(rc, _n, false)
	_n = 0


# ---------------------------------------------------------------- tampons (stamp du jeu web)

func _physics_process(dt: float) -> void:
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
	if snow:
		_refill_snow(dt, Weather.snow)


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
	if _dep_dirty:
		_dt += dt
		# Sable : 30 envois par seconde tant qu'on creuse du sable neuf près de la caméra. À 0,2 s, le pneu avant d'une
		# voiture qui roule se posait sur du sable pas encore creusé à l'image : il était coupé net. (Web : digSend.)
		if _dt >= (STAMP_DT if _dep_neuf else MIP_DT):
			_dt = 0.0
			_dep_neuf = false
			_dep_dirty = false
			_dep_img.set_data(dw, dh, false, Image.FORMAT_R8, dep)
			dep_tex.update(_dep_img)
			_dlo_img.set_data(lw, lh, false, Image.FORMAT_R8, dlo)
			dlo_tex.update(_dlo_img)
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
	var fw := c.linear_velocity.dot(xf.basis.z)      # vitesse vers l'avant (m/s)
	var ww := c.ww * gs
	# Demi-largeur du pneu, avec une marge de filtrage pour la carte à 8 px/m.
	var snow_half_width := c.ww * 0.5 + 0.035
	for k in 4:
		var w: Dictionary = c.wheels[k]
		var wp := xf * Vector3(float(w["x"]), 0.0, float(w["z"]))
		var p := Vector2(wp.x, wp.z)
		var pr := prev[k]
		prev[k] = p
		var rest := sp < 0.3 and c.spin < 0.05
		if (cote or dome) and (not had or rest and not air and c.wheels[k]["pen"] > 0.0):
			_sand_sit(c, p, Vector2(xf.basis.z.x, xf.basis.z.z).normalized(), mf)
		if air:
			continue
		if snow and not c.lost[k] and (not had or rest):
			# À l'arrêt aussi, chaque pneu tasse la neige sous son appui ; jamais sur la glace.
			var cell0 := clampi(floori(p.y + oz), 0, ch - 1) * cw + clampi(floori(p.x + ox), 0, cw - 1)
			if arena.data.ice[cell0] <= 0.5:
				# 10 cm à l’échelle des voitures (× 1,38), plus 4 mm pour l’interpolation.
				if rut_at(p.x, p.y) < 0.138:
					_dig(p.x, p.y, p.x, p.y, 142.0, snow_half_width, 1.0)
				else:
					var ix := clampi(floori((p.x + ox) * dpx - 0.5), 0, dw - 2)
					var iz := clampi(floori((p.y + oz) * dpx - 0.5), 0, dh - 2)
					_touch_snow(ix, iz, ix + 1, iz + 1)
		if not had or rest:
			continue
		if wood and BoisData.no_marks(p.x, p.y, arena.height_at(p.x, p.y)):      # tablier du pont, lit de la rivière
			continue
		if cote and CoteData.bosse(p.x, p.y) > 0.05:      # pas de trace sur les pierres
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
			# Gomme : patinage, glisse, et aussi freinage appuyé en marche avant ou frein à main (roues arrière).
			var sb := slip
			if fw > 5.0:
				sb += (0.45 if c.in_brk > 0.6 else 0.0) + (0.6 if c.in_hb and k > 1 else 0.0)
			if sb > 0.3:
				_add(seg, Vector4(14.0 / 255.0, 14.0 / 255.0, 14.0 / 255.0, clampf((sb - 0.2) * 0.4, 0.0, 0.5)), Vector4(ww * 0.9, 0.0, 0.0, 0.0), ww * 0.9)
			continue
		if snow and arena.data.ice[ci] > 0.5:
			# Glace (Alaska) : ni ornière ni neige retournée ; une rayure claire, plus large et plus blanche quand
			# la roue patine ou glisse. Mêmes couleurs que stamp() de docs/index.html.
			if sp > 1.0:
				var iw := ww * (0.35 + minf(0.6, slip))
				_add(seg, Vector4(225.0 / 255.0, 235.0 / 255.0, 245.0 / 255.0, 0.1 + minf(0.35, slip * 0.5)), Vector4(iw, 0.0, 0.0, 0.0), iw)
			continue
		# Terre : boue retournée, ornière, sillon (relief puis couleur).
		var nc := minf(0.55, churn[ci] + 0.0016 * mf + slip * 0.012)
		if _flat_on and churn[ci] <= 0.1 and nc > 0.1:
			_flat_cell(ci)
		churn[ci] = nc
		if snow:
			# La neige porte une empreinte d'au moins 10 cm dès le premier passage ; elle se creuse
			# davantage selon le terrain, la neige fraîche et les passages successifs. Pas sur la glace.
			# La même loi est appliquée dans stamp() du jeu web.
			var fs: float = Weather.snow
			var ln := pr.distance_to(p)
			if ln < 3.0:
				var mv := ln > 0.05
				var u := (p - pr) / ln if mv else Vector2.ZERO
				var e := p + u * (ln + 0.2)
				if arena.data.ice[clampi(floori(e.y + oz), 0, ch - 1) * cw + clampi(floori(e.x + ox), 0, cw - 1)] > 0.5:
					e = p
				var q := e + u * (1.5 / dpx)
				var d0 := float(dep[clampi(floori((q.y + oz) * dpx), 0, dh - 1) * dw + clampi(floori((q.x + ox) * dpx), 0, dw - 1)])
				var step := (1.6 + m * 6.5) * mf * (1.0 + slip * 1.6) * (1.6 if lost else 1.0)
				var inc := maxf(1.0, step * clampf(ln / 0.25, 0.17, 1.0)) if mv else step * 0.17 * minf(1.0, slip * 3.0)
				_dig(pr.x, pr.y, e.x, e.y, minf(180.0, maxf(142.0 + 8.0 * m + 30.0 * fs, d0 + inc)), snow_half_width, 1.0, mv)
			# La couleur et le liseré suivent le creux dans ground_snow.gdshader.
			continue
		var a := clampf((0.06 + m * 0.1 + slip * 0.22) * mf, 0.0, 0.45) * (1.8 if lost else 1.0)
		# Profondeur des ornières ; l'adhérence et la résistance ne connaissent que m.
		var e := 0.35 + 0.65 * m if terre else m
		var sand := cote or dome
		if sand or mire:
			# Sable (Pacific Fury, Dôme : _sand_eq) et boue des autres arènes (e) : la roue s'enfonce tout de suite à sa
			# profondeur d'équilibre (selon le sol et la masse), puis chaque passage et chaque patinage creusent un peu plus (même vitesse que les
			# ornières des autres arènes), jusqu'au plafond. Le creux est prolongé un peu au-delà de l'endroit où
			# la roue sera au prochain tampon : elle roule toujours au fond de sa trace, à toutes les vitesses.
			var ln := pr.distance_to(p)
			if ln < 3.0:
				var mv := ln > 0.05
				var u := (p - pr) / ln if mv else Vector2.ZERO
				var q := p + u * minf(ln + COTE_PAD, COTE_LEAD)
				# Le creux s'arrête au goudron, à la roche, au pont et à l'eau.
				if not dome and (arena.data.tar[clampi(floori(q.y + oz), 0, ch - 1) * cw + clampi(floori(q.x + ox), 0, cw - 1)] > 0.5
						or wood and BoisData.no_marks(q.x, q.y, arena.height_at(q.x, q.y))):
					q = p
				var q0 := q + u * (1.5 / dpx)
				var d0 := float(dep[clampi(floori((q0.y + oz) * dpx), 0, dh - 1) * dw + clampi(floori((q0.x + ox) * dpx), 0, dw - 1)])
				var inc := (0.0016 + e * 0.0065) * mf * (1.0 + slip * 1.6) * (1.6 if lost else 1.0) * 1000.0 * (rutk if dome else 1.0)
				var kr := _sand_k(q) if sand else 1.0
				# Dune verte de Pacific Fury : la loi des pelouses du Stade et de la Clairière, fondue au bord du sable.
				var gv := _vert[_case(q)] if cote else 0.0
				var top := lerpf(SABLE_TOP * kr, COTE_TOP0 + COTE_TOP1 * e, gv) if sand else COTE_TOP0 + COTE_TOP1 * e
				var eq := lerpf(_sand_eq(e, mf) * kr, (COTE_EQ0 + COTE_EQ1 * e) * mf, gv) if sand else (COTE_EQ0 + COTE_EQ1 * e) * mf
				var dc := minf(top, maxf(eq, d0 + maxf(1.0, inc * clampf(ln / 0.25, 0.17, 1.0))))
				# Talus selon le sol seul (sable frais qui se tient : 39° à 44° ; boue : 17° à 27°) : avec le patinage, qui
				# change à chaque tampon, la paroi dessinait un chapelet de taches sous le soleil rasant.
				_dig(pr.x, pr.y, q.x, q.y, dc, c.ww * 0.42, lerpf(0.8 + 0.15 * e, 0.3 + 0.2 * e, gv) if sand else 0.3 + 0.2 * e, mv)
		if dome:
			continue
		if cote:
			# Trace peinte : sable tassé un peu plus sombre (plage ferme), sable frais retourné dans le sable
			# meuble. Pas de sillon dans le relief peint : le creux vient de la carte de profondeur.
			var lc := ww * (0.6 if lost else 1.0)
			# Sable à grains : la lumière et les mottes dessinent la trace, la peinture ne fait que l'éclaircir à peine.
			var tc := Vector3(86.0, 66.0, 40.0) if _vert[ci] > 0.5 else Vector3(140.0, 118.0, 86.0) if m < 0.35 else Vector3(186.0, 163.0, 124.0) if vif else Vector3(158.0, 136.0, 100.0)
			_add(seg, Vector4(tc.x / 255.0, tc.y / 255.0, tc.z / 255.0, a), Vector4(lc, 0.0, 0.0, 0.0), lc)
			continue
		if not mire:
			_rut_line(pr.x, pr.y, p.x, p.y, (0.0016 + m * 0.0065) * rutk * mf * (1.0 + slip * 1.6) * (1.6 if lost else 1.0), (0.03 + m * 0.075) * rutk)
		# Sillon peint dans le relief : seulement sur l'herbe et la terre ferme là où la carte de profondeur creuse la boue.
		var gk := 1.0 - smoothstep(0.1, 0.35, e) if mire else 1.0
		if gk > 0.0:
			_add(seg, Vector4(1.0, 1.0, 1.0, a * 0.4 * gk), Vector4(ww * 1.9, 1.0, 1.0, 0.0), ww * 1.9)
			_add(seg, Vector4(0.0, 0.0, 0.0, minf(0.75, a * 1.6) * gk), Vector4(ww * 0.75, 1.0, 1.0, 0.0), ww * 0.75)
		var cc := Vector4(86.0 / 255.0, 66.0 / 255.0, 40.0 / 255.0, a) if e < 0.35 else Vector4(30.0 / 255.0, 23.0 / 255.0, 16.0 / 255.0, a)
		if mire and e >= 0.35:      # le creux ajoute sa propre ombre
			cc = Vector4(48.0 / 255.0, 36.0 / 255.0, 24.0 / 255.0, a)
		if arena.kind == Arena.VOLCAN:      # gravier tassé, cendre retournée : gris chaud
			cc = Vector4(74.0 / 255.0, 64.0 / 255.0, 63.0 / 255.0, a) if m < 0.35 else Vector4(46.0 / 255.0, 40.0 / 255.0, 42.0 / 255.0, a)
		var lw := ww * (0.6 if lost else 1.0)
		_add(seg, cc, Vector4(lw, 0.0, 0.0, 0.0), lw)
	_prev[id] = prev
	if _n > 0:
		var rc := Rect2i(Vector2i(_bb.position.floor()), Vector2i(_bb.size.ceil()) + Vector2i.ONE).intersection(Rect2i(0, 0, gw, gh))
		if rc.size.x > 0 and rc.size.y > 0:
			_flush(rc, _n, true)


## Case d'un mètre sous un point.
func _case(p: Vector2) -> int:
	return clampi(floori(p.y + oz), 0, ch - 1) * cw + clampi(floori(p.x + ox), 0, cw - 1)


## Sable : 1, et 0 sur la roche de Pacific Fury (sndK du jeu web).
func _sand_k(p: Vector2) -> float:
	if dome:
		return 1.0
	return 1.0 - minf(1.0, float(arena.data.tar[clampi(floori(p.y + oz), 0, ch - 1) * cw + clampi(floori(p.x + ox), 0, cw - 1)]) * 2.0)


## Sable : profondeur (mm) où la roue descend tout de suite (sndEq du jeu web).
func _sand_eq(e: float, mf: float) -> float:
	return clampf((SABLE_EQ0 + SABLE_EQ1 * e) * mf, SABLE_MIN, SABLE_MAX)


## Roue à l'arrêt dans le sable : son creux, 30 cm de long sous le pneu (sndSit du jeu web).
func _sand_sit(c: Car, p: Vector2, u: Vector2, mf: float) -> void:
	var ci := clampi(floori(p.y + oz), 0, ch - 1) * cw + clampi(floori(p.x + ox), 0, cw - 1)
	var e := minf(1.0, arena.data.mud[ci] + churn[ci])
	var gv := _vert[ci] if cote else 0.0
	var q := lerpf(_sand_eq(e, mf) * _sand_k(p), (COTE_EQ0 + COTE_EQ1 * e) * mf, gv)
	if q < 1.0 or cote and CoteData.bosse(p.x, p.y) > 0.05 or rut_at(p.x, p.y) * 1000.0 > q - 4.0:
		return
	_dig(p.x - u.x * 0.15, p.y - u.y * 0.15, p.x + u.x * 0.15, p.y + u.y * 0.15, q, c.ww * 0.42, lerpf(0.8 + 0.15 * e, 0.3 + 0.2 * e, gv))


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


## Dôme, Alaska, Pacific Fury et arènes à boue : creuse un tronçon de trace dans la carte de profondeur. Fond plat de demi-largeur hw (m) à la
## profondeur dc (mm), talus de pente sl ; on garde le plus profond.
## Même calcul que dome_stamp (tools/gen_arenas.py) et dig (docs/index.html).
func _dig(x0: float, z0: float, x1: float, z1: float, dc: float, hw: float, sl: float, butt := false) -> void:
	var R := hw + dc / (1000.0 * sl)
	var i0 := maxi(0, floori((minf(x0, x1) - R + ox) * dpx))
	var i1 := mini(dw - 1, floori((maxf(x0, x1) + R + ox) * dpx))
	var j0 := maxi(0, floori((minf(z0, z1) - R + oz) * dpx))
	var j1 := mini(dh - 1, floori((maxf(z0, z1) + R + oz) * dpx))
	var dx := x1 - x0
	var dz := z1 - z0
	var l2 := dx * dx + dz * dz
	var il := 1.0 / l2 if l2 > 1e-9 else 0.0
	var k := sl * 1000.0
	var neuf := false
	for j in range(j0, j1 + 1):
		var pz := (j + 0.5) / dpx - oz - z0
		var row := j * dw
		for i in range(i0, i1 + 1):
			var px := (i + 0.5) / dpx - ox - x0
			var t := (px * dx + pz * dz) * il
			if butt and t > 1.0:
				continue             # bout franc à l'avant : la roue n'a pas encore creusé devant elle
			t = clampf(t, 0.0, 1.0)
			var ex := px - dx * t
			var ez := pz - dz * t
			var v := floori(minf(dc, dc - (sqrt(ex * ex + ez * ez) - hw) * k) + 0.5)
			var o := dep[row + i]
			if v > o:
				dep[row + i] = v
				_dep_dirty = true
				neuf = neuf or v > o + 8
				# Touffes : couchées là où la trace dépasse 8 mm (deux ou trois passages sur l'herbe, un seul dans la boue).
				if _flat_on and v > 8 and o <= 8:
					@warning_ignore("integer_division")
					flat_img.set_pixel(i * RQ / dpx, j * RQ / dpx, Color.WHITE)
					_flat_dirty = true
	if snow:
		_touch_snow(i0, j0, i1, j1)
		return
	# Carte grossière : les cases du tampon et leurs voisines.
	@warning_ignore("integer_division")
	for j in range(maxi(0, j0 / LQ - 1), mini(lh - 1, j1 / LQ + 1) + 1):
		@warning_ignore("integer_division")
		for i in range(maxi(0, i0 / LQ - 1), mini(lw - 1, i1 / LQ + 1) + 1):
			dlo[j * lw + i] = 255
	_dep_dirty = true
	if neuf and vif and not _dep_neuf and is_inside_tree():
		var cam := get_viewport().get_camera_3d()
		if cam and absf(x1 - cam.global_position.x) < 28.0 and absf(z1 - cam.global_position.z) < 28.0:
			_dep_neuf = true


## Prolonge la protection des tuiles du tampon ou des quatre échantillons sous une roue immobile.
@warning_ignore("integer_division")
func _touch_snow(x0: int, z0: int, x1: int, z1: int) -> void:
	if x1 < x0 or z1 < z0:
		return
	for z in range(z0 / SNOW_TILE, z1 / SNOW_TILE + 1):
		for x in range(x0 / SNOW_TILE, x1 / SNOW_TILE + 1):
			var tile := z * _snow_cols + x
			_snow_touched[tile] = _snow_elapsed
			if _snow_filled[tile] < 0:
				_snow_tiles.append(tile)
				_snow_filled[tile] = _snow_elapsed
				_snow_tile_mask(x, z, 1)


## En Alaska, dlo compte les tuiles actives entourant chaque case. Le shader lit seulement > 0.
@warning_ignore("integer_division")
func _snow_tile_mask(x: int, z: int, amount: int) -> void:
	var mx := x * SNOW_TILE / LQ
	var mz := z * SNOW_TILE / LQ
	for j in range(maxi(0, mz - 1), mini(lh - 1, mz + 1) + 1):
		for i in range(maxi(0, mx - 1), mini(lw - 1, mx + 1) + 1):
			dlo[j * lw + i] += amount
	_dep_dirty = true


## Visite bornée et tournante. L'horloge en mm permet de rattraper une tuile visitée plus tard
## sans retirer l'épaisseur des chutes tombées pendant le délai de protection.
@warning_ignore("integer_division")
func _refill_snow(dt: float, snowfall: float) -> void:
	if snowfall <= 0.0 or dt <= 0.0 or _snow_tiles.is_empty():
		return
	_snow_fraction += dt * snowfall * SNOW_FILL_RATE
	var whole := floori(_snow_fraction + 0.000001)
	_snow_fraction -= whole
	_snow_elapsed += whole
	for _i in mini(SNOW_FILL_BUDGET, _snow_tiles.size()):
		if _snow_tiles.is_empty():
			break
		_snow_cursor %= _snow_tiles.size()
		var tile := _snow_tiles[_snow_cursor]
		var loss := _snow_elapsed - maxi(_snow_filled[tile], _snow_touched[tile] + SNOW_FILL_GRACE)
		if loss > 0:
			var x := tile % _snow_cols
			var z := tile / _snow_cols
			var remains := false
			for j in range(z * SNOW_TILE, (z + 1) * SNOW_TILE):
				var start := j * dw + x * SNOW_TILE
				for k in range(start, start + SNOW_TILE):
					if dep[k] > 0:
						dep[k] = maxi(0, dep[k] - loss)
						remains = remains or dep[k] > 0
						_dep_dirty = true
			_snow_filled[tile] = _snow_elapsed
			if not remains:
				_snow_tiles[_snow_cursor] = _snow_tiles[-1]
				_snow_tiles.resize(_snow_tiles.size() - 1)
				_snow_filled[tile] = -1
				_snow_tile_mask(x, z, -1)
				continue
		_snow_cursor += 1


## Dôme : lignes de course déjà creusées au départ (voir DOME_LINES et dome_lines de gen_arenas.py).
func _dome_lines() -> void:
	for ln: Array in DOME_LINES:
		var cx: float = ln[0]
		var cz: float = ln[1]
		var a: float = ln[2]
		var b: float = ln[3]
		var n := ceili(PI * (a + b) / 0.3)
		for s: float in [-1.0, 1.0]:
			var px := 0.0
			var pz := 0.0
			for q in n + 1:
				var th := TAU * q / n
				var co := cos(th)
				var sn := sin(th)
				var nx := b * co
				var nz := a * sn
				var nl := sqrt(nx * nx + nz * nz)
				var x := cx + a * co + nx / nl * s * DOME_TRACK
				var z := cz + b * sn + nz / nl * s * DOME_TRACK
				if q > 0:
					_dig(px, pz, x, z, float(ln[4]) * (0.55 + 0.45 * sin(float(ln[5]) * th + float(ln[6]))), 0.11, 0.45)
				px = x
				pz = z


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
			# Sable et boue : la voiture enfoncée est sous la surface du terrain ; l'ombre reste posée
			# dessus (sinon son plan ressort du sable en arc net sur la moindre pente).
			b.position.y = 0.05 - (up if cote or dome or mire else maxf(0.0, up))
			var op := (0.84 if c.alive else 0.61) * clampf(1.0 - up / 3.5, 0.0, 1.0)
			if absf(op - float(_blob_op.get(c.get_instance_id(), -1.0))) > 0.004:
				_blob_op[c.get_instance_id()] = op
				b.set_instance_shader_parameter("opacity", op)
