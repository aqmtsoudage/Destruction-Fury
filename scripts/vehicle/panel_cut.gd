class_name PanelCut
extends RefCounted
## Coupe nette de la tôle au bord des ouvrants (web : cutPan), une fois par modèle.
##
## Un panneau pris triangle par triangle a un bord en dents de scie, comme le trou qu'il laisse. Ici les
## triangles à cheval sur une limite (z, y, x, puis sens de la tôle) sont coupés dessus ; leurs voisins le
## sont au même point, pour qu'aucune fente ne s'ouvre. La forme de la caisse ne change pas.

## Marge (m) en x, au-delà de laquelle une tôle tournée vers l'extérieur peut être à un ouvrant de côté : part de la largeur.
const INNER := 0.25
const EPS := 0.004          # un sommet à moins de 4 mm d'une limite est dessus
const EPS_N := 0.02         # même règle pour le sens de la tôle

var pos: PackedVector3Array
var nrm: PackedVector3Array
var col: PackedColorArray
var tri: PackedInt32Array   # trois sommets par triangle
var zone := PackedInt32Array()     # zones (bits) de chaque triangle
var pan := PackedInt32Array()      # ouvrants (bits) dont le triangle fait partie
var _cid := PackedInt32Array()     # premier sommet à la même position (-1 : pas encore cherché)
var _at := {}
var _near := PackedInt32Array()    # ouvrants (bits) proches de chaque sommet
var _list: Array[PackedInt32Array] = []
var _on := PackedByteArray()       # état du triangle pour l'ouvrant en cours : 0 dehors, 1 dedans, 2 plus vers le milieu
var _cand := PackedInt32Array()    # triangles autour de l'ouvrant en cours
var _mid := {}                     # arête coupée -> [t, sommet]
var _new := {}                     # arête (sommets du triangle) -> sommet créé
var _hit := {}                     # sommets d'arêtes coupées


func _init(p: PackedVector3Array, n: PackedVector3Array, c: PackedColorArray, i: PackedInt32Array) -> void:
	pos = p
	nrm = n
	col = c
	tri = i
	var nt := tri.size() / 3
	zone.resize(nt)
	pan.resize(nt)
	_on.resize(nt)
	_cid.resize(pos.size())
	_cid.fill(-1)


## defs : ouvrants [{s, z0, z1, y0, y1, x0 ou hx (et hp : contour par hauteur), ax, nt, pl, fst, xl, re}] (pl : demi-plans d'un
## contour convexe, facultatif ; fst : sans la tôle des ouvrants précédents ; xl : bord intérieur d'un ouvrant de côté vu de dessus
## [z, |x|, ...] ; re : bord arrière creux d'un capot [[z, |x|], ...], du milieu au coin) ; W : largeur ; edge : plus longue arête du maillage.
func run(defs: Array[Dictionary], W: float, edge: float) -> void:
	if defs.is_empty():
		return
	_near = _near_of(defs, W, edge + 0.01)
	# Triangles à regarder par ouvrant : deux sommets proches suffisent (le voisin d'un triangle coupé partage une arête avec lui).
	_list.clear()
	for p in defs.size():
		_list.append(PackedInt32Array())
	for t in tri.size() / 3:
		var a := _near[tri[t * 3]]
		var b := _near[tri[t * 3 + 1]]
		var c := _near[tri[t * 3 + 2]]
		var m := (a & b) | (b & c) | (a & c)
		if m != 0:
			for p in defs.size():
				if (m >> p) & 1:
					_list[p].append(t)
	for p in defs.size():
		_one(defs[p], p, W)


## Ouvrants (bits) dont chaque sommet est à moins de mg : seuls ces triangles sont regardés.
func _near_of(defs: Array[Dictionary], W: float, mg: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(pos.size())
	var n := defs.size()
	var box: Array[AABB] = []
	var all := AABB()
	for p in n:
		var d := defs[p]
		var s: float = d["s"]
		var xm: float = maxf(d["hx"][0], d["hx"][1]) + mg if s == 0.0 else 0.0
		var x0 := -xm if s == 0.0 else (W * INNER - mg if s > 0.0 else -50.0)
		var x1 := xm if s == 0.0 else (50.0 if s > 0.0 else mg - W * INNER)
		var b := AABB(Vector3(x0, d["y0"] - mg, d["z0"] - mg), Vector3(x1 - x0, d["y1"] - d["y0"] + 2.0 * mg, d["z1"] - d["z0"] + 2.0 * mg))
		box.append(b)
		all = b if p == 0 else all.merge(b)
	for i in pos.size():
		var v := pos[i]
		if not all.has_point(v):
			continue
		var m := 0
		for p in n:
			if box[p].has_point(v):
				m |= 1 << p
		out[i] = m
	return out


func _one(d: Dictionary, p: int, W: float) -> void:
	var bit := 1 << p
	var z0: float = d["z0"]
	var z1: float = d["z1"]
	var y0: float = d["y0"]
	var y1: float = d["y1"]
	var s: float = d["s"]
	var hm := 0.0 if s != 0.0 else maxf(d["hx"][0], d["hx"][1])
	_cand = _list[p]
	var n0 := tri.size() / 3
	for t in _cand:
		var pa := pos[tri[t * 3]]
		var pb := pos[tri[t * 3 + 1]]
		var pc := pos[tri[t * 3 + 2]]
		var lo := pa.min(pb).min(pc)
		var hi := pa.max(pb).max(pc)
		var x := maxf(lo.x * s, hi.x * s) - W * INNER if s != 0.0 else hm - maxf(lo.x, -hi.x)
		_on[t] = 1 if (hi.z > z0 and lo.z < z1 and hi.y > y0 and lo.y < y1 and x > 0.0) else 0
	if d.has("pl"):
		# Ouvrant tracé sur ses joints (u4 : coulissante, battants) : chaque côté du contour, puis le sens de la tôle.
		for h: Vector4 in d["pl"]:
			_step(Vector3(h.x, h.y, h.z), h.w, false, 0.002, 0)
		if s != 0.0:
			_step(Vector3(s, 0.0, 0.0), -float(d["x0"]), false, EPS, 0)
		else:
			_step(Vector3(0.0, 0.0, -1.0), z1, false, EPS, 0)
		var xl: Array = d.get("xl", [])
		for i in range(3, xl.size(), 2):
			var k: float = (float(xl[i]) - float(xl[i - 2])) / (float(xl[i - 1]) - float(xl[i - 3]))
			_step(Vector3(s, 0.0, -k), k * float(xl[i - 3]) - float(xl[i - 2]), false, 0.002, 0)
		if d.get("fst", false):      # porte, aile sur leurs vrais joints : la tôle déjà prise par un ouvrant (capot, porte) lui reste
			for t in _cand:
				if zone[t] != 0:
					_on[t] = 0
		# Les chants du panneau (creux de poignée, de plaque) sont dans sa zone : ils partent avec lui.
		for t in _cand:
			if _on[t] == 1:
				zone[t] |= bit
		_step(d["ax"], -float(d["nt"]), true, EPS_N, 0)
		for t in _cand:
			if _on[t] == 1:
				pan[t] |= bit
		_pass_on(n0, p)
		return
	_step(Vector3(0.0, 0.0, 1.0), -z0, false, EPS, 0)
	_step(Vector3(0.0, 0.0, -1.0), z1, false, EPS, 0)
	_step(Vector3(0.0, 1.0, 0.0), -y0, false, EPS, 0)
	if y1 < 90.0:
		_step(Vector3(0.0, -1.0, 0.0), y1, false, EPS, 0)
	if s != 0.0:
		_step(Vector3(s, 0.0, 0.0), -float(d["x0"]), false, EPS, 2)
	elif d.has("hp"):
		# Contour convexe [hauteur, demi-largeur] de bas en haut (hz : [z, demi-largeur] de l'arrière vers l'avant) : une coupe droite par segment et par côté.
		var hp: Array = d["hp"]
		for i in range(1, hp.size()):
			var a: float = hp[i - 1][0]
			var w: float = hp[i - 1][1]
			var k: float = (float(hp[i][1]) - w) / (float(hp[i][0]) - a)
			var v := Vector3(0.0, 0.0, k) if d.has("hz") else Vector3(0.0, k, 0.0)
			_step(v + Vector3.LEFT, w - k * a, false, EPS, 0)
			_step(v + Vector3.RIGHT, w - k * a, false, EPS, 0)
	else:
		var h0: float = d["hx"][0]
		var k: float = (float(d["hx"][1]) - h0) / (z1 - z0)
		_step(Vector3(-1.0, 0.0, k), h0 - k * z0, false, EPS, 0)
		_step(Vector3(1.0, 0.0, k), h0 - k * z0, false, EPS, 0)
	var re: Array = d.get("re", [])
	if not re.is_empty():
		# Bord creux : ce qui passe devant un de ses segments est à l'ouvrant (3), le reste non.
		for sd: float in [1.0, -1.0]:
			for i in range(1, re.size()):
				var k: float = (float(re[i][0]) - float(re[i - 1][0])) / (float(re[i][1]) - float(re[i - 1][1]))
				_step(Vector3(k * sd, 0.0, -1.0), float(re[i - 1][0]) - k * float(re[i - 1][1]), false, 0.002, 3, 1, sd)
		for t in _cand:
			if _on[t] != 0:
				_on[t] = 1 if _on[t] == 3 else 0
	for t in _cand:
		if _on[t] == 1:
			zone[t] |= bit
	# Plus vers le milieu (nez de l'aile, cabine étroite) : à l'ouvrant seulement si sa tôle regarde dehors.
	_step(d["ax"], -float(d["nt"]), true, EPS_N, 0)
	for t in _cand:
		if _on[t] == 1 or (_on[t] == 2 and (pos[tri[t * 3]].x + pos[tri[t * 3 + 1]].x + pos[tri[t * 3 + 2]].x) * s > W * INNER * 3.0):
			pan[t] |= bit
			zone[t] |= bit
	_pass_on(n0, p)


## Triangles nés de la coupe de l'ouvrant p (à partir de n0) : à regarder aussi par les ouvrants suivants.
func _pass_on(n0: int, p: int) -> void:
	for t in range(n0, tri.size() / 3):
		var m := _near[tri[t * 3]] | _near[tri[t * 3 + 1]] | _near[tri[t * 3 + 2]]
		for q in range(p + 1, _list.size()):
			if (m >> q) & 1:
				_list[q].append(t)


## Coupe les triangles pris par le plan k·v + d = 0 (v : position, ou normale) ; ceux du côté négatif passent à l'état off.
## only : seulement les triangles dans cet état (0 : tous) ; sd : seulement ceux de ce côté de la voiture (0 : les deux).
func _step(k: Vector3, d: float, by_n: bool, e: float, off: int, only := 0, sd := 0.0) -> void:
	_mid.clear()
	_new.clear()
	_hit.clear()
	for i in _cand.size():
		var t := _cand[i]
		var st := _on[t]
		if st == 0 or (only != 0 and st != only):
			continue
		var a := tri[t * 3]
		var b := tri[t * 3 + 1]
		var c := tri[t * 3 + 2]
		if sd != 0.0 and (pos[a].x + pos[b].x + pos[c].x) * sd < 0.0:
			continue
		var x := k.dot(nrm[a] if by_n else pos[a]) + d
		var y := k.dot(nrm[b] if by_n else pos[b]) + d
		var z := k.dot(nrm[c] if by_n else pos[c]) + d
		if x > e and y > e and z > e:
			continue
		if absf(x) < e:
			x = 0.0
		if absf(y) < e:
			y = 0.0
		if absf(z) < e:
			z = 0.0
		if x >= 0.0 and y >= 0.0 and z >= 0.0:
			if x == 0.0 and y == 0.0 and z == 0.0:
				_on[t] = off
			continue
		if x <= 0.0 and y <= 0.0 and z <= 0.0:
			_on[t] = off
			continue
		if x == 0.0 or y == 0.0 or z == 0.0:
			# Un sommet sur la limite (a) : seul le côté d'en face est coupé.
			var v := [a, b, c, x, y, z]
			if y == 0.0:
				v = [b, c, a, y, z, x]
			elif z == 0.0:
				v = [c, a, b, z, x, y]
			var m := _cut(v[1], v[2], v[4], v[5])
			_put(t, v[0], v[1], m, st if v[4] > 0.0 else off)
			_kid(t, v[0], m, v[2], st if v[5] > 0.0 else off)
			continue
		var u := [a, b, c, x, y, z]      # a : le sommet seul de son côté
		if (x > 0.0) == (z > 0.0):
			u = [b, c, a, y, z, x]
		elif (x > 0.0) == (y > 0.0):
			u = [c, a, b, z, x, y]
		var p := _cut(u[0], u[1], u[3], u[4])
		var q := _cut(u[0], u[2], u[3], u[5])
		var o: int = st if u[3] > 0.0 else off
		var r: int = off if u[3] > 0.0 else st
		_put(t, u[0], p, q, o)
		if pos[p].distance_squared_to(pos[u[2]]) < pos[u[1]].distance_squared_to(pos[q]):
			_kid(t, p, u[1], u[2], r)
			_kid(t, p, u[2], q, r)
		else:
			_kid(t, p, u[1], q, r)
			_kid(t, u[1], u[2], q, r)
	if _mid.is_empty():
		return
	# Voisins d'un côté coupé : coupés au même point.
	var i := 0
	while i < _cand.size():
		var t := _cand[i]
		var again := false
		for j in 3:
			var a := tri[t * 3 + j]
			var b := tri[t * 3 + (j + 1) % 3]
			if not (_hit.has(_c(a)) and _hit.has(_c(b)) and _mid.has(_key(a, b))):
				continue
			var c := tri[t * 3 + (j + 2) % 3]
			var m := _cut(a, b, 0.0, 0.0)
			_kid(t, m, b, c, _on[t])
			_put(t, a, m, c, _on[t])
			again = true
			break
		if not again:
			i += 1


func _put(t: int, a: int, b: int, c: int, st: int) -> void:
	tri[t * 3] = a
	tri[t * 3 + 1] = b
	tri[t * 3 + 2] = c
	_on[t] = st


func _kid(t: int, a: int, b: int, c: int, st: int) -> void:
	_cand.append(tri.size() / 3)
	tri.append(a)
	tri.append(b)
	tri.append(c)
	zone.append(zone[t])
	pan.append(pan[t])
	_on.append(st)


## Premier sommet à la même position (les arêtes vives doublent leurs sommets).
func _c(v: int) -> int:
	var c := _cid[v]
	if c < 0:
		var k := Vector3i((pos[v] * 8192.0).round())
		c = _at.get(k, -1)
		if c < 0:
			c = v
			_at[k] = v
		_cid[v] = c
	return c


func _key(a: int, b: int) -> int:
	var x := _c(a)
	var y := _c(b)
	return (x << 28 | y) if x < y else (y << 28 | x)


## Sommet où l'arête a-b est coupée (x, y : valeurs aux deux bouts) ; le même pour tous les triangles qui la partagent.
func _cut(a: int, b: int, x: float, y: float) -> int:
	if _c(a) > _c(b):
		var h := a
		a = b
		b = h
		var g := x
		x = y
		y = g
	var kv := a << 28 | b
	var v: int = _new.get(kv, -1)
	if v >= 0:
		return v
	var k := _key(a, b)
	if not _mid.has(k):
		_mid[k] = [x / (x - y), -1]
		_hit[_c(a)] = true
		_hit[_c(b)] = true
	var m: Array = _mid[k]
	v = _add(a, b, m[0])
	_new[kv] = v
	if int(m[1]) < 0:
		m[1] = v
	_cid[v] = m[1]
	return v


func _add(a: int, b: int, t: float) -> int:
	pos.append(pos[a].lerp(pos[b], t))
	var n := nrm[a].lerp(nrm[b], t)
	nrm.append(n.normalized() if n.length_squared() > 1e-8 else nrm[a])
	col.append(col[a].lerp(col[b], t))
	_cid.append(-1)
	_near.append(_near[a] | _near[b])
	return pos.size() - 1


## Numéro de l'ouvrant dans l'alpha des sommets (car_paint.gdshader) : alpha = 1 - code / 16, code = numéro, moins 0,25 au
## bord de la zone (reste en place quand la tôle recule), plus 0,25 si l'ouvrant ne le couvre pas (tôle encore visible).
## Les sommets du bord sont doublés : la tôle de la zone disparaît ou recule sans tirer sur le reste. Un triangle pris par
## deux ouvrants est au dernier des deux.
func mark(ids: PackedInt32Array) -> void:
	var nt := tri.size() / 3
	var own := PackedByteArray()       # numéro du triangle (0 : aucun)
	own.resize(nt)
	# Sommets des zones (premier de sa position), avec le plus petit et le plus grand numéro des triangles qui les touchent.
	var lo := PackedByteArray()
	lo.resize(pos.size())
	lo.fill(99)
	var hi := PackedByteArray()
	hi.resize(pos.size())
	var bare := PackedByteArray()      # 1 : une tôle que l'ouvrant ne couvre pas y touche
	bare.resize(pos.size())
	var near := PackedInt32Array()
	for t in nt:
		var m := pan[t] if pan[t] != 0 else zone[t]
		if m == 0:
			continue
		var id := 0
		for p in ids.size():
			if (m >> p) & 1 and ids[p] > 0:
				id = ids[p]
		if id == 0:
			continue
		own[t] = id
		near.append(t)
		var free := 1 if pan[t] == 0 else 0
		for j in range(t * 3, t * 3 + 3):
			var v := tri[j]
			var c := _cid[v] if _cid[v] >= 0 else _c(v)
			if lo[c] > id:
				lo[c] = id
			if hi[c] < id:
				hi[c] = id
			if free == 1:
				bare[c] = 1
	if near.is_empty():
		return
	# Tôle voisine : hors des zones, elle touche leur bord.
	for t in nt:
		if own[t] > 0:
			continue
		var a := tri[t * 3]
		var b := tri[t * 3 + 1]
		var d := tri[t * 3 + 2]
		if (_near[a] | _near[b] | _near[d]) == 0:
			continue
		var hit := false
		for v: int in [a, b, d]:
			var c := _cid[v] if _cid[v] >= 0 else _c(v)
			if hi[c] > 0:
				lo[c] = 0
				hit = true
		if hit:
			near.append(t)
	var seen := PackedInt32Array()
	seen.resize(pos.size())
	seen.fill(-1)
	var dup := {}
	for t in near:
		var id := own[t]
		for j in range(t * 3, t * 3 + 3):
			var v := tri[j]
			var c := _cid[v]
			if hi[c] == 0:
				continue
			var w := v
			if seen[v] < 0:
				seen[v] = id
			elif seen[v] == id:
				continue
			else:
				w = dup.get(v << 8 | id, -1)
				if w >= 0:
					tri[j] = w
					continue
				w = _add(v, v, 0.0)
				dup[v << 8 | id] = w
				_cid[w] = c
				tri[j] = w
			var code := 0.0
			if id > 0:
				code = float(id)
				if lo[c] != hi[c]:
					code -= 0.25
				elif bare[c] == 1:
					code += 0.25
			var cc := col[w]
			cc.a = 1.0 - code / 16.0
			col[w] = cc
