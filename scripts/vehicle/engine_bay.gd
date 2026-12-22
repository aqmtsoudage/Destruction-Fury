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

## Matériaux, dans l'ordre des surfaces.
const MATS := ["iron", "alu", "dark", "chrome", "rust", "red"]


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


## Cylindre de a à b (repère e), de rayon r.
static func _tb(km: Dictionary, e: Transform3D, mat: String, a: Vector3, b: Vector3, r: float, seg := 8) -> void:
	var d := e.basis * (b - a)
	_k(km, mat).cone(e * a, d, r, r, d.length(), Color.WHITE, seg)


## hb : boîte du capot, ou de la trappe arrière (repère du véhicule) ; m : métadonnées du modèle ; t : caractéristiques
## (cylindres, transmission...) ; rear : moteur arrière, sous une trappe verticale.
## Renvoie {"mesh": ArrayMesh, "mats": clés des matériaux surface par surface}.
static func build(hb: AABB, m: Dictionary, t: Dictionary, rear := false) -> Dictionary:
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
	var yfl := maxf(float(m.get("bot", 0.2)) + 0.05, 0.1)   # plancher du compartiment
	var cyl := int(t.get("cyl", 6))
	var v8 := cyl >= 8
	var diesel := bool(t.get("diesel", false))
	var trans := String(t.get("drive", "rwd")) == "fwd"
	var S := clampf(hw / 0.72, 0.9, 1.3)         # échelle latérale (camions larges)
	# Longueur du bloc (axe du vilebrequin) ; transversal, l'encombrement en profondeur est sa largeur.
	var L := (0.62 if v8 else (0.5 if cyl <= 4 else 0.76)) * (0.9 + 0.1 * S)
	var dz := (0.5 * S + 0.1) if trans else L
	# Radiateur contre la calandre, moteur juste derrière son ventilateur.
	var zr := zf - 0.05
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
	# Cloche de boîte et arbre vers la cloison.
	if not trans:
		var zk := ec - L * 0.5
		_tb(km, e0, "iron", Vector3(0.0, yb + 0.22 * ky, zk), Vector3(0.0, yb + 0.22 * ky, zk - 0.1), 0.17 * ky, 10)
		_tb(km, e0, "iron", Vector3(0.0, yb + 0.22 * ky, zk - 0.1), Vector3(0.0, yb + 0.22 * ky, zb + 0.04), 0.12 * ky, 10)
	else:
		_bx(km, e0, "iron", Vector3(0.3, 0.3 * ky, 0.3), Vector3(-(L * 0.5 + 0.14), yb + 0.22 * ky, ec))         # boîte transversale

	# ---- Radiateur, ventilateur, durites
	var rw := minf(hw * 0.84, 0.4 * S)
	var rb := yfl + 0.05
	var rt := ytop - 0.04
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
	if not rear:
		_tb(km, e0, "dark", Vector3(0.2 * S, rt - 0.1, zr - 0.07), hose_a, 0.03, 6)                     # durite supérieure
		_tb(km, e0, "dark", Vector3(-0.2 * S, rb + 0.1, zr - 0.07), hose_b, 0.03, 6)                    # durite inférieure
	else:
		_tb(km, e0, "dark", Vector3(-(hw - 0.1), fy + rh * 0.3, ec + 0.2), hose_a, 0.03, 6)
		_tb(km, e0, "dark", Vector3(-(hw - 0.1), fy - rh * 0.3, ec - 0.2), hose_b, 0.03, 6)

	# ---- Batterie, tourelles, cloison, parois (plus clairs derrière, à l'ombre de la caisse)
	var wl := "iron" if rear else "dark"
	var bxp := (hw - 0.2 * S) if rear else -(hw - 0.2 * S)
	var by := ytop - 0.3
	var wsp := maxf(0.3, hw - absf(bxp) + 0.15)   # le support de batterie va jusqu'à la paroi
	_bx(km, e0, "iron", Vector3(wsp, 0.025, 0.22), Vector3(signf(bxp) * (absf(bxp) - 0.15 + wsp * 0.5), by, zr - 0.2))
	_bx(km, e0, "dark", Vector3(0.26, 0.2, 0.16), Vector3(bxp, by + 0.1125, zr - 0.2))
	_tb(km, e0, "chrome", Vector3(bxp - 0.08, by + 0.2125, zr - 0.2), Vector3(bxp - 0.08, by + 0.2425, zr - 0.2), 0.018, 6)
	_tb(km, e0, "red", Vector3(bxp + 0.08, by + 0.2125, zr - 0.2), Vector3(bxp + 0.08, by + 0.2425, zr - 0.2), 0.018, 6)
	for s in [-1.0, 1.0]:
		if not rear:
			_tb(km, e0, "iron", Vector3(s * (hw - 0.1), yfl + 0.04, ec), Vector3(s * (hw - 0.1), ytop - 0.1, ec), 0.1, 8)   # tourelle d'amortisseur
		for i in 4:      # paroi en quatre tronçons : elle suit les bosses comme ce qui s'y appuie
			_bx(km, e0, wl, Vector3(0.025, ytop - yfl, (zf - zb - 0.02) * 0.25), Vector3(s * (hw - 0.012), (ytop + yfl) * 0.5, (zb + zf) * 0.5 + (zf - zb - 0.02) * (float(i) - 1.5) * 0.25))
	_bx(km, e0, wl, Vector3(hw * 2.0, ytop - yfl + 0.05, 0.03), Vector3(0.0, (ytop + yfl) * 0.5 + 0.02, zb + 0.025))   # cloison pare-feu
	if not rear:
		_tb(km, e0, "iron", Vector3(-0.22 * S, ytop - 0.2, zb + 0.04), Vector3(-0.22 * S, ytop - 0.2, zb + 0.17), 0.09, 8)      # servofrein
		_tb(km, e0, "dark", Vector3(-0.22 * S, ytop - 0.2, zb + 0.17), Vector3(-0.22 * S, ytop - 0.2, zb + 0.28), 0.035, 6)
	_bx(km, e0, wl, Vector3(hw * 2.0, 0.02, zf - zb - 0.04), Vector3(0.0, yfl, (zb + zf) * 0.5))      # plancher

	var mesh := ArrayMesh.new()
	var mats: Array[String] = []
	for k: String in MATS:
		if not km.has(k):
			continue
		var kit: KitMesh = km[k]
		kit.st.index()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, kit.st.commit_to_arrays())
		mats.append(k)
	return {"mesh": mesh, "mats": mats}
