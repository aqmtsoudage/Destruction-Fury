extends SceneTree
## Épaves éteintes et pièces au sol : une épave qui a fini de brûler ne coûte presque plus rien, reste visible et solide ;
## les pièces arrachées disparaissent au bout du temps réglé (Quality « dl »).
## godot --headless --path . --fixed-fps 60 --script tools/regression/epaves.gd [-- arène mode niveau]
## … -- 9 classic 1 gouffre : Alaska seulement, voitures jetées dans le gouffre (le joueur, une déjà détruite) : endormies en
## 5 à 7 s, sans fumée ensuite, et de nouveau après qu'une voiture leur est retombée dessus.
## … -- 9 classic 1 glace : voitures posées derrière la rubalise, dont celle du joueur et une épave endormie : 5 s après la
## rupture de la glace, ni dessin ni calcul.
## … -- arène mode niveau [gouffre|glace] tel [tranches] : règles du téléphone (Quality.mobile) : TRIS triangles au plus par épave
## (CarWreck ; tranches : calcul sans autre fil, comme dans le navigateur), sommeil définitif :
## une voiture lancée s'y arrête et s'abîme autant que contre une épave libre ; l'épave ne bouge pas, ne s'abîme pas, ne se réveille pas.
## Onze voitures abîmées puis détruites, l'horloge du match est avancée pour que le feu finisse aussitôt. Contrôles : plus
## aucune bouffée, toutes endormies et sans calcul, une voiture lancée pousse l'épave et l'abîme autant que si elle était
## éveillée, elle se rendort, pièces retirées après le temps réglé et gardées avec « Toujours ». Affiche le coût par image.
## Moins d'une minute. Code de sortie 1 au premier écart.

var bad := 0


func _initialize() -> void:
	run.call_deferred()


func non(ok: bool, t: String) -> void:
	if not ok:
		bad += 1
		print("ECART ", t)


func wait(n: int) -> void:
	for i in n:
		await physics_frame


## Durée moyenne d'une image (µs), affichage compris.
func cost(n: int) -> float:
	await process_frame
	var t := Time.get_ticks_usec()
	for i in n:
		await process_frame
	return (Time.get_ticks_usec() - t) / float(n)


## Particules nées après t0 à moins de 4 m d'une épave (position et date : début de chaque case, particle_pool.gd).
func near(pool, t0: float, w: Array) -> int:
	var k := 0
	for i in pool.n:
		var o: int = i * pool.STRIDE
		if pool._buf[o + 3] > t0:
			var q := Vector3(pool._buf[o], pool._buf[o + 1], pool._buf[o + 2])
			for c in w:
				if c.global_position.distance_to(q) < 4.0:
					k += 1
					if k < 4:
						print("particule à ", c.to_local(q), " de ", c.type_id, ", endormie ", c.get("asleep"), ", couleur ", pool._buf.slice(o + 12, o + 16), ", vie ", pool._buf[o + 7])
					break
	return k


## Direction d'élan dégagée vers l'épave c (rien sur 8 m derrière la voiture lancée ni sur son chemin), ou zéro.
func elan(c, p) -> Vector3:
	var q := PhysicsShapeQueryParameters3D.new()
	var b := BoxShape3D.new()
	b.size = Vector3(2.6, 1.0, 5.5)
	q.shape = b
	q.exclude = [c.get_rid(), p.get_rid()]
	for i in 12:
		var f: Vector3 = Vector3(c.global_basis.z.x, 0.0, c.global_basis.z.z).normalized().rotated(Vector3.UP, TAU * i / 12.0)
		var libre := true
		for d in [8.5, 6.0, -4.0]:
			q.transform = Transform3D(Basis.looking_at(-f, Vector3.UP), c.global_position - f * d + Vector3.UP * 0.95)
			libre = libre and c.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()
		if libre:
			return f
	return Vector3.ZERO


## Alaska : la glace cède sous cinq voitures.
func glace(m, fx, p, w: Array) -> void:
	var car := load("res://scripts/vehicle/car.gd")
	while m.state != m.State.PLAY:
		await physics_frame
	var x: Array = [p] + w.slice(0, 4)
	var e = x[4]
	e.hp = 0.0
	e.die()
	e.cool()
	for k in 600:
		if e.asleep:
			break
		await physics_frame
	non(e.asleep, "épave non endormie avant la rupture")
	for i in 5:
		var k := 14 + i * 4
		x[i].global_transform = Transform3D(Basis(), Vector3(AlaskaData.TAPE_X + AlaskaData.TAPE_D * k, 0.3, AlaskaData.TAPE_Z[k] + 5.0))
		x[i].linear_velocity = Vector3.ZERO
		x[i].angular_velocity = Vector3.ZERO
		x[i].hold = false
	var dort := [0.0, 0.0, 0.0, 0.0, 0.0]
	for k in 60 * 20:                  # la glace met plusieurs secondes à céder
		await physics_frame
		for i in 5:
			if x[i].drowned and x[i].asleep and dort[i] == 0.0:
				dort[i] = x[i].drown_time()
	var t0: float = fx.smoke.now
	var y := x.map(func(c) -> float: return c.global_position.y)
	await wait(120)
	for i in 5:
		var c = x[i]
		non(not c.alive and c.drowned, "%s encore en jeu" % c.type_id)
		non(c.asleep and dort[i] >= 5.0 and dort[i] < 5.3, "%s : endormie %s à %.1f s" % [c.type_id, c.asleep, dort[i]])
		non(not c.visible and c.freeze and c.global_position.y == y[i] and y[i] < -6.0, "%s : visible %s, figée %s, y %.1f" % [c.type_id, c.visible, c.freeze, y[i]])
		for n: Node in [c] + c.find_children("*", "", true, false):
			non(not n.is_processing() and not n.is_physics_processing(), "%s : %s calcule encore" % [c.type_id, n.name])
	var nb := near(fx.smoke, t0, x) + near(fx.fire, t0, x)
	non(nb == 0, "%d bouffées après le sommeil" % nb)
	non(w[5].visible and not w[5].drowned, "une voiture restée sur la plaine ne doit rien perdre")
	print("GLACE %s : endormies après (s) %s, %d écart(s)" % ["ECHEC" if bad else "OK", str(dort.map(func(v) -> String: return "%.1f" % v)), bad])
	quit(1 if bad else 0)


## Alaska : chute dans le gouffre, puis une voiture qui retombe sur une épave endormie.
func gouffre(m, fx, p, w: Array) -> void:
	var car := load("res://scripts/vehicle/car.gd")
	while m.state != m.State.PLAY:
		await physics_frame
	var x: Array = [p] + w.slice(0, 4)
	var reste = w[5]
	for c in [reste, x[4]]:
		c.hp = 0.0
		c.die()
	await wait(60)
	var g := [Vector2(91.6, -40), Vector2(88.6, -54.5), Vector2(80.5, -65.5), Vector2(66, -76.5), Vector2(90.5, -47)]
	for i in 5:
		x[i].global_position = Vector3(g[i].x, 9.0, g[i].y)
		x[i].linear_velocity = Vector3(3, 0, 0)
		x[i].angular_velocity = Vector3.ZERO
	var dort := [0.0, 0.0, 0.0, 0.0, 0.0]
	for k in 60 * 12:
		await physics_frame
		for i in 5:
			if x[i].asleep and dort[i] == 0.0:
				dort[i] = car.sim_t - x[i].fell_t
	for i in 5:
		var c = x[i]
		non(not c.alive and c.fell_t > 0.0, "%s encore en jeu" % c.type_id)
		non(c.asleep and dort[i] >= 5.0 and dort[i] < 7.5, "%s : endormie %s à %.1f s, vitesse %.2f, lot au repos %s" % [c.type_id, c.asleep, dort[i], c.linear_velocity.length(), c.lot == null or c.lot.settled()])
		non(c.damage._burn_g == 0.0 and not c.damage.is_processing(), "%s brûle encore" % c.type_id)
	non(not reste.asleep and not reste.cold, "une épave hors du gouffre ne doit pas être écourtée")
	await wait(180)
	var t0: float = fx.smoke.now
	await wait(120)
	var nb := near(fx.smoke, t0, x) + near(fx.fire, t0, x)
	non(nb == 0, "%d bouffées sur les épaves endormies" % nb)
	x[2]._sleep(false)
	x[2].global_position = x[1].global_position + Vector3.UP * 3.0
	x[2].linear_velocity = Vector3.DOWN * 8.0
	await wait(60 * 8)
	non(x[1].asleep and x[2].asleep, "pas rendormies après une nouvelle chute")
	print("GOUFFRE %s : endormies après (s) %s, %d écart(s)" % ["ECHEC" if bad else "OK", str(dort.map(func(v) -> String: return "%.1f" % v)), bad])
	quit(1 if bad else 0)


## Téléphone : versions légères en place, dans la limite.
func legeres(w: Array) -> void:
	var cw := load("res://scripts/vehicle/car_wreck.gd")
	cw.slice = 50000
	for k in 9000:
		if w.all(func(c) -> bool: return c.wreck != null and c.wreck.done):
			break
		OS.delay_msec(5)               # le calcul est sur un autre fil : lui laisser le temps réel
		await process_frame
	var l := {}
	var pire := 0.0
	for c in w:
		if c.wreck == null or not c.wreck.done:
			non(false, "%s : pas de version légère" % c.type_id)
			continue
		l[c.type_id] = c.wreck.tris
		pire = maxf(pire, c.wreck.ms)
		if c.wreck.tris > 5000:
			for q in c.wreck._drawn():
				if not c.wreck._light.has(q):
					print("  reste ", c.type_id, " ", q.name, " ", cw._count(q.mesh), " triangles, ", q.mesh.get_surface_count(), " surfaces, ", q.mesh.get_meta_list())
				elif cw._count(c.wreck._light[q]) > 2500:
					print("  lourd ", c.type_id, " ", q.name, " ", cw._count(c.wreck._light[q]))
		non(c.wreck.tris > 1000 and c.wreck.tris <= 5000, "%s : %d triangles" % [c.type_id, c.wreck.tris])
		non(c.figee and c.freeze, "%s : épave non figée" % c.type_id)
	print("triangles par épave ", l, ", calcul le plus long ", snappedf(pire, 1.0), " ms")


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var save := load("res://scripts/core/save_game.gd")
	var qual := load("res://scripts/core/quality.gd")
	save.load_game()
	save.data["quality"] = qual.preset(int(a[2]) if a.size() > 2 else 1)
	save.data["quality"]["dl"] = 5
	var tel := a.has("tel")
	if tel:
		qual._phone_c = 1
		load("res://scripts/vehicle/car_wreck.gd").fil = not a.has("tranches")
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.arena_kind = int(a[0]) if a.size() > 0 else 0
	main.game_mode = a[1] if a.size() > 1 else "classic"
	main.opponents = 5 if tel and a[3] == "tel" else 11      # téléphone : six voitures au plus
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	var m = current_scene
	while m.player == null or m._warming:
		await physics_frame
	var fx = load("res://scripts/fx/fx.gd").inst
	var p = m.player
	var w: Array = m.cars.filter(func(c) -> bool: return c != p)
	for c in m.cars:
		c.ai = null
	await wait(60)
	if a.size() > 3 and a[3] == "gouffre":
		await gouffre(m, fx, p, w)
		return
	if a.size() > 3 and a[3] == "glace":
		await glace(m, fx, p, w)
		return
	p.hold = true                  # le joueur reste sur place, sauf pendant les chocs
	for n in m.arena.get_children():
		if n.get_script() and n.get_script().resource_path.ends_with("/tsunami.gd"):       # Pacific Fury : pas de vague, elle emporterait les épaves du rivage
			n.free()
	if main.arena_kind == 9:       # Alaska : à l'abri en l'air, sinon il peut glisser derrière la rubalise et couler avant les chocs
		p.freeze = true
		p.global_position += Vector3.UP * 30.0
	for c in w:
		for i in 6:
			var an := TAU * i / 6.0 + 0.4
			var q: Vector3 = c.global_transform * Vector3(sin(an) * 0.9, 0.7, cos(an) * 1.8)
			c.hurt(q, 60000.0, null, false, c.mass_kg * 5.0, (c.global_position - q).normalized(), 1.0, 6.0)
		if c.alive:
			c.hp = 0.0
			c.die()
	load("res://scripts/vehicle/car.gd").sim_t += 47.0
	await wait(60 * 13)
	var neuf: bool = "asleep" in p
	non(neuf and w.all(func(c) -> bool: return c.cold), "épaves non éteintes après 60 s")
	await wait(60 * 6)
	var out := w.filter(func(c) -> bool: return neuf and c.asleep)
	non(out.size() == w.size(), "%d épaves endormies sur %d" % [out.size(), w.size()])
	if tel:
		await legeres(w)
	# Aucun nœud de l'épave ne calcule plus.
	var actif := []
	for c in out:
		for n: Node in [c] + c.find_children("*", "", true, false):
			if (n.is_processing() or n.is_physics_processing()) and not actif.has(n.get_class() + " " + n.name):
				actif.append(n.get_class() + " " + n.name)
	non(actif.is_empty(), "nœuds encore actifs : %s" % str(actif))
	var calme := func(c) -> bool:
		return c.sleeping and not c.is_physics_processing() and not c.damage.is_processing() and not c.damage.is_physics_processing() \
			and not c.particles.is_physics_processing() and (c.lot == null or not c.lot.is_processing())
	for c in out:
		if not calme.call(c):
			print("encore active : ", c.type_id, " corps endormi ", c.sleeping, " vitesse ", c.linear_velocity.length(), " haut ", c.global_basis.y.y, " à ", c.global_position)
	non(out.all(calme), "une épave endormie calcule encore")
	non(w.all(func(c) -> bool: return c.model.is_visible_in_tree()), "épave invisible")
	for c in w:
		if neuf and not c.asleep:
			print("éveillée : ", c.type_id, " vitesse ", c.linear_velocity.length(), " rotation ", c.angular_velocity.length(), " à ", c.global_position, ", joueur à ", c.global_position.distance_to(p.global_position), " m")
	p.hp = 100.0                   # le joueur, peut-être touché par une explosion, ne doit pas fumer près d'une épave
	for z in 4:
		p.zd[z] = 0.0
	await wait(180)
	var t0: float = fx.smoke.now
	await wait(120)
	var nb := near(fx.smoke, t0, w) + near(fx.fire, t0, w)
	non(nb == 0, "%d bouffées et flammes en 2 s sur les épaves éteintes" % nb)
	var c1: float = await cost(300)

	# Choc à 14 m/s : même effet en moyenne sur les épaves endormies que sur les mêmes éveillées, et elles se rendorment.
	var moy := {true: [0.0, 0.0, 0.0], false: [0.0, 0.0, 0.0]}
	var nc := 0
	var nx := 5.0 if tel else 6.0
	for c in w:
		await physics_frame
		var xf: Transform3D = c.global_transform
		var f := elan(c, p)
		if f == Vector3.ZERO or nc == int(nx):
			continue
		nc += 1
		# Une fois sur deux l'épave éveillée d'abord : la tôle encaisse moins au second choc.
		for asleep: bool in ([true, false] if tel else [nc % 2 == 0, nc % 2 != 0]):
			if tel and not asleep:
				c.unfix()                  # épave libre, pour comparer les dégâts de la voiture lancée
				await physics_frame
			if c.global_position.distance_to(xf.origin) > 0.1:
				p.freeze = true
				p.global_position += Vector3.UP * 30.0
				c.global_transform = xf
				c.linear_velocity = Vector3.ZERO
				c.angular_velocity = Vector3.ZERO
				await wait(40)
				for k in 16:
					if asleep and neuf and not c.asleep:
						await wait(30)
			elif neuf and not asleep:
				c._sleep(false)
			if neuf:
				non(c.asleep == asleep, "%s : sommeil %s avant le choc, vitesse %.3f, rotation %.3f, lot au repos %s, déplacée de %.2f m" % [c.type_id, c.asleep,
					c.linear_velocity.length(), c.angular_velocity.length(), c.lot == null or c.lot.settled(), c.global_position.distance_to(xf.origin)])
			p.freeze = false
			await physics_frame
			var o: Vector3 = c.global_position
			p.hp = 100.0
			for z in 4:
				c.zd[z] = 0.0
				p.zd[z] = 0.0
			p.global_transform = Transform3D(Basis.looking_at(-f, Vector3.UP), o - f * 7.0 + Vector3.UP * 0.2)
			p.angular_velocity = Vector3.ZERO
			p.linear_velocity = f * 14.0
			p.hold = false
			p.reset_physics_interpolation()
			await wait(45)
			var r: Array = moy[asleep]
			if tel and asleep:
				non(c.asleep and c.figee and c.global_position.distance_to(o) < 0.001 and c.zd.max() == 0.0,
					"%s : épave figée déplacée de %.3f m, dégâts %s, endormie %s" % [c.type_id, c.global_position.distance_to(o), c.zd, c.asleep])
				non((p.global_position - o).dot(f) < 0.0, "la voiture lancée traverse %s" % c.type_id)
			r[0] += c.global_position.distance_to(o) / nx
			r[1] += (c.zd[0] + c.zd[1] + c.zd[2] + c.zd[3]) / nx
			r[2] += (100.0 - p.hp) / nx
	non(nc == int(nx) or tel and nc >= 3, "%d épaves dégagées seulement" % nc)
	print("choc [recul m, dégâts épave, PV perdus] endormies ", moy[true], " éveillées ", moy[false])
	for k in [2] if tel else [0, 1, 2]:
		non(absf(moy[true][k] - moy[false][k]) <= [0.3, 0.45, 0.8][k] * moy[false][k], "choc différent sur les épaves endormies (%d)" % k)
	non(tel or float(moy[true][0]) > 1.0, "les épaves endormies ne bougent pas")
	p.linear_velocity = Vector3.ZERO
	p.hold = true
	for k in 20:
		await wait(60)
		if neuf and k > 3 and w.all(func(c) -> bool: return c.asleep):
			break
	for c in w:
		if neuf and not c.asleep:
			print("éveillée après choc : ", c.type_id, " vitesse ", c.linear_velocity.length(), " rotation ", c.angular_velocity.length(), " lot au repos ", c.lot == null or c.lot.settled(), " à ", c.global_position)
	non(w.all(func(c) -> bool: return neuf and c.asleep), "épaves poussées non rendormies")

	# Pièces au sol : posées, gardées avec « Toujours », retirées à 10 s.
	var n0: int = fx._debris.size()
	await wait(60 * 12)
	non(fx._debris.size() == n0, "« Toujours » : %d pièces au lieu de %d" % [fx._debris.size(), n0])
	if "debris_life" in qual:
		qual.set("debris_life", 10.0)
		non(not fx._debris.is_empty(), "aucune pièce au sol à retirer")
		await wait(60 * 12)
		for d in fx._debris:
			print("pièce restante : ", d["o"].name, " posée ", d["rest"], " depuis ", d.get("t", 0.0), " vitesse ", d["v"], " à ", d["o"].global_position, " roue ", d["wheel"])
		non(fx._debris.is_empty(), "%d pièces encore au sol après 10 s" % fx._debris.size())
	else:
		non(false, "pas de durée de vie des pièces au sol")
	for x in w:
		m.cars.erase(x)
		x.queue_free()
	await wait(10)
	var c2: float = await cost(300)
	print("EPAVES %s : %d/%d endormies, coût par épave %.0f µs par image (scène seule %.0f µs), %d écart(s)" % ["ECHEC" if bad else "OK", out.size(), w.size(), (c1 - c2) / w.size(), c2, bad])
	quit(1 if bad else 0)
