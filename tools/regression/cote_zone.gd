extends SceneTree
## Pacific Fury : zone militaire (scripts/arena/cote_zone.gd, CoteData.ZONE), contrôles sans image ; mêmes cas que cote_zone_web.js.
## Usage : [GRAINE=1] godot --headless --fixed-fps 60 --path . --script tools/regression/cote_zone.gd -- <regles|retour|pied|parties> [lot] [classic|fury|nawak]
##   regles  : sortie à 5,9 s, impact à 6,0 s, deux véhicules, IA, véhicule distant, bouclier, épave, agresseur, barrières
##   retour  : 64 IA poussées dans la zone en ressortent à temps (lots 0 à 3, un par z)
##   pied    : 105 IA au pied du ravin en repartent (lots 0 à 2)
##   parties : une partie d'IA : entrées dans la zone sans choc récent, blocages, sorties de carte
## Code de sortie 1 si un contrôle échoue.

const H := 1.0 / 60.0

var m: Node
var zone: Node
var bad := 0


func _initialize() -> void:
	run.call_deferred()


func ok(n: String, v: bool, d := "") -> void:
	if not v:
		bad += 1
	print("%s %s%s" % ["ok   " if v else "ECHEC", n, " : " + d if d != "" else ""])


func put(c: Node, x: float, z: float, h: float, v := 0.0) -> void:
	# Posé au-dessus de la pente : le point le plus haut sous la caisse.
	var y := -99.0
	for a: float in [-2.8, 0.0, 2.8]:
		for b: float in [-1.0, 1.0]:
			y = maxf(y, m.arena.height_at(x + sin(h) * a + cos(h) * b, z + cos(h) * a - sin(h) * b))
	c.global_transform = Transform3D(Basis(Vector3.UP, h), Vector3(x, y + 0.15, z))
	c.linear_velocity = Vector3(sin(h), 0.0, cos(h)) * v
	c.angular_velocity = Vector3.ZERO


## Partie neuve, huit véhicules immobiles au milieu de la plage.
func park() -> void:
	await begin("classic")
	var i := 0
	for c in m.cars:
		put(c, -60.0 + 8.0 * i, -6.0, 0.0)
		c.hold = true
		i += 1
	await physics_frame


func begin(mode: String) -> void:
	var ms := load("res://scripts/main.gd")
	ms.no_save = true
	ms.skip_menu = true
	ms.player_car = OS.get_environment("AUTO") if OS.get_environment("AUTO") != "" else "ji"
	ms.game_mode = mode
	ms.arena_kind = 10
	ms.opponents = 7
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242 + int(OS.get_environment("GRAINE")) * 977)
	m = current_scene
	var n := 0
	while m.state != 2 and n < 7200:
		await physics_frame
		n += 1
	zone = load("res://scripts/arena/cote_zone.gd").inst


## Avance de n pas ; s : [véhicule, x, z] tenus en place.
func go(n: int, s := []) -> void:
	for i in n:
		for q: Array in s:
			if q[0].alive:
				put(q[0], q[1], q[2], 0.0)
		for c in m.cars:
			c.last_hit_t = maxf(c.last_hit_t, c.sim_t - 20.0)
		await physics_frame


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var what := a[0] if a.size() > 0 else "regles"
	var lot := int(a[1]) if a.size() > 1 else 0
	var mode := a[2] if a.size() > 2 else "classic"
	root.size = Vector2i(320, 180)
	RenderingServer.render_loop_enabled = false
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(0)
	match what:
		"regles": await _regles()
		"retour": await _retour(lot)
		"pied": await _pied(lot)
		_: await _partie(mode)
	quit(1 if bad else 0)


func _regles() -> void:
	await park()
	var p = m.player
	var hud = m.hud
	await go(61, [[p, 170.0, 20.0]])
	ok("message affiché", hud._zm.visible and (hud._zm.get_child(0) as Label).text.contains("ZONE MILITAIRE"))
	ok("décompte après 1 s", hud._zm_n.text == "5", hud._zm_n.text)
	await go(206, [[p, 170.0, 20.0]])
	ok("aucun missile avant 4,5 s", zone.shots.is_empty() and zone.time_in(p) < 4.5, "%.2f" % zone.time_in(p))
	await go(5, [[p, 170.0, 20.0]])
	ok("missile parti à 4,5 s", zone.shots.size() == 1, "%.2f" % zone.time_in(p))
	while zone.time_in(p) < 5.89 and p.alive:
		await go(1, [[p, 170.0, 20.0]])
	ok("en vie à 5,9 s", p.alive, "%.2f" % zone.time_in(p))
	await go(2, [[p, 140.0, 20.0]])
	ok("sortie à 5,9 s : compte à zéro", zone.time_in(p) == 0.0 and not hud._zm.visible)
	var hp: float = p.hp
	var q = zone.shots[0]
	await go(60, [[p, 140.0, 20.0]])
	ok("sortie à 5,9 s : en vie", p.alive and p.hp == hp, "pv %.1f -> %.1f" % [hp, p.hp])
	ok("le missile tombe derrière la ligne", zone.shots.is_empty() and q.to.x > 155.0, "%.1f" % q.to.x)
	var n := 0
	while p.alive and n < 500:
		await go(1, [[p, 170.0, 20.0]])
		n += 1
		if n == 359:
			ok("retour : compte repris de zéro, en vie à 5,97 s", p.alive, "%.3f" % zone.time_in(p))
	ok("éliminé à 6,0 s", n >= 360 and n <= 362 and p.hp == 0.0 and p.zoned, "%d pas" % n)

	await park()
	var c: Array = m.cars
	await go(60, [[c[1], 165.0, -10.0]])
	await go(298, [[c[1], 165.0, -10.0], [c[2], 185.0, 40.0]])
	ok("deux véhicules : aucun avant son heure", c[1].alive and c[2].alive)
	await go(4, [[c[1], 165.0, -10.0], [c[2], 185.0, 40.0]])
	ok("deux véhicules : le premier seul", not c[1].alive and c[2].alive)
	await go(60, [[c[2], 185.0, 40.0]])
	ok("deux véhicules : puis le second (IA)", not c[2].alive)
	c[3].shield_t = 99.0
	await go(330, [[c[3], 170.0, 0.0]])
	ok("bouclier : en vie avant", c[3].alive)
	var h0: float = c[4].hp
	await go(33, [[c[3], 170.0, 0.0], [c[4], 173.4, 0.0]])
	ok("bouclier : éliminé quand même", not c[3].alive)
	ok("le voisin prend une explosion normale", c[4].hp < h0, "pv %.0f -> %.0f" % [h0, c[4].hp])

	await park()
	c = m.cars
	put(c[1], 170.0, 0.0, 0.0)
	c[1].die()
	await go(420)
	ok("une épave ne déclenche rien", zone.shots.is_empty() and zone.time_in(c[1]) == 0.0)
	c[2].remote = true
	await go(380, [[c[2], 170.0, 30.0]])
	ok("en ligne : un véhicule distant n'est pas jugé ici", c[2].alive and zone.shots.size() == 1)
	c[2].die()
	await go(2)
	ok("en ligne : éliminé par sa machine, le missile frappe", c[2].zoned and zone.shots.is_empty())

	await park()
	c = m.cars
	c[3].last_by = m.player
	c[3].last_by_t = c[3].sim_t
	var k0: int = m.player.kills
	await go(364, [[c[3], 170.0, 30.0]])
	ok("poussé dedans : compte pour l'agresseur", m.player.kills == k0 + 1, "%d -> %d" % [k0, m.player.kills])

	await park()
	p = m.player
	p.hold = false
	put(p, 140.0, 16.25, PI * 0.5, 12.0)
	h0 = p.hp
	await go(70)
	var br := 0
	for b in zone.panels:
		br += int(b.gone)
	ok("choc net : tronçon arraché", br >= 1 and br <= 3, "%d tronçons, x %.1f, dégâts %.1f" % [br, p.global_position.x, h0 - p.hp])
	await park()
	p = m.player
	p.hold = false
	put(p, 146.0, -31.25, PI * 0.5)
	for i in 240:
		p.linear_velocity.x = 1.2
		p.linear_velocity.z = 0.0
		await physics_frame
	var b = zone.panels[roundi((-31.25 + 68.75) / 2.5)]
	br = 0
	for e in zone.panels:
		br += int(e.gone)
	ok("poussée lente : plié, pas arraché", br == 0 and absf(b.bend) > 0.6, "%.0f degrés, x %.1f" % [rad_to_deg(b.bend), p.global_position.x])


func _retour(lot: int) -> void:
	var tm := 0.0
	var tt := 0.0
	var n := 0
	var ko := PackedStringArray()
	await park()
	for x: float in [153.0, 158.0, 166.0, 176.0]:
		for h: float in [-1.57, 0.0, 1.57, 3.1]:
			var z: float = [-45.0, -20.0, 10.0, 45.0][lot]
			var c = m.cars[2]
			if not c.alive:
				await park()
				c = m.cars[2]
			zone.visits.clear()
			put(c, x, z, h, 3.0)
			c.hold = false
			var t := 0
			while t < 365 and c.alive and c.global_position.x > 150.0:
				await go(1)
				t += 1
			n += 1
			tt += t * H
			tm = maxf(tm, t * H)
			if not c.alive or c.global_position.x > 150.0:
				ko.append("(%.0f ; %.0f) cap %.1f" % [x, z, h])
			c.hold = true
			put(c, -44.0, -6.0, 0.0)
			await go(20)
	ok("IA poussée dedans : ressort (%d cas)" % n, ko.is_empty(), "au plus %.1f s, moyenne %.1f s %s" % [tm, tt / n, " | ".join(ko)])


## Départ tombé dans une roche : point libre le plus proche, à la même hauteur de la pente (aucun cas retiré).
func _libre(x: float, z: float) -> float:
	for k in 60:
		for e: float in [1.0, -1.0]:
			var p := x + e * k * 0.5
			var bon: bool = m.arena.sdf(p, z) < -2.0
			for q: Array in CoteData.SOLIDES:
				bon = bon and Vector2(q[0] - p, q[1] - z).length() > float(q[3]) + 2.8
			if bon:
				return p
	return x


func _pied(lot: int) -> void:
	var tm := 0.0
	var tt := 0.0
	var n := 0
	var ko := PackedStringArray()
	await park()
	for x0: float in [[-196.0, -188.4], [-180.0, -160.0], [-140.0, -120.0, -105.0]][lot]:
		for z: float in [-14.0, -11.5, -9.0]:
			var x := _libre(x0, z)
			for h: float in [0.3, 2.88, 6.02, 1.57, -1.57]:
				var c = m.cars[2]
				if not c.alive:
					await park()
					c = m.cars[2]
				put(c, x, z, h)
				c.hold = false
				var t := 0
				while t < 1200 and Vector2(c.global_position.x - x, c.global_position.z - z).length() < 9.0:
					await go(1)
					t += 1
				n += 1
				tt += t * H
				tm = maxf(tm, t * H)
				if t >= 1200:
					ko.append("(%.1f ; %.1f) cap %.1f -> (%.1f ; %.1f)" % [x, z, h, c.global_position.x, c.global_position.z])
				c.hold = true
	ok("IA au pied du ravin : s'en va (%d cas)" % n, ko.is_empty(), "au plus %.1f s, moyenne %.1f s %s" % [tm, tt / n, " | ".join(ko)])


## Distance au véhicule le plus proche, épaves comprises.
func _voisin(c: Node) -> float:
	var d := 99.0
	for o in m.cars:
		if o != c:
			d = minf(d, o.global_position.distance_to(c.global_position))
	return d


func _partie(mode: String) -> void:
	await begin(mode)
	m.player.ai = load("res://scripts/ai/ai_driver.gd").new(m.player, m.arena, "medium")
	var prev := {}
	var last := {}
	var inn := 0
	var free_ := 0
	var map := 0
	var stuck := 0
	var near := 0
	var eau := 0              # dans plus de 10 cm d'eau : temps cumulé, plus long séjour (images)
	var long_ := 0
	var bain := {}
	var at := PackedStringArray()
	var f := 0
	var al := 8
	for c in m.cars:
		last[c] = [c.global_position, 0]
	while f < 5400 and al > 1:
		if m.player.alive:
			m.player.ai.think(m.cars, H)
		await physics_frame
		f += 1
		al = 0
		for c in m.cars:
			if not c.alive:
				continue
			al += 1
			var p: Vector3 = c.global_position
			var z := p.x > 150.0
			if z and not prev.get(c, false):
				inn += 1
				if not c.in_air and c.sim_t - c.last_hit_t > 2.5:
					free_ += 1
					at.append("entre %s z %.0f, choc il y a %.1f s, v (%.1f ; %.1f)" % [c.type_id, p.z, c.sim_t - c.last_hit_t, c.linear_velocity.x, c.linear_velocity.z])
			prev[c] = z
			near += int(p.x > 140.0)
			bain[c] = bain.get(c, 0) + 1 if c.water > 0.1 else 0
			eau += int(c.water > 0.1)
			long_ = maxi(long_, bain[c])
			if m.arena.sdf(p.x, p.z) > 0.5:
				if not map:
					at.append("sorti %s (%.1f ; %.1f ; %.1f), v (%.1f ; %.1f ; %.1f), à %.1f s, pv %.0f, gelé %s, bord %.2f" % [c.type_id, p.x, p.y, p.z, c.linear_velocity.x, c.linear_velocity.y, c.linear_velocity.z, f * H, c.hp, c.freeze, m.arena.sdf(p.x, p.z)])
				map += 1
			if f % 60 == 59:
				var l: Array = last[c]
				var tenu: int = l[1]
				l[1] = l[1] + 1 if p.distance_to(l[0]) < 0.6 else 0
				l[0] = p
				if tenu >= 6 and not l[1]:
					at.append("%s repart après %d s" % [c.type_id, tenu])
				if l[1] == 6:
					stuck += 1
					at.append("bloqué %s (%.0f ; %.0f) à %.0f s, haut %.1f, cap %.1f, gaz %.1f frein %.1f, dégage %.1f, eau %.2f, pv %.0f, gnd %.2f, contacts %d, roues %s, voisin à %.1f m" % [c.type_id, p.x, p.z, f * H, c.global_basis.y.y, c.global_rotation.y, c.in_thr, c.in_brk, c.ai.un_t if c.ai else 0.0, c.water, c.hp, c.gnd, c.contacts.size(), c.lost, _voisin(c)])
	var zk := 0
	for c in m.cars:
		zk += int(c.zoned)
	ok("partie %s (%.0f s, %d en vie)" % [mode, f * H, al], not free_ and not map and not stuck,
		"entrées %d dont sans choc %d, abattus %d, près de la ligne %.0f s, dans l'eau %.0f s (%.0f s de suite au plus), blocages %d, sorties de carte %d %s" % [inn, free_, zk, near * H, eau * H, long_ * H, stuck, map, " | ".join(at)])
