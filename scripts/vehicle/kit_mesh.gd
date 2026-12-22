class_name KitMesh
extends RefCounted
## Petit constructeur de maillages pour les accessoires des modes Fury et Nawak
## (béliers, pointes, plaques, pots, yeux, missiles, caisses...).
## Toutes les formes d'un même groupe sont fusionnées en UN seul maillage
## (une seule image à dessiner par groupe : important pour une carte graphique intégrée).
## La couleur de chaque sommet porte la teinte (rgb, sRGB) et la rugosité (a), l'UV.x le métal,
## lus par shaders/kit.gdshader.

# Matériaux MAT du jeu web : rouille, acier, chrome, sombre, os (couleur sRGB, rugosité).
const RUST := Color(0.369, 0.227, 0.141, 0.85)
const STEEL := Color(0.478, 0.459, 0.431, 0.4)
const CHROME := Color(0.725, 0.718, 0.698, 0.25)
const DARK := Color(0.114, 0.11, 0.106, 0.75)
const BONE := Color(0.902, 0.863, 0.761, 0.65)
const METAL := {RUST: 0.35, STEEL: 0.85, CHROME: 0.95, DARK: 0.35, BONE: 0.0}

static var _mat: ShaderMaterial

var st := SurfaceTool.new()
## Métal des formes suivantes (-1 : d'après la couleur, voir METAL).
var metal := -1.0


func _init() -> void:
	st.begin(Mesh.PRIMITIVE_TRIANGLES)


## Matériau partagé par tous les accessoires.
static func material() -> ShaderMaterial:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = preload("res://shaders/kit.gdshader")
	return _mat


func commit() -> ArrayMesh:
	st.index()
	var m := st.commit()
	m.surface_set_material(0, material())
	return m


## Triangle donné dans le sens inverse des aiguilles d'une montre vu de l'extérieur ;
## Godot veut le sens des aiguilles d'une montre pour les faces avant, d'où l'ordre a, c, b.
func _tri3(a: Vector3, na: Vector3, b: Vector3, nb: Vector3, c: Vector3, nc: Vector3, col: Color) -> void:
	var mu := Vector2(metal if metal >= 0.0 else float(METAL.get(col, 0.9 if col.a < 0.4 else 0.3)), 0.0)
	st.set_color(col)
	st.set_uv(mu)
	st.set_normal(na)
	st.add_vertex(a)
	st.set_color(col)
	st.set_uv(mu)
	st.set_normal(nc)
	st.add_vertex(c)
	st.set_color(col)
	st.set_uv(mu)
	st.set_normal(nb)
	st.add_vertex(b)


func _tri(a: Vector3, b: Vector3, c: Vector3, n: Vector3, col: Color) -> void:
	_tri3(a, n, b, n, c, n, col)


func _quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3, col: Color) -> void:
	_tri(a, b, c, n, col)
	_tri(a, c, d, n, col)


## Pavé de dimensions size, placé par xf (centre du pavé). cell : côté maximal des mailles de chaque face (0 : une seule),
## pour un pavé qui doit se creuser avec la tôle.
func box(size: Vector3, xf: Transform3D, col: Color, cell := 0.0) -> void:
	var h := size * 0.5
	var bs := xf.basis
	var faces := [
		[Vector3.RIGHT, Vector3.UP, Vector3.BACK], [Vector3.LEFT, Vector3.UP, Vector3.FORWARD],
		[Vector3.UP, Vector3.BACK, Vector3.RIGHT], [Vector3.DOWN, Vector3.FORWARD, Vector3.RIGHT],
		[Vector3.BACK, Vector3.UP, Vector3.LEFT], [Vector3.FORWARD, Vector3.UP, Vector3.RIGHT]]
	for f in faces:
		var n: Vector3 = f[0]
		var u: Vector3 = f[1]
		var v: Vector3 = f[2]
		var c := n * h
		var uu := u * h
		var vv := v * h
		var nw := (bs * n).normalized()
		var nu := ceili(2.0 * uu.length() / cell) if cell > 0.0 else 1
		var nv := ceili(2.0 * vv.length() / cell) if cell > 0.0 else 1
		uu /= nu
		vv /= nv
		for i in nu:
			for j in nv:
				var m := c + uu * (2 * i + 1 - nu) + vv * (2 * j + 1 - nv)
				_quad(xf * (m - uu - vv), xf * (m + uu - vv), xf * (m + uu + vv), xf * (m - uu + vv), nw, col)


## Cône ou cylindre le long de dir, de la base p (rayon r0) au sommet (rayon r1), longueur h.
func cone(p: Vector3, dir: Vector3, r0: float, r1: float, h: float, col: Color, seg := 6) -> void:
	var y := dir.normalized()
	var x := y.cross(Vector3.UP if absf(y.y) < 0.9 else Vector3.RIGHT).normalized()
	var z := x.cross(y)
	var top := p + y * h
	var slope := (r0 - r1) / maxf(h, 0.001)
	for i in seg:
		var a0 := TAU * i / seg
		var a1 := TAU * (i + 1) / seg
		var d0 := x * cos(a0) + z * sin(a0)
		var d1 := x * cos(a1) + z * sin(a1)
		var n0 := (d0 + y * slope).normalized()
		var n1 := (d1 + y * slope).normalized()
		var b0 := p + d0 * r0
		var b1 := p + d1 * r0
		var t0 := top + d0 * r1
		var t1 := top + d1 * r1
		# Côté (normales lissées).
		_tri3(b0, n0, t1, n1, b1, n1, col)
		_tri3(b0, n0, t0, n0, t1, n1, col)
		_tri(p, b0, b1, -y, col)
		if r1 > 0.0:
			_tri(top, t1, t0, y, col)


## Pointe (cône) posée en p, tournée vers dir.
func spike(p: Vector3, dir: Vector3, r: float, h: float) -> void:
	cone(p, dir, r, 0.0, h, STEEL)


## Tube de a à b.
func tube(a: Vector3, b: Vector3, r: float, col: Color) -> void:
	cone(a, b - a, r, r, a.distance_to(b), col, 7)


## Sphère grossière (yeux, grenade...).
func sphere(c: Vector3, r: Vector3, col: Color, seg := 10, rings := 7) -> void:
	for j in rings:
		var v0 := PI * j / rings
		var v1 := PI * (j + 1) / rings
		for i in seg:
			var u0 := TAU * i / seg
			var u1 := TAU * (i + 1) / seg
			var pts := [Vector3(sin(v0) * cos(u0), cos(v0), sin(v0) * sin(u0)), Vector3(sin(v0) * cos(u1), cos(v0), sin(v0) * sin(u1)),
				Vector3(sin(v1) * cos(u1), cos(v1), sin(v1) * sin(u1)), Vector3(sin(v1) * cos(u0), cos(v1), sin(v1) * sin(u0))]
			var nn: Array[Vector3] = []
			for q in pts:
				nn.append(((q as Vector3) / r).normalized())
			_tri3(c + pts[0] * r, nn[0], c + pts[1] * r, nn[1], c + pts[2] * r, nn[2], col)
			_tri3(c + pts[0] * r, nn[0], c + pts[2] * r, nn[2], c + pts[3] * r, nn[3], col)
