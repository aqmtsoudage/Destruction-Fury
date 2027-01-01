extends SceneTree
## Banque de pilotes (scripts/vehicle/pilot_bank.gd, guides/pilotes.md) : mêmes contrôles que pilotes_web.js.
## godot --headless --path . --script tools/regression/pilotes.gd -- [ids=p01,p06] [veh=g1,pk,tr,o2]
## Avec un écran (sans --headless) : image=sortie.png [vue=pied|visage|volant] [L=1920] [H=1080] [tenues=1]
## Chaque fichier et chaque niveau chargés, budgets, squelette, trois tenues sans nouvelle texture ; dans chaque véhicule :
## casque sous le toit, gants à la place des anciens, pieds pas plus bas ; mémoire rendue après usage. Code 1 au premier écart.

const LIM := {"assis": [15000, 5000, 1500], "pied": [40000], "pied_tel": [15000]}

var _bad := 0
var _a := {}


func _initialize() -> void:
	run.call_deferred()


func _ko(t: String) -> void:
	_bad += 1
	print("ECART ", t)


func _looks(own: Dictionary) -> Array:
	var h: Array = load("res://scripts/data/shop.gd").HELMETS
	return [own, {"h": h[3], "m": 3, "s": h[6], "a": h[1]}, {"h": h[5], "m": 5, "s": h[2], "a": h[4]}]


func _tris(l: Array) -> int:
	var n := 0
	for mi: MeshInstance3D in l:
		n += (mi.mesh as ArrayMesh).surface_get_array_index_len(0) / 3
	return n


func run() -> void:
	for s in OS.get_cmdline_user_args():
		_a[s.get_slice("=", 0)] = s.get_slice("=", 1)
	var bank := load("res://scripts/vehicle/pilot_bank.gd")
	var ids: Array = Array(String(_a["ids"]).split(",")) if _a.has("ids") else bank.IDS
	var veh: Array = Array(String(_a.get("veh", "g1,pk,tr,o2")).split(","))
	load("res://scripts/core/save_game.gd").load_game()
	load("res://scripts/core/save_game.gd").data["quality"] = load("res://scripts/core/quality.gd").preset(3)
	load("res://scripts/main.gd").no_save = true
	if _a.has("image"):
		await _image(bank, ids, veh)
		quit(0)
		return
	for id: String in ids:
		if ResourceLoader.has_cached(bank.path(id)):
			_ko("%s chargé sans demande" % id)
		_files(bank, id)
		if ResourceLoader.has_cached(bank.path(id)):
			_ko("%s reste en mémoire" % id)
	var arena: Node3D = load("res://scripts/arena/arena.gd").new()
	arena.setup(0)
	root.add_child(load("res://scripts/fx/fx.gd").new(arena))
	for v: String in veh:
		_in_car(bank, ids, v, arena)
		await process_frame
	print("PILOTES ", "OK" if _bad == 0 else "ECHEC", " : ", ids.size(), " pilotes, ", veh.size(), " véhicules, ", _bad, " écart(s)")
	quit(0 if _bad == 0 else 1)


func _files(bank: Variant, id: String) -> void:
	var out := PackedStringArray()
	for v: String in LIM:
		var b: Variant = bank.charge(id, v.trim_suffix("_tel"), v.ends_with("_tel"))
		if b == null:
			_ko("%s_%s absent" % [id, v])
			continue
		for k: String in ["tc", "tn", "to", "tm"]:
			if not b.tex.get(k):
				_ko("%s_%s : texture %s absente" % [id, v, k])
		if String(b.info.get("id", "")) != id:
			_ko("%s_%s : fiche absente" % [id, v])
			continue
		for i: int in (LIM[v] as Array).size():
			var l: Array = []
			var st: Node3D = null
			if v == "assis":
				l = bank.assis(b, bank.own_look(b), i, null, 1.0)
			else:
				st = bank.Standing.new(b, bank.own_look(b))
				root.add_child(st)
				for k in 40:
					st.maj(k * 0.2)
				l = st.pieces
				if st.skel.get_bone_count() < 15:
					_ko("%s_%s : %d os" % [id, v, st.skel.get_bone_count()])
			var n := _tris(l)
			out.append("%s%s %d" % [v, bank.LEVELS[i], n])
			if n > LIM[v][i] or n < LIM[v][i] * 0.8:
				_ko("%s_%s niveau %d : %d triangles" % [id, v, i, n])
			if l.size() > 2:
				_ko("%s_%s : %d matières" % [id, v, l.size()])
			for look: Dictionary in _looks(bank.own_look(b)):
				for mi: MeshInstance3D in l:
					bank.dress(mi.material_override, look)
					if mi.material_override.get_shader_parameter("tm") != b.tex["tm"] or mi.material_override.get_shader_parameter("combinaison") != load("res://scripts/data/shop.gd").color(look["s"]):
						_ko("%s_%s : tenue mal appliquée" % [id, v])
			if st:
				st.free()
			else:
				for mi: MeshInstance3D in l:
					mi.free()
	print(id, " : ", ", ".join(out))


func _car(id: String, arena: Node3D, look: Dictionary) -> Node3D:
	var car: Node3D = load("res://scripts/vehicle/car.gd").new()
	car.pilot = look
	car.setup(id, arena, Color("c03020"), "classic")
	root.add_child(car)
	return car


func _verts(mi: MeshInstance3D) -> PackedVector3Array:
	return mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]


## Bas des bottes, milieu des gants et sommet du casque, en mètres réels depuis le centre du casque.
## Gants : sommets choisis sur le même pilote en position neutre, comparés au gant de pilote.glb posé au même volant.
func _marks(l: Array, f: Variant, neutral: MeshInstance3D = null) -> Array:
	var g := Vector3.ZERO
	var n := 0
	var low := 9.0
	var v := _verts(l[0])
	var q := _verts(neutral) if neutral else PackedVector3Array()
	for i in v.size():
		low = minf(low, v[i].y / 1.38 - f.head.y)
		if neutral:
			var p: Vector3 = q[i] / 1.38
			if p.z > 0.33 and p.y > -0.46 and p.y < -0.18 and absf(p.x) > 0.05 and absf(p.x) < 0.24:
				g += v[i] / 1.38 - f.head
				n += 1
	return [low, g / maxf(1.0, n), (l[1] as MeshInstance3D).mesh.get_aabb().end.y / 1.38 - f.head.y]


func _in_car(bank: Variant, ids: Array, v: String, arena: Node3D) -> void:
	var pil := load("res://scripts/vehicle/car_pilot.gd")
	var car := _car(v, arena, pil.look_for("x"))
	var old: Array = []
	var body := []
	for n: MeshInstance3D in car.model.find_children("*", "MeshInstance3D", true, false):
		if String(n.name).begins_with("int__pilote__"):
			old.append(n)
		elif n.mesh and n.visible:
			body.append(n)
	old.sort_custom(func(x: Node, y: Node) -> bool: return String(x.name) > String(y.name))
	var key: String = v + ("_xq" if load("res://scripts/core/quality.gd").xq() else "")
	var f: Variant = pil._fits.get(key)
	if old.size() != 2 or f == null:
		_ko("%s : pilote actuel introuvable" % v)
		car.free()
		return
	var o := _marks(old, f)
	# Toit : première tôle au-dessus du centre du casque, sur cinq verticales.
	var par: Node3D = old[0].get_parent()
	var roof := 9.0
	for x: Vector2 in [Vector2.ZERO, Vector2(0.05, 0), Vector2(-0.05, 0), Vector2(0, 0.05), Vector2(0, -0.05)]:
		var a: Vector3 = (f.head + Vector3(x.x, 0.0, x.y)) * 1.38
		for b: MeshInstance3D in body:
			var t := b.global_transform.affine_inverse() * par.global_transform
			var hit: Variant = null
			if b.mesh.get_aabb().grow(0.01).intersects_segment(t * a, t * (a + Vector3(0, 1.5, 0))):
				hit = b.mesh.generate_triangle_mesh().intersect_segment(t * a, t * (a + Vector3(0, 1.5, 0)))
			if hit:
				roof = minf(roof, ((t.affine_inverse() * (hit["position"] as Vector3)).y - a.y) / 1.38)
	var out := PackedStringArray()
	for id: String in ids:
		var b: Variant = bank.charge(id)
		for lv in 3:
			var l: Array = bank.assis(b, bank.own_look(b), lv, f)
			for mi: MeshInstance3D in l:
				par.add_child(mi)
			var ne: Array = bank.assis(b, bank.own_look(b), lv)
			var m := _marks(l, f, ne[0])
			for mi: MeshInstance3D in ne:
				mi.free()
			var g: float = (m[1] as Vector3).distance_to(Vector3(0.0, -0.328, 0.396) + f.hand) * 1000.0
			if m[2] > roof:
				_ko("%s %s niveau %d : casque dans le toit (%.0f mm)" % [v, id, lv, (roof - m[2]) * 1000.0])
			if g > 35.0:
				_ko("%s %s niveau %d : gants à %.0f mm des anciens" % [v, id, lv, g])
			if m[0] < o[0] - 0.02:
				_ko("%s %s niveau %d : pieds %.0f mm plus bas" % [v, id, lv, (o[0] - m[0]) * 1000.0])
			if lv == 0:
				out.append("%s toit %.0f gants %.0f pieds %.0f" % [id, (roof - m[2]) * 1000.0, g, (m[0] - o[0]) * 1000.0])
			for mi: MeshInstance3D in l:
				mi.free()
	print(v, " : ", " · ".join(out))
	car.free()


# ---------------------------------------------------------------- images

func _scene(size: Vector2i) -> SubViewport:
	var vp := SubViewport.new()
	vp.size = size
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	return vp


## Même lumière que la planche web : ciel de studio, lumière principale, contre-jour.
func _studio(vp: SubViewport, at: Vector3) -> void:
	var sky := Sky.new()
	var sh := ShaderMaterial.new()
	var s := Shader.new()
	s.code = "shader_type sky;\nfloat b(vec3 d,vec3 p,float w,float h){vec3 n=normalize(p);float t=dot(p,n)/max(dot(d,n),.0001);vec3 q=d*t-p;vec3 x=normalize(cross(vec3(0.,1.,.001),n));vec3 y=cross(n,x);return dot(d,n)>0.&&abs(dot(q,x))<w*.5&&abs(dot(q,y))<h*.5?1.:0.;}\nvoid sky(){vec3 d=EYEDIR;vec3 c=vec3(.07,.073,.08);c=mix(c,vec3(1.,.88,.74)*8.,b(d,vec3(-4.,3.5,4.),2.6,2.6));c=mix(c,vec3(.62,.75,1.)*2.4,b(d,vec3(5.,1.5,2.5),1.6,4.));c=mix(c,vec3(1.3),b(d,vec3(0.,6.,0.),5.,5.));c=mix(c,vec3(.15,.1,.07)*.45,b(d,vec3(0.,-5.,0.),9.,9.));c=mix(c,vec3(.8,.87,1.)*5.,b(d,vec3(3.,2.5,-5.),1.5,3.));c=mix(c,vec3(1.,.8,.62)*3.,b(d,vec3(-4.5,1.5,-4.),1.2,3.));COLOR=c;}"
	sh.shader = s
	sky.sky_material = sh
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.10, 0.105, 0.115).linear_to_srgb()
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.ambient_light_energy = 0.62
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = e
	vp.add_child(we)
	var k := DirectionalLight3D.new()
	k.light_color = Color(0xfff0ddff)
	k.light_energy = 1.35
	k.shadow_enabled = true
	k.shadow_bias = 0.01
	k.shadow_normal_bias = 0.4
	k.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	k.directional_shadow_max_distance = 9.0
	vp.add_child(k)
	k.look_at_from_position(at + Vector3(-1.3, 1.1, 1.7), at)
	var r := DirectionalLight3D.new()
	r.light_color = Color(0xbfd4ffff)
	r.light_energy = 0.75
	vp.add_child(r)
	r.look_at_from_position(Vector3(1.4, 1.2, -1.5), Vector3.ZERO)
	var p := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(12, 12)
	p.mesh = pm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.165, 0.168, 0.18)
	m.roughness = 0.9
	p.material_override = m
	vp.add_child(p)


func _cam(vp: SubViewport, from: Vector3, to: Vector3, fov: float) -> void:
	var c := Camera3D.new()
	c.fov = fov
	c.near = 0.05
	vp.add_child(c)
	c.look_at_from_position(from, to)
	c.current = true


func _image(bank: Variant, ids: Array, veh: Array) -> void:
	var W := int(_a.get("L", "1920"))
	var H := int(_a.get("H", "1080"))
	var vue := String(_a.get("vue", "pied"))
	var rows := 3 if _a.has("tenues") else (2 if vue != "pied" and ids.size() > 3 else 1)
	var n := veh.size() if vue == "volant" else ids.size()
	var cols := n if _a.has("tenues") else ceili(float(n) / rows)
	var size := Vector2i(W / cols, H / rows)
	var out := Image.create(W, H, false, Image.FORMAT_RGBA8)
	var total := n * rows if _a.has("tenues") else n
	for i in total:
		var vp := _scene(size)
		var b: Variant = bank.charge(ids[i % ids.size()], "assis" if vue == "volant" else "pied")
		var look: Dictionary = _looks(bank.own_look(b))[i / n if _a.has("tenues") else 0]
		if vue == "volant":
			_studio(vp, Vector3(0, 1, 0))
			var car: Node3D = load("res://scripts/vehicle/car.gd").new()
			car.pilot = look
			var arena: Node3D = load("res://scripts/arena/arena.gd").new()
			arena.setup(0)
			car.setup(veh[i], arena, Color("c03020"), "classic")
			vp.add_child(car)
			car.set_physics_process(false)
			car.set_process(false)
			var f: Variant = load("res://scripts/vehicle/car_pilot.gd")._fits[veh[i] + ("_xq" if load("res://scripts/core/quality.gd").xq() else "")]
			var par: Node3D = null
			for o: MeshInstance3D in car.model.find_children("int__pilote__*", "MeshInstance3D", true, false):
				o.visible = false
				par = o.get_parent()
			for mi: MeshInstance3D in bank.assis(b, look, 0, f):
				par.add_child(mi)
			await process_frame
			var t := (f.head as Vector3) * 1.38 + Vector3(0, -0.2, 0.1)
			_cam(vp, par.global_transform * (t + Vector3(0.5, 0.22, 2.35)), par.global_transform * t, 30.0)
		else:
			var st: Node3D = bank.Standing.new(b, look)
			st.auto = false
			vp.add_child(st)
			for k in 36:
				st.maj(k / 30.0)
			var q: Array = b.info["os"].filter(func(x: Array) -> bool: return x[0] == "tete")[0]
			var at := Vector3(q[2], q[3] + 0.035, 0.05) if vue == "visage" else Vector3(0, 0.96, 0)
			_studio(vp, at)
			_cam(vp, at + (Vector3(0.34, 0.03, 1.25) if vue == "visage" else Vector3(0.75, 0.3, 6.0)), at,
				19.0 if vue == "visage" else 2.0 * rad_to_deg(atan(maxf(1.02 / 6.0, 0.56 * size.y / size.x / 6.0))))
		for k in 6:
			await process_frame
		await RenderingServer.frame_post_draw
		var im := vp.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		out.blit_rect(im, Rect2i(Vector2i.ZERO, size), Vector2i(i % cols * size.x, i / cols * size.y))
		vp.queue_free()
		await process_frame
	out.save_png(_a["image"])
	print("IMAGE ", _a["image"])
