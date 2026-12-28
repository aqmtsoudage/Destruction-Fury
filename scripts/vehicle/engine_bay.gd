class_name EngineBay
extends RefCounted
## Moteur et compartiment moteur sous le capot : bloc, culasses, admission, échappement, filtre à air,
## poulies et courroie, radiateur avec son ventilateur, durites, batterie, cloison pare-feu, planche
## de bord de l'habitacle masquée, parois et plancher.
## Un seul maillage par modèle (une surface par matériau, voir MATS), préparé une fois ; chaque voiture le
## pose, caché, sous son capot et ne le montre que quand le capot s'ouvre, se plie ou part
## (CarDamage._reveal_engine). Il suit les bosses de la caisse : même shader que les pièces fixes
## (car_part.gdshader), donc un nez écrasé écrase aussi le radiateur et le moteur.
## Moteur transversal pour les tractions, en long pour les autres ; en V pour les 8 cylindres ; turbo pour les diesels.
## Moteur arrière (l'autocar) : même compartiment tourné d'un demi-tour, sous une trappe sur la face arrière.
## Moteur derrière les sièges et capot avant (clé eng du modèle en arrière, s5) : la roue de secours prend la place du
## moteur sous le capot, avec le radiateur, la batterie et le servofrein ; le moteur, lui, est dans le modèle.
## À l'avant, tout reste dans la carrosserie : parois, plancher, radiateur, batterie et tourelles suivent
## l'enveloppe relevée par Shell (même calcul que bayShell du jeu web).

## Matériaux, dans l'ordre des surfaces.
const MATS := ["iron", "alu", "dark", "chrome", "rust", "red"]


## Pas des relevés et marge laissée sous la tôle (m).
const CELL := 0.03
const MARGIN := 0.03


## Enveloppe de l'avant de la caisse, relevée une fois par modèle sur ses surfaces fixes en cases de 3 cm :
## demi-largeur à (y, z) et avancée de la façade à (|x|, y).
class Shell:
	const NZ := 90
	const NX := 50
	var _oy := 0.0
	var _oz := 0.0
	var _ny := 1
	var _s := PackedFloat32Array()
	var _f := PackedFloat32Array()

	func _init(zb: float, y0: float, y1: float) -> void:
		_oy = y0 - 0.09
		_oz = zb - 0.12
		_ny = ceili((y1 - y0 + 0.18) / CELL) + 1
		_s.resize(_ny * NZ)
		_s.fill(-1.0)
		_f.resize(_ny * NX)
		_f.fill(-9.0)

	func _put(p: Vector3) -> void:
		var j := floori((p.y - _oy) / CELL)
		var i := floori((p.z - _oz) / CELL)
		if j < 0 or j >= _ny or i < 0:
			return
		var x := absf(p.x)
		if i < NZ and x > _s[j * NZ + i]:
			_s[j * NZ + i] = x
		var q := floori(x / CELL)
		if q < NX and p.z > _f[j * NX + q]:
			_f[j * NX + q] = p.z

	## Sommets et triangles d'un maillage (repère du véhicule) : les sommets d'abord, puis l'intérieur des grands triangles.
	func add(pos: PackedVector3Array, idx: PackedInt32Array) -> void:
		var yh := _oy + _ny * CELL
		for p in pos:
			if p.z >= _oz and p.y >= _oy and p.y < yh:
				_put(p)
		for t in range(0, idx.size() - 2, 3):
			var a := pos[idx[t]]
			var b := pos[idx[t + 1]]
			var c := pos[idx[t + 2]]
			if maxf(a.z, maxf(b.z, c.z)) < _oz or maxf(a.y, maxf(b.y, c.y)) < _oy or minf(a.y, minf(b.y, c.y)) > yh:
				continue
			var ab := a.distance_squared_to(b)
			var bc := b.distance_squared_to(c)
			var ca := c.distance_squared_to(a)
			var e2 := maxf(ab, maxf(bc, ca))
			if e2 <= CELL * CELL:
				continue
			# Origine en face du plus grand côté : un triangle étroit ne se parcourt que dans sa longueur.
			var o := c
			var u := a - c
			var v := b - c
			if e2 == bc:
				o = a
				u = b - a
				v = c - a
			elif e2 == ca:
				o = b
				u = c - b
				v = a - b
			var mu := clampi(ceili(u.length() / CELL), 1, 80)
			var mv := clampi(ceili(v.length() / CELL), 1, 80)
			for i in mu + 1:
				var p := o + u * (float(i) / mu)
				for j in mv * (mu - i) / mu + 1:
					_put(p + v * (float(j) / mv))

	## Cases sans tôle : passage de roue, entre deux tôles voisines ; devant la dernière tôle, on est dehors.
	## coque : relevé sur la coque seule ; au-delà de ses tôles, comme la case ou la rangée voisine.
	func close(coque := false) -> void:
		for j in _ny:
			var l := -1
			for i in NZ:
				var o := j * NZ + i
				if _s[o] < 0.0:
					continue
				for r in range(l + 1, i):
					_s[j * NZ + r] = _s[o] if l < 0 else lerpf(_s[j * NZ + l], _s[o], float(r - l) / float(i - l))
				l = i
			for r in range(l + 1, NZ):
				_s[j * NZ + r] = 0.0 if not coque else (-1.0 if l < 0 else _s[j * NZ + l])
		if coque:
			for o in [1, -1]:
				for q in range(1, _ny):
					var j := q if o > 0 else _ny - 1 - q
					if _s[j * NZ] < 0.0:
						for i in NZ:
							_s[j * NZ + i] = _s[(j - o) * NZ + i]

	## Demi-largeur sûre pour y de ya à yb et z de za à zz.
	func x(ya: float, yb: float, za: float, zz: float) -> float:
		var m := 9.0
		var i0 := maxi(0, clampi(floori((za - _oz) / CELL), 0, NZ - 1) - 1)
		var i1 := mini(NZ - 1, clampi(floori((zz - _oz) / CELL), 0, NZ - 1) + 1)
		for j in range(_j(ya, -1), _j(yb, 1) + 1):
			for i in range(i0, i1 + 1):
				m = minf(m, _s[j * NZ + i])
		m -= MARGIN
		while m > 0.0 and front(m, ya, yb) < zz:
			m -= CELL
		return maxf(0.0, m)

	## z sûr derrière la façade, à la distance ax du milieu, pour y de ya à yb (9 : rien devant).
	func front(ax: float, ya: float, yb: float) -> float:
		var m := 9.0
		var q := clampi(floori(ax / CELL), 0, NX - 1)
		for j in range(_j(ya, -1), _j(yb, 1) + 1):
			for i in range(maxi(0, q - 1), mini(NX - 1, q + 1) + 1):
				var z := _f[j * NX + i]
				if z > -9.0:
					m = minf(m, z)
		return m - MARGIN

	func _j(y: float, d: int) -> int:
		return clampi(clampi(floori((y - _oy) / CELL), 0, _ny - 1) + d, 0, _ny - 1)


static func src_mat(k: String) -> StandardMaterial3D:
	match k:
		"iron":
			return CarMats.iron()
		"alu":
			return CarMats.alu()
		"chrome":
			return CarMats.chrome()
		"rust":
			return CarMats.rust()
		"red":
			return CarMats.red()
	return CarMats.dark()


## z de l'avant du bloc (côté poulies) pour un moteur en long centré en ec, de longueur dz.
static func zq_front(ec: float, dz: float) -> float:
	return ec + dz * 0.5 + 0.06


static func _k(km: Dictionary, mat: String) -> KitMesh:
	if not km.has(mat):
		km[mat] = KitMesh.new()
	return km[mat]


## Pavé de taille size, centré en pos (repère e), tourné de rot.
static func _bx(km: Dictionary, e: Transform3D, mat: String, size: Vector3, pos: Vector3, rot := Basis()) -> void:
	_k(km, mat).box(size, e * Transform3D(rot, pos), Color.WHITE)


## Cylindre de a à b (repère e), de rayon r ; r2 : rayon en b (cône).
static func _tb(km: Dictionary, e: Transform3D, mat: String, a: Vector3, b: Vector3, r: float, seg := 8, r2 := -1.0) -> void:
	var d := e.basis * (b - a)
	_k(km, mat).cone(e * a, d, r, r if r2 < 0.0 else r2, d.length(), Color.WHITE, seg)


## Roue de secours couchée (web : engBayGeo) : pneu de rayon r, dessus à y, avant à zf, posée sur un support en tôle (plancher yf).
static func _spare(km: Dictionary, r: float, y: float, zf: float, yf: float) -> void:
	var w := r * 0.42
	var e := Transform3D(Basis(Vector3.RIGHT, 0.1), Vector3(0.0, y - w, zf - r))
	var up := func(h: float, x := 0.0, z := 0.0) -> Vector3: return Vector3(x, h, z)
	_tb(km, Transform3D.IDENTITY, "iron", Vector3(0.0, yf, zf - r), Vector3(0.0, y - w + 0.02, zf - r), r * 0.56, 12, r * 0.46)
	_tb(km, e, "dark", up.call(0.0), up.call(w * 0.2), r * 0.9, 20, r)
	_tb(km, e, "dark", up.call(w * 0.2), up.call(w * 0.8), r, 20)
	_tb(km, e, "dark", up.call(w * 0.8), up.call(w), r, 20, r * 0.88)
	_tb(km, e, "alu", up.call(w - 0.01), up.call(w + 0.008), r * 0.66, 20)                       # jante en tôle
	_tb(km, e, "alu", up.call(w), up.call(w + 0.035), r * 0.36, 16, r * 0.27)
	_tb(km, e, "dark", up.call(w + 0.03), up.call(w + 0.038), r * 0.12, 10)
	for i in 8:
		var a := TAU * i / 8.0
		_tb(km, e, "dark", up.call(w, cos(a) * r * 0.51, sin(a) * r * 0.51), up.call(w + 0.011, cos(a) * r * 0.51, sin(a) * r * 0.51), r * 0.075, 8)
	for i in 4:
		var a := TAU * (i + 0.5) / 4.0
		_tb(km, e, "chrome", up.call(w + 0.03, cos(a) * r * 0.2, sin(a) * r * 0.2), up.call(w + 0.046, cos(a) * r * 0.2, sin(a) * r * 0.2), 0.013, 6)


## Facette a, b, c, d (repère du véhicule) vue des deux côtés.
static func _qd(km: Dictionary, mat: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	var n := (b - a).cross(d - a).normalized()
	_k(km, mat)._quad(a, b, c, d, n, Color.WHITE)
	_k(km, mat)._quad(a, d, c, b, -n, Color.WHITE)


## Plancher du compartiment.
static func floor_y(m: Dictionary) -> float:
	return maxf(float(m.get("bot", 0.2)) + 0.05, 0.1)


## hb : boîte du capot, ou de la trappe arrière (repère du véhicule) ; m : métadonnées du modèle ; t : caractéristiques
## (cylindres, transmission...) ; rear : moteur arrière, sous une trappe verticale ; sh : enveloppe de l'avant (null si rear) ;
## fl : plancher d'une coque modelée (clé tient ; parois, plancher, cloison et tourelles sont dans le modèle), négatif sinon.
## Renvoie {"mesh": ArrayMesh, "mats": clés des matériaux surface par surface}.
static func build(hb: AABB, m: Dictionary, t: Dictionary, rear := false, sh: Shell = null, fl := -1.0) -> Dictionary:
	var km := {}
	# Le compartiment arrière se construit comme un compartiment avant (z vers la trappe), puis tourne d'un demi-tour.
	var e0 := Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO) if rear else Transform3D()
	var hw := hb.size.x * 0.5 - 0.02             # demi-largeur de l'ouverture
	var zb := hb.position.z                      # charnière, côté pare-brise (cloison côté habitacle pour un moteur arrière)
	var zf := hb.end.z                           # bord avant (face arrière pour un moteur arrière)
	var ytop := hb.position.y - 0.04             # sous le capot
	if rear:
		zf = -hb.position.z - 0.02
		zb = zf - 1.5
		ytop = hb.end.y - 0.08
	var yfl := floor_y(m) if fl < 0.0 else fl
	var cyl := int(t.get("cyl", 6))
	var v8 := cyl >= 8
	var diesel := bool(t.get("diesel", false))
	var trans := String(t.get("drive", "rwd")) == "fwd" or bool(t.get("tv", false))
	var S := clampf(hw / 0.72, 0.9, 1.3)         # échelle latérale (camions larges)
	# Longueur du bloc (axe du vilebrequin) ; transversal, l'encombrement en profondeur est sa largeur.
	var L := (0.62 if v8 else (0.5 if cyl <= 4 else 0.76)) * (0.9 + 0.1 * S)
	var dz := (0.5 * S + 0.1) if trans else L
	# Radiateur contre la calandre, moteur juste derrière son ventilateur.
	var zr := zf - 0.05
	var rw := minf(hw * 0.84, 0.4 * S)
	var rb := yfl + 0.05
	var rt := ytop - 0.04
	# Demi-largeur utile : l'ouverture du capot, sans sortir de la caisse.
	var xs := func(ya: float, y2: float, za: float, zz: float) -> float:
		return minf(hw - 0.012, sh.x(ya, y2, za, zz)) if sh else hw - 0.012
	if sh:
		# Radiateur derrière la façade : reculé si elle l'est, relevé si le bas du bouclier s'arrête avant lui.
		var fr := func(y: float) -> float:
			var v := 9.0
			var x := 0.0
			while x <= rw:
				v = minf(v, sh.front(x, y, y))
				x += CELL
			return v - 0.045
		var ym := rb + (rt - rb) * 0.3
		var y := ym
		while y <= rt:
			zr = minf(zr, fr.call(y))
			y += CELL
		zr = maxf(zr, zf - 0.35)
		while rb < ym and float(fr.call(rb)) < zr:
			rb += CELL
		rw = maxf(0.2, minf(rw, float(xs.call(rb, rt, zr - 0.08, zr)) - 0.02))
	var avail := (zr - 0.16) - (zb + 0.1)
	if dz > avail:
		var fit := maxf(0.6, avail / dz)
		L *= fit
		dz *= fit
	var ec := zr - 0.16 - dz * 0.5
	var yb := yfl + 0.18 if rear else maxf(yfl + 0.03, ytop - 0.62)   # derrière, la trappe est haute : le moteur repose bas
	# Le moteur s'écrase en hauteur pour tenir sous un capot bas (il ne doit pas percer la tôle quand le capot retombe).
	var ky := clampf((ytop - 0.02 - yb) / (0.62 if v8 else 0.72), 0.62, 1.0)
	var kb := Basis.from_scale(Vector3(1.0, ky, 1.0))
	var el := Transform3D(Basis(Vector3.UP, PI * 0.5) * kb, Vector3(0.0, yb, ec)) if trans else Transform3D(kb, Vector3(0.0, yb, ec))
	var e := e0 * el

	# ---- Bloc moteur
	_bx(km, e, "iron", Vector3(0.34 * S, 0.1, L * 0.8), Vector3(0.0, 0.05, -0.02))                       # carter
	if v8:
		_bx(km, e, "iron", Vector3(0.44 * S, 0.27, L), Vector3(0.0, 0.23, 0.0))                          # bloc en V
		for s in [-1.0, 1.0]:
			var rot := Basis(Vector3.BACK, -s * 0.38)
			_bx(km, e, "alu", Vector3(0.15 * S, 0.12, L * 0.92), Vector3(s * 0.2 * S, 0.37, 0.0), rot)    # culasse
			_bx(km, e, "red", Vector3(0.11 * S, 0.055, L * 0.78), Vector3(s * 0.235 * S, 0.455, 0.0), rot)   # cache-culbuteurs
			_bx(km, e, "rust", Vector3(0.06, 0.12, L * 0.74), Vector3(s * 0.31 * S, 0.22, 0.0))           # collecteur d'échappement
			_tb(km, e, "rust", Vector3(s * 0.31 * S, 0.17, -L * 0.34), Vector3(s * 0.26 * S, 0.0, -L * 0.62), 0.035, 6)
		_bx(km, e, "alu", Vector3(0.2 * S, 0.09, L * 0.55), Vector3(0.0, 0.43, -0.02))                    # admission
		_tb(km, e, "chrome", Vector3(0.0, 0.475, 0.02), Vector3(0.0, 0.55, 0.02), 0.15 * S, 12)           # filtre à air
		_tb(km, e, "dark", Vector3(0.0, 0.505, 0.02), Vector3(0.0, 0.525, 0.02), 0.155 * S, 12)
	else:
		_bx(km, e, "iron", Vector3(0.32 * S, 0.27, L), Vector3(0.0, 0.23, 0.0))                          # bloc
		_bx(km, e, "alu", Vector3(0.27 * S, 0.1, L * 0.96), Vector3(0.0, 0.41, 0.0))                     # culasse
		_bx(km, e, "alu" if diesel else "red", Vector3(0.21 * S, 0.06, L * 0.8), Vector3(0.0, 0.49, 0.0))   # cache-culbuteurs
		_bx(km, e, "alu", Vector3(0.07, 0.09, L * 0.8), Vector3(-0.2 * S, 0.42, 0.0))                    # collecteur d'admission
		for i in cyl:
			var z := (float(i) + 0.5) / float(cyl) * L * 0.8 - L * 0.4
			_tb(km, e, "alu", Vector3(-0.19 * S, 0.42, z), Vector3(-0.12 * S, 0.44, z), 0.022, 6)
		_bx(km, e, "rust", Vector3(0.06, 0.1, L * 0.8), Vector3(0.2 * S, 0.42, 0.0))                     # collecteur d'échappement
		_tb(km, e, "rust", Vector3(0.2 * S, 0.37, -L * 0.4), Vector3(0.2 * S, 0.0, -L * 0.62), 0.04, 6)
		_tb(km, e, "dark", Vector3(-0.22 * S, 0.57, -0.12), Vector3(-0.22 * S, 0.57, 0.16), 0.09, 10)    # boîtier de filtre à air
		_tb(km, e, "chrome", Vector3(-0.22 * S, 0.57, 0.14), Vector3(-0.22 * S, 0.57, 0.17), 0.093, 10)
		_tb(km, e, "dark", Vector3(-0.22 * S, 0.53, 0.0), Vector3(-0.2 * S, 0.45, 0.0), 0.04, 6)
		if diesel:
			_tb(km, e, "alu", Vector3(0.25 * S, 0.32, -L * 0.2), Vector3(0.25 * S, 0.32, -L * 0.2 + 0.16), 0.075, 10)   # turbo
			_tb(km, e, "dark", Vector3(0.25 * S, 0.32, -L * 0.2 + 0.16), Vector3(0.1 * S, 0.5, -L * 0.1), 0.035, 6)
			_tb(km, e, "red", Vector3(0.2 * S, 0.28, L * 0.15), Vector3(0.2 * S, 0.47, L * 0.15), 0.05, 8)           # filtre à gasoil
	# Poulies, alternateur et courroie à l'avant du bloc.
	var zq := L * 0.5
	_tb(km, e, "alu", Vector3(0.0, 0.2, zq), Vector3(0.0, 0.2, zq + 0.05), 0.075, 10)
	_tb(km, e, "alu", Vector3(-0.12 * S, 0.34, zq - 0.03), Vector3(-0.12 * S, 0.34, zq + 0.04), 0.05, 8)
	_tb(km, e, "iron", Vector3(0.14 * S, 0.34, zq - 0.14), Vector3(0.14 * S, 0.34, zq + 0.04), 0.055, 8)
	_tb(km, e, "dark", Vector3(0.0, 0.2, zq + 0.045), Vector3(0.14 * S, 0.34, zq + 0.045), 0.009, 5)
	_tb(km, e, "dark", Vector3(0.14 * S, 0.34, zq + 0.045), Vector3(-0.12 * S, 0.34, zq + 0.045), 0.009, 5)
	_tb(km, e, "dark", Vector3(-0.12 * S, 0.34, zq + 0.045), Vector3(0.0, 0.2, zq + 0.045), 0.009, 5)
	# Cloche de boîte et arbre vers la cloison. core : bloc rigide (moteur et boîte, sans l'arbre), voir CarDamage._setup_core.
	var core: Array = []
	if not trans:
		var zk := ec - L * 0.5
		_tb(km, e0, "iron", Vector3(0.0, yb + 0.22 * ky, zk), Vector3(0.0, yb + 0.22 * ky, zk - 0.1), 0.17 * ky, 10)
		core = _core_box(km, e0 * Vector3(0.0, 0.0, zb + 0.04))
		_tb(km, e0, "iron", Vector3(0.0, yb + 0.22 * ky, zk - 0.1), Vector3(0.0, yb + 0.22 * ky, zb + 0.04), 0.12 * ky, 10)
	else:
		_bx(km, e0, "iron", Vector3(0.3, 0.3 * ky, 0.3), Vector3(-(L * 0.5 + 0.14), yb + 0.22 * ky, ec))         # boîte transversale
		core = _core_box(km, e0 * Vector3(0.0, 0.0, zb + 0.04))

	# Moteur derrière les sièges : rien de ce bloc à l'avant, la roue de secours prend sa place.
	var eng_a = m.get("eng")
	var trunk: bool = not rear and eng_a != null and float(eng_a[2]) < 0.0
	if trunk:
		km.clear()
		core = []
		var rs: float = float(t["wr"]) * 0.92
		_spare(km, rs, maxf(ytop - 0.27, yfl + 0.03 + rs * 0.42), zr - 0.12, yfl)

	# ---- Radiateur, ventilateur, durites
	var rh := maxf(0.2, rt - rb)
	var fy := (rt + rb) * 0.5
	if not rear:
		_bx(km, e0, "dark", Vector3(rw * 2.0, rh, 0.06), Vector3(0.0, fy, zr))                           # noyau
		_bx(km, e0, "alu", Vector3(rw * 2.0, 0.07, 0.09), Vector3(0.0, rt - 0.035, zr))                  # bac supérieur
		_bx(km, e0, "alu", Vector3(rw * 2.0, 0.06, 0.09), Vector3(0.0, rb + 0.03, zr))                   # bac inférieur
		for i in 4:
			_bx(km, e0, "chrome", Vector3(rw * 1.8, 0.012, 0.01), Vector3(0.0, rb + 0.1 + (rh - 0.2) * (float(i) + 0.5) / 4.0, zr + 0.033))
		_bx(km, e0, "dark", Vector3(rw * 1.9, rh * 0.92, 0.04), Vector3(0.0, fy, zr - 0.06))             # carénage du ventilateur
	else:
		# Moteur arrière : le radiateur est contre la paroi de gauche, le ventilateur reste devant la poulie.
		_bx(km, e0, "dark", Vector3(0.07, rh * 0.8, 0.8), Vector3(-(hw - 0.06), fy, ec))
		_bx(km, e0, "alu", Vector3(0.09, 0.07, 0.84), Vector3(-(hw - 0.06), fy + rh * 0.4 - 0.035, ec))
		_bx(km, e0, "alu", Vector3(0.09, 0.07, 0.84), Vector3(-(hw - 0.06), fy - rh * 0.4 + 0.035, ec))
	var fz := zr - 0.088 if not rear else zq_front(ec, dz) + 0.08
	for i in 3:
		_bx(km, e0, "alu", Vector3(rh * 0.78 if not rear else 0.5, 0.045, 0.012), Vector3(0.0, fy if not rear else yb + 0.3, fz - 0.003 * float(i)), Basis(Vector3.BACK, 0.3 + float(i) * PI / 3.0))
	_tb(km, e0, "iron", Vector3(0.0, fy if not rear else yb + 0.3, fz - 0.012), Vector3(0.0, fy if not rear else yb + 0.3, fz + 0.012), 0.045, 8)
	var hose_a := el * Vector3(0.1 * S, 0.4, zq - 0.03)
	var hose_b := el * Vector3(-0.08 * S, 0.22, zq)
	var ha_y := rt - 0.1
	if trunk:      # les durites filent vers l'arrière au ras du plancher, sous la roue de secours
		ha_y = yfl + 0.035
		hose_a = Vector3(0.2 * S, ha_y, zb + 0.04)
		hose_b = Vector3(-0.2 * S, ha_y, zb + 0.04)
	if not rear:
		_tb(km, e0, "dark", Vector3(0.2 * S, ha_y, zr - 0.07), hose_a, 0.03, 6)                     # durite supérieure
		_tb(km, e0, "dark", Vector3(-0.2 * S, ha_y if trunk else rb + 0.1, zr - 0.07), hose_b, 0.03, 6)                    # durite inférieure
	else:
		_tb(km, e0, "dark", Vector3(-(hw - 0.1), fy + rh * 0.3, ec + 0.2), hose_a, 0.03, 6)
		_tb(km, e0, "dark", Vector3(-(hw - 0.1), fy - rh * 0.3, ec - 0.2), hose_b, 0.03, 6)

	# ---- Batterie, tourelles, cloison, parois (plus clairs derrière, à l'ombre de la caisse)
	var wl := "iron" if rear else "dark"
	var by := ytop - 0.3
	var bxp := hw - 0.2 * S
	if not rear:
		bxp = -minf(bxp, float(xs.call(by, by + 0.25, zr - 0.31, zr - 0.09)) - 0.16)
	var wsp := maxf(0.3, (hw if rear else float(xs.call(by, by + 0.03, zr - 0.31, zr - 0.09))) - absf(bxp) + 0.15)   # le support de batterie va jusqu'à la paroi
	_bx(km, e0, "iron", Vector3(wsp, 0.025, 0.22), Vector3(signf(bxp) * (absf(bxp) - 0.15 + wsp * 0.5), by, zr - 0.2))
	_bx(km, e0, "dark", Vector3(0.26, 0.2, 0.16), Vector3(bxp, by + 0.1125, zr - 0.2))
	_tb(km, e0, "chrome", Vector3(bxp - 0.08, by + 0.2125, zr - 0.2), Vector3(bxp - 0.08, by + 0.2425, zr - 0.2), 0.018, 6)
	_tb(km, e0, "red", Vector3(bxp + 0.08, by + 0.2125, zr - 0.2), Vector3(bxp + 0.08, by + 0.2425, zr - 0.2), 0.018, 6)
	if rear:
		for s in [-1.0, 1.0]:
			for i in 4:      # paroi en quatre tronçons : elle suit les bosses comme ce qui s'y appuie
				_bx(km, e0, wl, Vector3(0.025, ytop - yfl, (zf - zb - 0.02) * 0.25), Vector3(s * (hw - 0.012), (ytop + yfl) * 0.5, (zb + zf) * 0.5 + (zf - zb - 0.02) * (float(i) - 1.5) * 0.25))
		_bx(km, e0, wl, Vector3(hw * 2.0, 0.02, zf - zb - 0.04), Vector3(0.0, yfl, (zb + zf) * 0.5))      # plancher
	elif fl < 0.0:
		var xt: float = float(xs.call(yfl + 0.12, ytop - 0.1, ec - 0.1, ec + 0.1)) - 0.088
		for s in [-1.0, 1.0]:
			_tb(km, e0, "iron", Vector3(s * xt, yfl + 0.04, ec), Vector3(s * xt, ytop - 0.1, ec), 0.1, 8)   # tourelle d'amortisseur
		_walls(km, sh, xs, yfl, ytop, zb, zf)
	if fl < 0.0:
		var xf: float = float(xs.call(yfl + 0.1, ytop, zb, zb + 0.04)) + 0.012
		_bx(km, e0, wl, Vector3(xf * 2.0, ytop - yfl + 0.05, 0.03), Vector3(0.0, (ytop + yfl) * 0.5 + 0.02, zb + 0.025))   # cloison pare-feu
	if not rear:
		_tb(km, e0, "iron", Vector3(-0.22 * S, ytop - 0.2, zb + 0.04), Vector3(-0.22 * S, ytop - 0.2, zb + 0.17), 0.09, 8)      # servofrein
		_tb(km, e0, "dark", Vector3(-0.22 * S, ytop - 0.2, zb + 0.17), Vector3(-0.22 * S, ytop - 0.2, zb + 0.28), 0.035, 6)

	var mesh := ArrayMesh.new()
	var mats: Array[String] = []
	for k: String in MATS:
		if not km.has(k):
			continue
		var kit: KitMesh = km[k]
		kit.st.index()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, kit.st.commit_to_arrays())
		mats.append(k)
	return {"mesh": mesh, "mats": mats, "core": core}


## Boîte de tout ce qui est déjà dans km : [coin bas, coin haut, z de la cloison].
static func _core_box(km: Dictionary, wall: Vector3) -> Array:
	var lo := Vector3.INF
	var hi := -Vector3.INF
	for k: String in km:
		for v: Vector3 in (km[k] as KitMesh).st.commit_to_arrays()[Mesh.ARRAY_VERTEX]:
			lo = lo.min(v)
			hi = hi.max(v)
	return [lo, hi, wall.z]


## Parois et plancher à l'avant : anneaux tous les 15 cm, chacun à la largeur de la caisse à cet endroit (xs) ;
## ils s'arrêtent où le nez se referme, et le plancher remonte quand le bas du bouclier le découvrirait.
static func _walls(km: Dictionary, sh: Shell, xs: Callable, yfl: float, ytop: float, zb: float, zf: float) -> void:
	var n := maxi(2, ceili((zf - zb - 0.02) / 0.15))
	var dw := (zf - zb - 0.02) / n
	var ym := (yfl + ytop) * 0.5
	var r: Array[Vector3] = []
	for i in n + 1:
		var z := zb + 0.01 + dw * i
		var xm: float = xs.call(ym, ytop, z, z)
		var y0 := yfl
		while y0 < ym:
			var x: float = xs.call(y0, y0, z, z)
			var out := x < xm * 0.7
			var q := 0.0
			while not out and sh and q < x:
				out = sh.front(q, y0, y0) < z
				q += CELL
			if not out:
				break
			y0 += CELL
		var h3 := (ytop - y0) / 3.0
		var c: Array[Vector3] = []
		for k in 4:
			var y := y0 + h3 * k
			var x: float = xs.call(maxf(y0, y - h3 * 0.5), minf(ytop, y + h3 * 0.5), z - dw * 0.5, z + dw * 0.5)
			if x < 0.2:
				return
			c.append(Vector3(x, y, z))
		if not r.is_empty():
			var fl := Vector3(-1.0, 1.0, 1.0)
			for k in 3:
				_qd(km, "dark", r[k], c[k], c[k + 1], r[k + 1])
				_qd(km, "dark", r[k] * fl, c[k] * fl, c[k + 1] * fl, r[k + 1] * fl)
			_qd(km, "dark", r[0] * fl, r[0], c[0], c[0] * fl)
		r = c
