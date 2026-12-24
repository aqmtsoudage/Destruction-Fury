class_name Backdrop
extends RefCounted
## Fond de décor : photos du ciel (tools/gen_sky.py, shaders/sky.gdshader) et cubes des reflets
## qui en sont tirés ; cube de reflets peint à la main du jeu web pour le Dôme (ENV / drawEnv,
## reference/web/index.html l. 443 et 449-456), collines en toile de fond (High et xHigh,
## l. 763-765) et faisceaux des projecteurs (TBEAMG / BEAMM2, l. 474 et 701). Les images du jeu
## web sont peintes au lancement avec les mêmes formes, couleurs et tirages aléatoires que ses canvas.


# ---------------------------------------------------------------- ciels photographiques

## Couleur moyenne (affichée, sRGB) de l'horizon de chaque photo, imprimée par tools/gen_sky.py :
## le ciel la prend sous l'horizon, et le brouillard la reprend (perspective atmosphérique).
const SKIES := {
	"clear": Color(0.7237, 0.7356, 0.7751),
	"cloudy": Color(0.6679, 0.6862, 0.7040),
	"rain": Color(0.5838, 0.5730, 0.5605),
	"fog": Color(0.6873, 0.6853, 0.6954),
	"afterglow": Color(0.2832, 0.2004, 0.1487),     # City, crépuscule après l'averse
	"ember": Color(0.2736, 0.0745, 0.0149),         # Casse auto, nuit au crépuscule
	"night": Color(0.1185, 0.1517, 0.2028),
	"night_cloudy": Color(0.1033, 0.1065, 0.1183),
	"dawn": Color(0.6178, 0.6819, 0.7524),
	# Champ de maïs (tools/gen_front_sky.py) : le front arrive, puis il couvre tout.
	"front_a": Color(0.7451, 0.6745, 0.5804),
	"front_b": Color(0.5333, 0.5412, 0.5490),
	# Skatepark (tools/gen_blue_sky.py) : heure bleue.
	"blue": Color(0.3294, 0.3843, 0.5412),
	# Alaska (tools/gen_alaska_sky.py) : crépuscule polaire, nuit polaire.
	"polar": Color(0.4392, 0.4549, 0.6275),
	"polar_n": Color(0.1020, 0.1569, 0.2824),
	# Pacific Fury (tools/gen_coast_sky.py) : fin d'après-midi sur l'océan, seul ciel de l'arène.
	"coast": Color(0.8549, 0.8000, 0.7216),
	# Une promenade dans les bois (tools/gen_bois_sky.py) : après-midi doré, puis dernières lueurs.
	"bois": Color(0.8078, 0.8157, 0.6980),
	"bois_soir": Color(0.8078, 0.5725, 0.4784),
	# Le réveil du volcan (tools/gen_volcan_sky.py) : juste après le coucher du soleil, seul ciel de l'arène.
	"volcan": Color(0.4078, 0.3216, 0.3922),
}


## Photo du ciel n (clé de SKIES) : 4096 x 768 avec les textures 2K et plus, sinon 2048 x 384.
## Navigateur : toujours 2048 x 384 (les fichiers *4k.jpg ne sont pas dans l'export Web).
static func sky_texture(n: String) -> Texture2D:
	var big := Quality.value("tx") >= 2 and not OS.has_feature("web")
	return load("res://assets/textures/sky/%s_%s.jpg" % [n, "4k" if big else "2k"]) as Texture2D


## Cube des reflets « Simples » tiré de la photo n (6 faces de 256 px précalculées par
## tools/gen_sky.py : le ciel au-dessus de l'horizon, le sol dessous), de size pixels.
static func sky_env_cube(n: String, size: int) -> Cubemap:
	var img := (load("res://assets/textures/sky/%s_env.jpg" % n) as Texture2D).get_image()
	if img.is_compressed():
		img.decompress()
	var faces: Array[Image] = []
	var fs := img.get_height()
	for i in 6:
		var f := img.get_region(Rect2i(i * fs, 0, fs, fs))
		if size != fs:
			f.resize(size, size, Image.INTERPOLATE_BILINEAR)
		f.generate_mipmaps()      # lu par les shaders des voitures (car_env.gdshaderinc), reflet flou
		faces.append(f)
	var cm := Cubemap.new()
	cm.create_from_images(faces)
	return cm


# ---------------------------------------------------------------- cube de reflets peint (drawEnv)

## Cube des reflets « Simples » du Dôme : n = nuit (toujours au Dôme). Faces S, S, U, D, S, S
## comme le CubeTexture du jeu web ; 128 px (256 en High et xHigh). Couleurs sRGB (décodées dans
## env_box.gdshader).
## dome : cube recalé sur l'arène « Pleins feux » (sable éclairé en bas, couronne turquoise de l'écran en haut).
static func env_cube(night: bool, size: int, dome := false) -> Cubemap:
	var s := _env_face(size, night, "S", dome)
	var u := _env_face(size, night, "U", dome)
	var d := _env_face(size, night, "D", dome)
	for f: Image in [s, u, d]:
		f.generate_mipmaps()      # lu par les shaders des voitures (car_env.gdshaderinc), reflet flou
	var cm := Cubemap.new()
	cm.create_from_images([s, s, u, d, s, s])
	return cm


static func _env_face(size: int, n: bool, face: String, dm := false) -> Image:
	var img := Image.create_empty(size, size, false, Image.FORMAT_RGBA8)
	var k := size / 128.0
	var top: Color
	var mid: Color
	var low: Color
	var gl: Array = []
	if n:
		match face:
			"S":
				top = Color("04060d")
				mid = Color("121420")
				low = Color("6a573b") if dm else Color("0b0a08")
				gl = [16, 48, 80, 112]
			"U":
				top = Color("03050b")
				mid = top
				low = top
			_:
				top = Color("6a573b") if dm else Color("0b0a08")
				mid = top
				low = top
	else:
		match face:
			"S":
				top = Color("2a2a48")
				mid = Color("e88a48")
				low = Color("2a2018")
				gl = [20, 108]
			"U":
				top = Color("1a1d36")
				mid = top
				low = top
			_:
				top = Color("2a2018")
				mid = top
				low = top
	# Dégradé vertical (arrêts 0 / 0,46 / 0,52 / 1, comme le canvas du jeu web).
	var band := Color("8f7650") if dm else Color("16140f") if n else Color("5a4030")
	for y in size:
		var t := (y + 0.5) / size
		var c: Color
		if t < 0.46:
			c = top.lerp(mid, t / 0.46)
		elif t < 0.52:
			c = mid.lerp(band, (t - 0.46) / 0.06)
		else:
			c = band.lerp(low, (t - 0.52) / 0.48)
		img.fill_rect(Rect2i(0, y, size, 1), c)
	if dm and face == "U":
		# Couronne turquoise sous l'écran géant, vue d'en dessous.
		_rect(img, k, 54.0, 54.0, 20.0, 20.0, Color("1a8f8a"))
		_rect(img, k, 57.0, 57.0, 14.0, 14.0, Color("05070c"))
	if gl.is_empty():
		return img
	# Bandeau du toit, tribunes et public moucheté, barrière rouge et blanche, puis les projecteurs.
	_rect(img, k, 0.0, 38.0, 128.0, 7.0, Color("07080b") if n else Color("2b2826"))
	_rect(img, k, 0.0, 44.0, 128.0, 1.5, Color("2a2a30") if n else Color("6d6a66"))
	_rect(img, k, 0.0, 45.0, 128.0, 15.0, Color("1d1b1a") if n else Color("4a4440"))
	var cols: Array = ["5a4b3c", "3c4a5a", "6a5a2a", "4a4a4a", "5a2a2a"] if n else ["b0473a", "3d6a96", "d8b240", "d9d4c8", "4b7a45", "222"]
	var sd := 11
	for i in 900:
		sd = (sd * 16807) % 2147483647
		var ci := int(float(sd) / 2147483647.0 * cols.size())
		sd = (sd * 16807) % 2147483647
		var x := float(sd) / 2147483647.0 * 128.0
		sd = (sd * 16807) % 2147483647
		var y := 46.0 + float(sd) / 2147483647.0 * 13.0
		_rect(img, k, x, y, 1.4, 1.2, Color(String(cols[ci])))
	var i2 := 0
	while i2 < 128:
		var red := (i2 / 6) % 2 == 1
		_rect(img, k, i2, 60.0, 6.0, 3.0, (Color("4a2420") if n else Color("b12a1d")) if red else (Color("6a6660") if n else Color("d9d4c8")))
		i2 += 6
	var r := 13.0 if n else 16.0
	var c0 := Color(245 / 255.0, 248 / 255.0, 1.0, 1.0) if n else Color(1.0, 245 / 255.0, 220 / 255.0, 0.9)
	var c1 := Color(220 / 255.0, 230 / 255.0, 1.0, 0.55) if n else Color(1.0, 235 / 255.0, 200 / 255.0, 0.35)
	for gx: int in gl:
		_glow(img, k, gx, 26.0, r, c0, c1)
	return img


## Rectangle plein avec bords anticrénelés (coordonnées du canvas de 128 px, k = échelle).
static func _rect(img: Image, k: float, x: float, y: float, w: float, h: float, c: Color) -> void:
	var x0 := x * k
	var y0 := y * k
	var x1 := (x + w) * k
	var y1 := (y + h) * k
	var sz := img.get_width()
	for py in range(maxi(0, floori(y0)), mini(sz, ceili(y1))):
		var cy := minf(y1, py + 1.0) - maxf(y0, float(py))
		for px in range(maxi(0, floori(x0)), mini(sz, ceili(x1))):
			var cov := cy * (minf(x1, px + 1.0) - maxf(x0, float(px)))
			if cov >= 0.999:
				img.set_pixel(px, py, c)
			elif cov > 0.0:
				img.set_pixel(px, py, img.get_pixel(px, py).lerp(c, cov))


## Halo radial (createRadialGradient) peint dans le carré (gx − 16, 10, 32, 32).
static func _glow(img: Image, k: float, gx: float, gy: float, r: float, c0: Color, c1: Color) -> void:
	var sz := img.get_width()
	for py in range(maxi(0, floori(10.0 * k)), mini(sz, ceili(42.0 * k))):
		for px in range(maxi(0, floori((gx - 16.0) * k)), mini(sz, ceili((gx + 16.0) * k))):
			var t := Vector2((px + 0.5) / k - gx, (py + 0.5) / k - gy).length() / r
			if t >= 1.0:
				continue
			# Interpolation en couleurs prémultipliées, comme le canvas.
			var a: float
			var rgb: Color
			if t < 0.25:
				var f := t / 0.25
				a = lerpf(c0.a, c1.a, f)
				rgb = (c0 * c0.a).lerp(c1 * c1.a, f)
			else:
				var f := (t - 0.25) / 0.75
				a = lerpf(c1.a, 0.0, f)
				rgb = (c1 * c1.a).lerp(Color(0, 0, 0, 0), f)
			var dst := img.get_pixel(px, py)
			img.set_pixel(px, py, Color(rgb.r + dst.r * (1.0 - a), rgb.g + dst.g * (1.0 - a), rgb.b + dst.b * (1.0 - a), 1.0))


# ---------------------------------------------------------------- collines (High et xHigh)

## Texture 2048 x 256 : 3 crêtes (#6b7a86, #4c5a52, #33402f), tirage aléatoire de graine 5.
static func hills_image() -> Image:
	const W := 2048
	const H := 256
	var img := Image.create_empty(W, H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	var sd := 5
	for layer: Array in [["6b7a86", 110.0, 150.0, 3.0], ["4c5a52", 80.0, 185.0, 5.0], ["33402f", 55.0, 215.0, 9.0]]:
		var col := Color(String(layer[0]))
		var amp: float = layer[1]
		var base: float = layer[2]
		var fr: float = layer[3]
		var ph := []
		for i in 3:
			sd = (sd * 16807) % 2147483647
			ph.append(float(sd) / 2147483647.0 * 6.0)
		# Crête échantillonnée tous les 8 px (lineTo du canvas), puis remplie jusqu'en bas.
		var ys := PackedFloat32Array()
		for xx in range(0, W + 1, 8):
			var t := float(xx) / W * TAU
			ys.append(base - amp * (0.55 * sin(t * fr + ph[0]) * 0.5 + 0.5) * (0.6 + 0.4 * sin(t * fr * 2.3 + ph[1])) - amp * 0.25 * absf(sin(t * fr * 5.7 + ph[2])))
		for x in W:
			var fx := (x + 0.5) / 8.0
			var i := mini(int(fx), ys.size() - 2)
			var y := lerpf(ys[i], ys[i + 1], fx - i)
			var yi := clampi(ceili(y), 0, H)
			if yi < H:
				img.fill_rect(Rect2i(x, yi, 1, H - yi), col)
			# Bord anticrénelé : la ligne de pixels coupée par la crête.
			var py := yi - 1
			if py >= 0:
				var cov := float(yi) - y
				var dst := img.get_pixel(x, py)
				var a := cov + dst.a * (1.0 - cov)
				if a > 0.0:
					var rgb := (col * cov + dst * dst.a * (1.0 - cov)) / a
					img.set_pixel(x, py, Color(rgb.r, rgb.g, rgb.b, a))
	img.generate_mipmaps()
	return img


## Cylindre ouvert de rayon 300 m (360 m dans le Stade XL), 64 m de haut, centré à y = 30.
## Teinte 0x1a2030 la nuit (couleur linéaire de three.js r128).
static func build_hills(parent: Node3D, xl: bool, night: bool) -> MeshInstance3D:
	var r := 300.0 * (1.2 if xl else 1.0)
	const SEG := 96
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in SEG:
		var u0 := float(i) / SEG
		var u1 := float(i + 1) / SEG
		var a0 := u0 * TAU
		var a1 := u1 * TAU
		var p0 := Vector3(r * sin(a0), 32.0, r * cos(a0))
		var p1 := Vector3(r * sin(a1), 32.0, r * cos(a1))
		var q0 := Vector3(p0.x, -32.0, p0.z)
		var q1 := Vector3(p1.x, -32.0, p1.z)
		for v: Array in [[p0, u0, 0.0], [q0, u0, 1.0], [p1, u1, 0.0], [p1, u1, 0.0], [q0, u0, 1.0], [q1, u1, 1.0]]:
			st.set_uv(Vector2(v[1], v[2]))
			st.add_vertex(v[0])
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_texture = ImageTexture.create_from_image(hills_image())
	m.albedo_color = Color.WHITE if not night else Color.hex(0x1a2030ff).linear_to_srgb()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	m.texture_repeat = true
	# Dessinées avant les autres objets transparents (elles sont derrière tout).
	m.render_priority = -100
	var mi := MeshInstance3D.new()
	mi.name = "Collines"
	mi.mesh = st.commit()
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = Vector3(0.0, 30.0, 0.0)
	parent.add_child(mi)
	return mi


# ---------------------------------------------------------------- faisceaux des projecteurs

static var _beam_mesh: ArrayMesh
static var _beam_mat: ShaderMaterial


## Cône ouvert de rayon 16 m sur 62 m, sommet à l'origine, ouvert vers −Z (look_at).
static func beam_mesh() -> ArrayMesh:
	if _beam_mesh:
		return _beam_mesh
	const SEG := 24
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var slope := 16.0 / 62.0
	for i in SEG:
		var a0 := float(i) / SEG * TAU
		var a1 := float(i + 1) / SEG * TAU
		var b0 := Vector3(16.0 * sin(a0), 16.0 * cos(a0), -62.0)
		var b1 := Vector3(16.0 * sin(a1), 16.0 * cos(a1), -62.0)
		var n0 := Vector3(sin(a0), cos(a0), slope).normalized()
		var n1 := Vector3(sin(a1), cos(a1), slope).normalized()
		var nm := (n0 + n1).normalized()
		# UV.y : 1 au sommet, 0 à la base (comme le ConeGeometry de three.js).
		st.set_normal(nm)
		st.set_uv(Vector2((i + 0.5) / SEG, 1.0))
		st.add_vertex(Vector3.ZERO)
		st.set_normal(n0)
		st.set_uv(Vector2(float(i) / SEG, 0.0))
		st.add_vertex(b0)
		st.set_normal(n1)
		st.set_uv(Vector2(float(i + 1) / SEG, 0.0))
		st.add_vertex(b1)
	_beam_mesh = st.commit()
	return _beam_mesh


static func beam_material() -> ShaderMaterial:
	if _beam_mat:
		return _beam_mat
	_beam_mat = ShaderMaterial.new()
	_beam_mat.shader = preload("res://shaders/flood_beam.gdshader")
	return _beam_mat
