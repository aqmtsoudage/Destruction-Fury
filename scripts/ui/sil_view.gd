class_name SilView
extends Control
## Silhouette d'un véhicule (cartes de l'écran Jouer) : lit les fragments SVG du jeu web
## (Silhouettes.SIL, viewBox 120 x 48) et les dessine, centrés, à l'échelle du contrôle.
## SVG reconnu : path (M L C H V Z, absolus ou relatifs), circle, rect (rx), fill, stroke,
## stroke-width, opacity, currentColor.

const VB := Vector2(120, 48)

static var _cache := {}

var id := "":
	set(v):
		id = v
		queue_redraw()
var color := Color("8f7a5c"):
	set(v):
		color = v
		queue_redraw()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## Formes d'une silhouette : [{kind, pts (Array de PackedVector2Array) ou c/r, fill, stroke, sw, op}].
static func shapes(p_id: String) -> Array:
	if _cache.has(p_id):
		return _cache[p_id]
	var out: Array = []
	var src: String = Silhouettes.SIL.get(p_id, "")
	var re_el := RegEx.create_from_string("<(path|circle|rect)([^>]*)/>")
	var re_at := RegEx.create_from_string("([a-z-]+)=\"([^\"]*)\"")
	for m in re_el.search_all(src):
		var at := {}
		for a in re_at.search_all(m.get_string(2)):
			at[a.get_string(1)] = a.get_string(2)
		var s := {"kind": m.get_string(1), "fill": at.get("fill", "#000"), "stroke": at.get("stroke", ""),
			"sw": float(at.get("stroke-width", "1")), "op": float(at.get("opacity", "1"))}
		match s["kind"]:
			"path":
				s["pts"] = _path(at.get("d", ""))
			"circle":
				s["c"] = Vector2(float(at["cx"]), float(at["cy"]))
				s["r"] = float(at["r"])
			"rect":
				var r := Rect2(float(at.get("x", "0")), float(at.get("y", "0")), float(at["width"]), float(at["height"]))
				var rx := float(at.get("rx", "0"))
				s["kind"] = "path"
				s["pts"] = [UiBox.outline(r, rx) if rx > 0.0 else PackedVector2Array([r.position,
					Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])]
		out.append(s)
	_cache[p_id] = out
	return out


## Découpe un attribut d (chemin SVG) en sous-chemins (courbes aplaties en segments).
static func _path(d: String) -> Array:
	var toks: Array[String] = []
	var re := RegEx.create_from_string("[MLCHVZmlchvz]|-?[0-9]*\\.?[0-9]+(?:e-?[0-9]+)?")
	for m in re.search_all(d):
		toks.append(m.get_string())
	var subs: Array = []
	var cur := PackedVector2Array()
	var p := Vector2.ZERO
	var start := Vector2.ZERO
	var cmd := ""
	var i := 0
	while i < toks.size():
		var t := toks[i]
		if t.length() == 1 and "MLCHVZmlchvz".contains(t):
			cmd = t
			i += 1
			if cmd == "Z" or cmd == "z":
				if cur.size() > 2:
					subs.append(cur)
				cur = PackedVector2Array()
				p = start
				continue
		var rel := cmd == cmd.to_lower()
		var o := p if rel else Vector2.ZERO
		var n: int = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6}.get(cmd.to_upper(), 0)
		if n == 0 or i + n > toks.size():
			i += 1
			continue
		var v: Array[float] = []
		for k in n:
			v.append(float(toks[i + k]))
		i += n
		match cmd.to_upper():
			"M":
				if cur.size() > 1:
					subs.append(cur)
				p = o + Vector2(v[0], v[1])
				start = p
				cur = PackedVector2Array([p])
				cmd = "l" if rel else "L"     # coordonnées suivantes : lignes
			"L":
				p = o + Vector2(v[0], v[1])
				cur.append(p)
			"H":
				p = Vector2((p.x if rel else 0.0) + v[0], p.y)
				cur.append(p)
			"V":
				p = Vector2(p.x, (p.y if rel else 0.0) + v[0])
				cur.append(p)
			"C":
				var c1 := o + Vector2(v[0], v[1])
				var c2 := o + Vector2(v[2], v[3])
				var e := o + Vector2(v[4], v[5])
				for k in range(1, 9):
					cur.append(p.bezier_interpolate(c1, c2, e, k / 8.0))
				p = e
	if cur.size() > 1:
		subs.append(cur)
	return subs


func _draw() -> void:
	if id == "":
		return
	var sc := minf(size.x / VB.x, size.y / VB.y)
	var off := (size - VB * sc) * 0.5
	var xf := Transform2D(0.0, Vector2(sc, sc), 0.0, off)
	for s in shapes(id):
		var fc := _col(s["fill"], s["op"])
		var stc := _col(s["stroke"], s["op"])
		if s["kind"] == "circle":
			var c: Vector2 = xf * (s["c"] as Vector2)
			var r: float = s["r"] * sc
			if fc.a > 0.0:
				draw_circle(c, r, fc, true, -1.0, true)
			if stc.a > 0.0:
				draw_arc(c, r, 0.0, TAU, 24, stc, maxf(1.0, s["sw"] * sc), true)
			continue
		for sub in s["pts"]:
			var pts := _clean(xf * (sub as PackedVector2Array))
			if pts.size() < 2:
				continue
			if fc.a > 0.0 and pts.size() > 2 and not Geometry2D.triangulate_polygon(pts).is_empty():
				draw_colored_polygon(pts, fc)
				# Bord adouci (le polygone n'est pas lissé).
				var ring := pts.duplicate()
				ring.append(pts[0])
				draw_polyline(ring, Color(fc, fc.a * 0.6), 1.0, true)
			if stc.a > 0.0:
				draw_polyline(pts, stc, maxf(1.0, s["sw"] * sc), true)


## Retire les points confondus (la triangulation échoue sinon).
static func _clean(pts: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for q in pts:
		if out.is_empty() or out[out.size() - 1].distance_to(q) > 0.01:
			out.append(q)
	if out.size() > 2 and out[0].distance_to(out[out.size() - 1]) < 0.01:
		out.remove_at(out.size() - 1)
	return out


func _col(v: String, op: float) -> Color:
	if v == "" or v == "none":
		return Color(0, 0, 0, 0)
	var c := color if v == "currentColor" else Color.html(v)
	return Color(c, c.a * op)
