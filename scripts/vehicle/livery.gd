class_name Livery
extends RefCounted
## Décoration d'un véhicule (étape 6), reprise de mkLiv / playerLiv / Car.build du jeu web.
## Une décoration est un dictionnaire :
##   base : couleur de carrosserie ; t : décoration (0 unie, 1 double bande, 2 bande centrale,
##   3 bande latérale, 4 deux tons, 5 damier, 9 Fury) ; c2, c3 : couleurs de la déco et du liseré ;
##   w : peinture de guerre Fury (0 rouille seule, 1 bande, 2 griffures) ; sk : skin ("" = aucun).
##   f : finition de la peinture (Shop.FINISHES ; absente : celle des couleurs gratuites du mode) ;
##   t2 : second ton de la finition (nacre, candy, caméléon).

## Largeurs des bandes de chaque décoration (uL du jeu web), en fonction de la largeur W.
static func _lu(t: int, W: float, w: int) -> Vector4:
	match t:
		1: return Vector4(1, W * 0.045, W * 0.1, 0.03)
		2: return Vector4(2, W * 0.13, 0, 0.035)
		3: return Vector4(3, 0.15, 0.05, 0.03)
		4: return Vector4(4, 0.5, 0, 0.035)
		5: return Vector4(5, 0.13, 0, 0)
		9: return Vector4(9, w, 0, 0)
	return Vector4.ZERO


static func _lum(c: int) -> float:
	return (((c >> 16) & 255) * 0.3 + ((c >> 8) & 255) * 0.59 + (c & 255) * 0.11) / 255.0


## Décoration au hasard pour un adversaire (mkLiv).
static func random(mode: String, base: int) -> Dictionary:
	if mode != "fury" and randf() < 0.22:
		var pool := Shop.SKINS.filter(func(s: Dictionary) -> bool: return not s.has("cat"))
		var s: Dictionary = pool.pick_random()
		return {"base": s["base"], "t": 0, "c2": 0, "c3": 0, "sk": s["id"]}
	if mode == "fury":
		return {"base": base, "t": 9, "w": [0, 1, 2, 2].pick_random(), "c2": [0x141210, 0x141210, 0xe8e0cc, 0x8f1d14].pick_random(), "c3": 0}
	var c2: int = [0x161412, 0xb3261e, 0x1d4f9c].pick_random() if _lum(base) > 0.42 else [0xf3ead8, 0xf2c418, 0xf3ead8].pick_random()
	var c3: int = [0xb3261e, 0x161412].pick_random() if _lum(c2) > 0.42 else [0xf3ead8, 0xf2c418].pick_random()
	return {"base": base, "t": [1, 1, 2, 3, 3, 4, 5].pick_random(), "c2": c2, "c3": c3}


## Décoration du joueur d'après le garage (playerLiv) : ce qui n'est pas acheté est ignoré.
static func player(mode: String, type_id: String) -> Dictionary:
	var c := SaveGame.cust(mode, type_id)
	var base: int = c["base"]
	if Shop.premium_name(mode, base) != "" and not SaveGame.owns("col:%d" % base):
		base = int(VehicleTypes.REAL[type_id].get("col", Shop.DEFAULT[mode]["base"]))
	var sk: String = c.get("sk", "")
	if mode != "fury" and sk != "" and SaveGame.owns("sk:" + sk):
		var s := Shop.skin(sk)
		if not s.is_empty() and (not s.has("cat") or s["cat"] == VehicleTypes.TYPES[type_id]["cat"]):
			return {"base": s["base"], "t": 0, "c2": 0, "c3": 0, "sk": sk}
	var fin := Shop.finish(mode, base, type_id)
	if mode == "fury":
		return {"base": base, "t": 9, "w": c["w"], "c2": c["c2"], "c3": 0, "f": fin[0], "t2": fin[1]}
	# Livrée d'origine (clé « band » : bas, haut en mètres réels, couleur) : gardée tant que le joueur garde la couleur
	# d'origine et n'a pas choisi de motif.
	var own: Dictionary = VehicleTypes.REAL[type_id]
	var raw: Variant = SaveGame.data["cust"].get(mode)
	if own.has("band") and base == int(own["col"]) and int((raw as Dictionary).get("t", 0) if raw is Dictionary else 0) == 0:
		return {"base": base, "t": 6, "c2": own["band"][2], "c3": 0, "f": fin[0], "t2": fin[1]}
	return {"base": base, "t": c["t"], "c2": c["c2"], "c3": c["c3"], "f": fin[0], "t2": fin[1]}


## Équipements achetés et choisis par le joueur pour ce mode.
static func player_kit(mode: String) -> Array:
	return (SaveGame.cust(mode)["kit"] as Array).filter(func(id: String) -> bool: return SaveGame.owns(id))


## Teinte d'une livrée en jeu : 14 % vers son gris, en linéaire (LC du jeu web). Une peinture réelle n'a jamais la
## saturation d'un nuancier ; les pastilles du menu gardent la couleur choisie.
static func tone(c: Color) -> Color:
	var l := c.srgb_to_linear()
	var g := 0.2126 * l.r + 0.7152 * l.g + 0.0722 * l.b
	return Color(lerpf(l.r, g, 0.14), lerpf(l.g, g, 0.14), lerpf(l.b, g, 0.14), c.a).linear_to_srgb()


## Applique la décoration et le numéro (0 = sans) au matériau de carrosserie de la voiture.
## road : salissure de route en bas de caisse (faux pour la voiture du menu).
static func apply(car: Car, liv: Dictionary, num: int, road := true) -> void:
	var p := car.damage.paint
	# Salissure de route en bas de caisse, en partie seulement (uDr.w du jeu web) : la voiture du menu reste propre.
	p.set_shader_parameter("grime", 0.24 if road else 0.0)
	if car.arena != null and car.arena.kind == Arena.ALASKA:      # Alaska : neige collée, dès le départ (voir car.gd)
		p.set_shader_parameter("dirt_col", Vector3(0.80, 0.85, 0.93))
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var m: Dictionary = VehicleTypes.meta(car.type_id)
	var W: float = t["W"]
	var L: float = t["L"]
	var rd: float = t["ride"]
	var H: float = t["H"]
	var lt: int = liv.get("t", 0)
	p.set_shader_parameter("paint_color", tone(Shop.color(liv["base"])))
	car.paint_color = tone(Shop.color(liv["base"]))
	finish(p, int(liv.get("f", Shop.free_finish("fury" if car.fury else "classic"))), int(liv.get("t2", 0)), car.fury)
	if lt == 9:
		p.set_shader_parameter("war_style", int(liv.get("w", 0)))
		p.set_shader_parameter("war_color", tone(Shop.color(liv.get("c2", 0))))
	else:
		p.set_shader_parameter("liv_t", lt)
		var u := _lu(lt, W, 0)
		if lt == 6 and t.has("band"):
			u = Vector4(6, float(t["band"][0]) * VehicleTypes.SCALE, float(t["band"][1]) * VehicleTypes.SCALE, 0)
		p.set_shader_parameter("liv_u", u)
		p.set_shader_parameter("liv_c2", tone(Shop.color(liv.get("c2", 0))))
		p.set_shader_parameter("liv_c3", tone(Shop.color(liv.get("c3", 0))))
	var l2: Array = m.get("L2", [W * 0.5, rd, rd + H])
	p.set_shader_parameter("liv_l2", Vector3(l2[0], l2[1], l2[2]))
	var sk: String = liv.get("sk", "")
	p.set_shader_parameter("skin_on", sk != "")
	if sk != "":
		p.set_shader_parameter("skin_tex", LiveryArt.skin(sk, car.type_id))
		p.set_shader_parameter("skin_rect", Vector4(-L * 0.5, L * 0.5, rd, rd + H + float(t["cabH"])))
		p.set_shader_parameter("skin_dir", Shop.skin(sk).get("dir", false))
	# Gyrophares des skins (pour toutes les voitures, comme le jeu web). Plus de numéro sur le toit :
	# le numéro de course n'est peint que sur les portières.
	CarExtras.skin_bar(car, sk)
	if sk == "mixer":
		CarExtras.mixer(car)
	# Numéro sur les portières (pas en Fury ni avec un skin, comme le jeu web).
	var show_num := num > 0 and lt != 9 and sk == "" and m.has("door")
	p.set_shader_parameter("num", num if show_num else 0)
	if show_num:
		var d: Array = m["door"]
		p.set_shader_parameter("door", door_fit(car, Vector3(d[0], d[1], d[2])))
		p.set_shader_parameter("digits", LiveryArt.digits())


## Rond du numéro (z, y, rayon ; repère du modèle) ramené dans la découpe de la portière qui le porte (panneau « door »
## de CarDamage), à 3 cm des bords : la cote du modèle (milieu du flanc, 84 % de sa hauteur) débordait de quelques
## centimètres sur le bas de caisse ou l'aile de plusieurs véhicules. Sans portière découpée sous le rond, ou si elle
## est trop petite (rayon < 15 cm), la cote du modèle reste. Même calcul dans le jeu web (Car, uDoor).
static func door_fit(car: Car, d: Vector3) -> Vector3:
	const M := 0.03
	for pp in car.damage._parts:
		if not pp.get("panel", false) or not pp.has("lo") or pp["lo"]["k"] != "door" or not pp.has("box"):
			continue
		var b: AABB = pp["box"]
		if d.x <= b.position.z or d.x >= b.end.z:
			continue
		var r := minf(d.z, minf(b.size.y, b.size.z) * 0.5 - M)
		if r < 0.15:
			return d
		return Vector3(clampf(d.x, b.position.z + r + M, b.end.z - r - M), clampf(d.y, b.position.y + r + M, b.end.y - r - M), r)
	return d


## Rugosité de la tôle : en Low, sans couche de vernis, elle baisse pour garder le reflet net du vernis (LQR du jeu web).
static func _rgh(f: Dictionary, low: bool) -> float:
	return maxf(0.12, float(f["r"]) * 0.38) if low and float(f["c"]) > 0.5 else float(f["r"])


## Pose une finition (Shop.FINISHES) sur le matériau de carrosserie : métal, rugosité, vernis,
## paillettes et second ton. Low : ni vernis, ni paillettes, ni second ton (pas de lecture de plus) ;
## Standard : vernis ; High et plus : paillettes et second ton. Le caisson (cargo, teinte tint) garde
## les réglages de la Vernie (Patinée en Fury). Les faux reflets du rendu Compatibilité suivent le vernis
## de la finition : nets sur le vernis, flous sur la satinée, nuls sur la mate (env_fin).
static func finish(p: ShaderMaterial, fid: int, t2: int, fury: bool) -> void:
	var f: Dictionary = Shop.FINISHES[clampi(fid, 0, Shop.FINISHES.size() - 1)]
	var low := Quality.level() == 0
	var cf: Dictionary = Shop.FINISHES[Shop.PATINEE if fury else Shop.VERNIE]
	p.set_shader_parameter("paint_metallic", f["m"])
	p.set_shader_parameter("paint_roughness", _rgh(f, low))
	p.set_shader_parameter("uni", 0.66 if float(f["m"]) < 0.1 and float(f["c"]) > 0.5 else 1.0)
	p.set_shader_parameter("clearcoat_amount", 0.0 if low else float(f["c"]))
	p.set_shader_parameter("coat_rough", f["cr"])
	p.set_shader_parameter("env_fin", Vector2(f["es"], f["eb"]))
	p.set_shader_parameter("flake", f["fl"])
	p.set_shader_parameter("fin_shift", Vector2(f["s"], f["e"]) if t2 != 0 else Vector2.ZERO)
	p.set_shader_parameter("tone2", tone(Shop.color(t2)))
	p.set_shader_parameter("cargo_fin", Vector4(cf["m"], _rgh(cf, low), 0.0 if low else minf(float(cf["c"]), float(f["c"])), cf["fl"]))
