extends SceneTree
## Places de départ au hasard (Arena.starts). Mêmes contrôles que departs_web.js.
## godot --headless --path . --fixed-fps 10 --script tools/regression/departs.gd -- [arene=0,5] [n=100 : tirages par arène et par mode]
##   [q=0..3 : qualité]
## Chaque tirage : à 4 m au moins de tout mur ou obstacle, voitures à 9 m au moins, jamais la grille de secours ; même graine, mêmes
## places (en ligne) ; l'empreinte affichée doit être la même d'une qualité à l'autre. Aucun corps solide dans le volume d'une grosse voiture. Ensemble : le joueur part de partout (quatre quarts, 15 à 40 % chacun ; dans les bois, que la rivière coupe en deux, 10 à 42 %). Match réel : pendant le décompte,
## personne ne touche rien, ne bouge ni ne prend de dégât. Code de sortie 1 au premier écart.

var _bad := 0


func _initialize() -> void:
	run.call_deferred()


func _ko(kind: int, t: String) -> void:
	_bad += 1
	if _bad < 12:
		print("ECART arène ", kind, " : ", t)


func run() -> void:
	var a := {"arene": "0,1,2,3,5,6,7,8,9,10,11,12", "n": "100", "q": "0"}
	for s in OS.get_cmdline_user_args():
		a[s.get_slice("=", 0)] = s.get_slice("=", 1)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(a["q"]))
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.opponents = 11
	var list: PackedStringArray = a["arene"].split(",")
	for s in list:
		var kind := int(s)
		main.arena_kind = kind
		main.game_mode = "nawak" if kind % 2 else "classic"
		var arena_s := load("res://scripts/arena/arena.gd")
		var shop := load("res://scripts/data/shop.gd")
		main.player_car = (shop.allowed_ids(kind) if shop.arena_restricted(kind) else arena_s.allowed_types(kind))[0]
		change_scene_to_file("res://scenes/main.tscn")
		await scene_changed
		await _arena(current_scene, kind, int(a["n"]))
	print("DEPARTS %s : %d arènes, %d écart(s)" % ["ECHEC" if _bad else "OK", list.size(), _bad])
	quit(1 if _bad else 0)


func _arena(m, kind: int, count: int) -> void:
	while m.player == null:
		await physics_frame
	var from := {}
	for c in m.cars:
		from[c] = c.global_position
	var move := 0.0
	var touch := 0
	for i in 150:
		await physics_frame
		if m.state == 2:
			break
		for c in m.cars:
			move = maxf(move, Vector2(c.global_position.x - from[c].x, c.global_position.z - from[c].z).length())
			for b in c.get_colliding_bodies():
				if b.name != "SolCollision":
					touch += 1
			if c.hp < 100.0:
				_ko(kind, c.type_id + " abîmé avant le départ")
	if move > 0.5:
		_ko(kind, "une voiture a bougé de %.2f m pendant le décompte" % move)
	if touch:
		_ko(kind, "%d contacts avant le départ" % touch)
	var ar = m.arena
	var wall := 1e9
	var near := 1e9
	var ms := 0.0
	var quart := [0, 0, 0, 0]
	var tot := 0
	var sign := 0
	for nawak: bool in [false, true]:
		for n: int in [2, 8, ar.data.max_cars]:
			for t in count / 2:
				var t0 := Time.get_ticks_usec()
				var p: Array[Vector3] = ar.starts(n, nawak, t * 977 + n)
				ms = maxf(ms, (Time.get_ticks_usec() - t0) / 1000.0)
				if p.size() != n or p[0].is_equal_approx(ar._grid_at(0, n)):
					_ko(kind, "grille de secours pour %d voitures" % n)
					continue
				if t < 3 and p != ar.starts(n, nawak, t * 977 + n):
					_ko(kind, "même graine, places différentes")
				sign = hash([sign, p])
				if t < 25:
					for q in p:
						for h in _hits(m, q):
							_ko(kind, "place sur %s en %s" % [h, q])
				for i in n:
					wall = minf(wall, -ar.asdf(p[i].x, p[i].y))
					for o in ar.obstacles:
						wall = minf(wall, Vector2(o.x - p[i].x, o.y - p[i].y).length() - o.z)
					for j in i:
						near = minf(near, Vector2(p[j].x - p[i].x, p[j].y - p[i].y).length())
				quart[(1 if p[0].x > 0.0 else 0) + (2 if p[0].y > 0.0 else 0)] += 1
				tot += 1
	if wall < 4.0:
		_ko(kind, "place à %.1f m d'un mur ou d'un obstacle" % wall)
	if near < 9.0:
		_ko(kind, "deux voitures à %.1f m" % near)
	var q := quart.map(func(v: int) -> int: return roundi(v * 100.0 / maxi(1, tot)))
	if tot >= 200 and (q.min() < (10 if kind == 11 else 15) or q.max() > (42 if kind == 11 else 40)):       # en dessous, le hasard suffit à déséquilibrer
		_ko(kind, "joueur mal réparti : %s" % str(q))
	print("arène %2d : %d voitures, mur %.1f m, écart %.1f m, quarts %s %%, tirage %.0f ms au plus, mouvement %.2f m, empreinte %08x" % [kind, m.cars.size(), wall, near, "/".join(q.map(str)), ms, move, sign])


## Corps solides (sauf le sol et les voitures) dans le volume d'une grosse voiture, 2,6 × 6,4 m, posée à la place p.
func _hits(m, p: Vector3) -> Array:
	var box := BoxShape3D.new()
	box.size = Vector3(2.6, 1.6, 6.4)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = box
	q.collision_mask = 0xFFFFFFFF
	q.transform = Transform3D(Basis(Vector3.UP, p.z), Vector3(p.x, m.arena.height_at(p.x, p.y) + 1.5, p.y))
	var out := []
	for r in m.get_world_3d().direct_space_state.intersect_shape(q, 8):
		if r["collider"].name != "SolCollision" and not r["collider"].has_method("net_receive"):
			out.append("%s %s" % [r["collider"].name, r["collider"].global_position])
	return out
