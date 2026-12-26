extends Node
## Autoload "Sound" (étape 7) : tous les sons du jeu, repris de la partie audio du jeu web.
## - moteurs : les 4 enregistrements (V8, 4 et 6 cylindres, diesel) et les familles V12 et 5 cylindres
##   tirées du 6 cylindres, V8 à vilebrequin plat tirée du 4 cylindres (tools/sounds/gen_*.py), découpés par régime,
##   à pleine charge et au lever de pied, mélangés selon le régime (Eng.sset du jeu web) ;
##   5 moteurs entendus à la fois, les plus proches de la caméra ;
## - bruitages : chocs, vitres, pneus, explosions, objets Nawak, tonnerre... (fichiers WAV
##   fabriqués à partir du code du jeu web par tools/sounds/render_sounds.js) ;
## - bruits continus : dérapage, roulement, frottement de tôle, vent, public, pluie ;
## - musique (le morceau rock du jeu web) pendant les matchs.
## Le reste du jeu appelle Sound.crash(...), Sound.glass(...), etc.

const DIR := "res://assets/sounds/sfx/"
const MUSIC_LOOP := 9.2808          # début de la partie qui boucle (après l'intro), en secondes
const VOICES := 5                   # moteurs entendus en même temps
const ONE_SHOTS := 16               # sons ponctuels en même temps

## Morceaux de chaque enregistrement moteur : [régime, pleine charge (1) ou lever de pied (0),
## début, longueur] en échantillons à 22 050 Hz (ENGT du jeu web).
const ENGT := {
	"v8": [[700.0, 1, 0, 18900], [1500.0, 1, 18900, 19404], [2599.98, 1, 38304, 20354], [3900.08, 1, 58658, 19675], [5400.0, 1, 78333, 19600], [700.0, 0, 97933, 18900], [1500.0, 0, 116833, 19404], [2599.98, 0, 136237, 20354], [3900.08, 0, 156591, 19675], [5400.0, 0, 176266, 19600]],
	"i4": [[900.0, 1, 0, 20580], [2100.0, 1, 20580, 20160], [3600.0, 1, 40740, 19845], [5299.95, 1, 60585, 19970], [7299.86, 1, 80555, 19936], [900.0, 0, 100491, 20580], [2100.0, 0, 121071, 20160], [3600.0, 0, 141231, 19845], [5299.95, 0, 161076, 19970], [7299.86, 0, 181046, 19936]],
	"i6": [[800.0, 1, 0, 19845], [1800.0, 1, 19845, 20580], [3000.0, 1, 40425, 19404], [4300.04, 1, 59829, 19691], [5700.02, 1, 79520, 19961], [800.0, 0, 99481, 19845], [1800.0, 0, 119326, 20580], [3000.0, 0, 139906, 19404], [4300.04, 0, 159310, 19691], [5700.02, 0, 179001, 19961]],
	"dsl": [[600.0, 1, 0, 17640], [1099.98, 1, 17640, 19244], [1800.0, 1, 36884, 20580], [2700.0, 1, 57464, 19600], [4000.0, 1, 77064, 19845], [600.0, 0, 96909, 17640], [1099.98, 0, 114549, 19244], [1800.0, 0, 133793, 20580], [2700.0, 0, 154373, 19600], [4000.0, 0, 173973, 19845]],
	"v12": [[849.98, 1, 0, 18678], [2000.0, 1, 18678, 18522], [3500.0, 1, 37200, 16632], [5200.02, 1, 53832, 16283], [7000.0, 1, 70115, 16254], [849.98, 0, 86369, 18678], [2000.0, 0, 105047, 18522], [3500.0, 0, 123569, 16632], [5200.02, 0, 140201, 16283], [7000.0, 0, 156484, 16254]],
	"i5": [[900.0, 1, 0, 17640], [2100.0, 1, 17640, 17640], [3600.0, 1, 35280, 16170], [5200.02, 1, 51450, 16283], [7000.0, 1, 67733, 16254], [900.0, 0, 83987, 17640], [2100.0, 0, 101627, 17640], [3600.0, 0, 119267, 16170], [5200.02, 0, 135437, 16283], [7000.0, 0, 151720, 16254]],
	"f8": [[1000.0, 1, 0, 18522], [2500.06, 1, 18522, 16934], [4200.0, 1, 35456, 17010], [6199.99, 1, 52466, 17071], [8199.8, 1, 69537, 17748], [1000.0, 0, 87285, 18522], [2500.06, 0, 105807, 16934], [4200.0, 0, 122741, 17010], [6199.99, 0, 139751, 17071], [8199.8, 0, 156822, 17748]]
}
## Hauteur du son par véhicule (ENGP du jeu web).
const ENGP := {"aq": 1.0, "hc": 1.02, "cz": 1.0, "u2": 0.96, "o2": 1.08, "rc": 1.07, "ht": 1.02, "g1": 1.09, "p9": 1.04, "s5": 1.06, "e3": 1.06, "w2": 1.03, "d1": 1.05, "a6": 1.08, "o1": 1.03, "o3": 1.12, "o4": 1.0, "o5": 1.0, "o7": 0.95, "o6": 0.97, "o8": 1.02, "ec": 0.99, "wg": 0.93, "sd": 0.94, "pk": 0.96, "x4": 1.0, "jp": 1.0, "rd": 1.0, "tr": 1.0, "dp": 0.93, "bs": 0.97, "tw": 1.04, "mv": 0.97, "ml": 0.92, "ct": 0.95, "sp": 1.1, "mk": 0.9, "mx": 0.91, "cy": 0.98, "rv": 1.0, "tg": 1.03, "x3": 1.04, "rr": 0.95, "dt": 1.02, "mu": 1.25, "my": 1.2, "cp": 1.04, "gt": 0.98, "rm": 0.92, "ji": 1.1, "ra": 1.02, "u1": 1.1, "u3": 0.95, "u4": 0.98, "u5": 1.01, "u6": 0.98, "u7": 0.9, "u8": 0.83}

var sounds_on := true
var music_on := true

## Voitures du match et voiture suivie par la caméra (remplis par main.gd).
var cars: Array = []
var focus: Car
## true dans les menus : pas de moteurs ni de bruits de conduite.
var quiet := true
## Pluie (0 à 1), réglée par la météo.
var rain := 0.0

var _streams := {}
var _gains := {}
var _shots: Array[AudioStreamPlayer3D] = []
var _shot_i := 0
var _follow := {}                   # lecteur -> nœud à suivre (lance-flammes)
var _flat: Array[AudioStreamPlayer] = []
var _flat_i := 0
var _loops := {}
var _loop_v := {}
var _music: AudioStreamPlayer
var _eng_streams := {}
## Morceaux des enregistrements moteur, en boucle, créés une fois pour toutes :
## famille -> [[flux, début du morceau dans le flux (échantillons)], ...] (dans l'ordre d'ENGT).
var _eng_segs := {}
var _voices: Array[Dictionary] = []
var _pick_t := 0.0
var _scr := 0.0
var _crowd_t := 0.0
var _crowd_hi := 0.0
var _cheer_k := 0.0
var _crash_times: Array[float] = []
var _last_gear := 0
var _last_thr := 0.0
var _now := 0.0


func _ready() -> void:
	_setup_buses()
	for f: String in ENGT:
		_eng_streams[f] = load("res://assets/sounds/eng_%s.wav" % f)
		_eng_segs[f] = _cut_engine(f)
	var gj := FileAccess.get_file_as_string(DIR + "gains.json")
	var g: Variant = JSON.parse_string(gj) if gj != "" else null
	if g is Dictionary:
		_gains = g
	for i in ONE_SHOTS:
		var p := AudioStreamPlayer3D.new()
		p.bus = "Sfx"
		p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		p.panning_strength = 0.8
		p.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
		add_child(p)
		_shots.append(p)
	for i in 4:
		var p := AudioStreamPlayer.new()
		p.bus = "Sfx"
		add_child(p)
		_flat.append(p)
	for n in ["skid", "squeal", "roll", "scrape", "wind", "crowd", "crowd2", "rain"]:
		var st: AudioStreamWAV = _stream("loop_" + n).duplicate()
		st.loop_mode = AudioStreamWAV.LOOP_FORWARD
		st.loop_begin = 0
		st.loop_end = int(st.get_length() * st.mix_rate)
		var p := AudioStreamPlayer.new()
		p.stream = st
		p.bus = "Sfx"
		p.volume_db = -80.0
		add_child(p)
		_loops[n] = p
		_loop_v[n] = 0.0
	_music = AudioStreamPlayer.new()
	var ms: AudioStreamOggVorbis = load("res://assets/sounds/music.ogg")
	ms.loop = true
	ms.loop_offset = MUSIC_LOOP
	_music.stream = ms
	_music.bus = "Music"
	add_child(_music)
	for i in VOICES:
		var v := {"car": null, "fam": "", "ld": 0.0, "vol": 0.0, "src": {}, "free": []}
		for k in 6:
			var p := AudioStreamPlayer3D.new()
			p.bus = "Sfx"
			p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
			p.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
			add_child(p)
			(v["free"] as Array).append(p)
		_voices.append(v)
	SaveGame.load_game()
	set_sounds(bool(SaveGame.pref("sounds")))
	set_music(bool(SaveGame.pref("music")))


## Bus « Sfx » (compresseur, comme le jeu web) et « Musique », limiteur sur la sortie.
func _setup_buses() -> void:
	if AudioServer.get_bus_index("Sfx") >= 0:
		return
	AudioServer.add_bus()
	var s := AudioServer.bus_count - 1
	AudioServer.set_bus_name(s, "Sfx")
	AudioServer.set_bus_volume_db(s, linear_to_db(0.8))
	var comp := AudioEffectCompressor.new()
	comp.threshold = -16.0
	comp.ratio = 3.0
	comp.attack_us = 4000.0
	comp.release_ms = 250.0
	AudioServer.add_bus_effect(s, comp)
	AudioServer.add_bus()
	var m := AudioServer.bus_count - 1
	AudioServer.set_bus_name(m, "Music")
	var lim := AudioEffectHardLimiter.new()
	lim.ceiling_db = -1.0
	AudioServer.add_bus_effect(0, lim)


func set_sounds(on: bool) -> void:
	sounds_on = on
	AudioServer.set_bus_mute(AudioServer.get_bus_index("Sfx"), not on)


func set_music(on: bool) -> void:
	music_on = on
	AudioServer.set_bus_mute(AudioServer.get_bus_index("Music"), not on)


## Début d'un match : musique et bruits de conduite.
func match_start(p_cars: Array, p_focus: Car) -> void:
	cars = p_cars
	focus = p_focus
	quiet = false
	if not _music.playing:
		_music.play()


## Retour au menu : silence des moteurs et de la musique.
func match_end(stop_music := true) -> void:
	cars = []
	focus = null
	quiet = true
	rain = 0.0
	# Les lecteurs appartiennent à l'autoload, pas à la scène qui vient de sortir.
	for shot in _shots:
		shot.stop()
	_follow.clear()
	for shot in _flat:
		shot.stop()
	_last_gear = 0
	_last_thr = 0.0
	_pick_t = 0.0
	_scr = 0.0
	_crash_times.clear()
	if stop_music:
		_music.stop()
	for v in _voices:
		_release(v)


## Découpe l'enregistrement moteur fam en ses 10 morceaux (un flux en boucle chacun). Avant,
## chaque changement de régime rejouait une nouvelle copie de l'enregistrement entier : dans le
## navigateur, chaque copie restait en mémoire (environ 3 Mo), jusqu'au plantage de l'iPhone.
func _cut_engine(fam: String) -> Array:
	var src: AudioStreamWAV = _eng_streams[fam]
	var pcm := src.format == AudioStreamWAV.FORMAT_16_BITS and not src.stereo
	var out := []
	for q: Array in ENGT[fam]:
		var a := int(q[2])
		var n := int(q[3])
		var st: AudioStreamWAV
		if pcm:
			st = AudioStreamWAV.new()
			st.format = AudioStreamWAV.FORMAT_16_BITS
			st.mix_rate = src.mix_rate
			st.stereo = false
			st.data = src.data.slice(a * 2, (a + n) * 2)
			st.loop_begin = 0
			st.loop_end = n
		else:
			# Fichier compressé à l'import : copie entière, bornée par la boucle (une par morceau).
			st = src.duplicate()
			st.loop_begin = a
			st.loop_end = a + n
		st.loop_mode = AudioStreamWAV.LOOP_FORWARD
		out.append([st, 0 if pcm else a])
	return out


func _stream(n: String) -> AudioStream:
	if not _streams.has(n):
		_streams[n] = load(DIR + n + ".wav")
	return _streams[n]


static func _cam_pos() -> Vector3:
	var vp := Engine.get_main_loop() as SceneTree
	var cam := vp.root.get_viewport().get_camera_3d() if vp else null
	return cam.global_position if cam else Vector3.ZERO


## Volume selon la distance à la caméra (spatial() du jeu web).
static func _dist_vol(pos: Vector3) -> float:
	var cp := _cam_pos()
	var d := Vector2(pos.x - cp.x, pos.z - cp.z).length()
	return clampf(14.0 / (d + 10.0), 0.0, 1.0)


## Joue un son à un endroit. v = volume (0 à 1, avant la distance).
func play_at(n: String, pos: Vector3, v: float, pitch := 1.0, follow: Node3D = null) -> void:
	if not sounds_on:
		return
	var vol := v * _dist_vol(pos)
	if vol < 0.01:
		return
	var p := _shots[_shot_i]
	_shot_i = (_shot_i + 1) % _shots.size()
	p.stream = _stream(n)
	p.global_position = pos
	p.volume_db = linear_to_db(vol) + float(_gains.get(n, 0.0))
	p.pitch_scale = pitch
	p.play()
	if follow:
		_follow[p] = follow
	else:
		_follow.erase(p)


## Son sans position (bips, klaxon de départ, tonnerre).
func play_flat(n: String, v := 1.0) -> void:
	if not sounds_on:
		return
	var p := _flat[_flat_i]
	_flat_i = (_flat_i + 1) % _flat.size()
	p.stream = _stream(n)
	p.volume_db = linear_to_db(v) + float(_gains.get(n, 0.0))
	p.play()


# ---------------------------------------------------------------- bruitages (crash, glassSnd... du jeu web)

## Choc : I0 = force (vitesse d'impact en m/s environ), heavy = gros véhicule ou mur.
func crash(I0: float, pos: Vector3, heavy: bool) -> void:
	if _now - (_crash_times[-1] if not _crash_times.is_empty() else -1.0) < 0.035:
		return
	_crash_times = _crash_times.filter(func(t: float) -> bool: return t > _now - 0.3)
	if _crash_times.size() >= 4:
		return
	var I := clampf(I0 / 13.0, 0.0, 1.15)
	if _dist_vol(pos) * (0.18 + 0.82 * I) < 0.03:
		return
	_crash_times.append(_now)
	# Trois enregistrements (forces 3, 7 et 13) : on prend le plus proche et on ajuste le volume.
	var tier := 1 if I0 < 5.0 else (2 if I0 < 10.0 else 3)
	var it: float = [3.0, 7.0, 13.0][tier - 1] / 13.0
	var v := (0.18 + 0.82 * minf(I, 1.0)) / (0.18 + 0.82 * it)
	play_at(("crash_heavy_%d" if heavy else "crash_%d") % tier, pos, v, randf_range(0.93, 1.07))
	if I > 0.72:
		cheer(I)


func glass(pos: Vector3) -> void:
	play_at("glass", pos, 1.0, randf_range(0.9, 1.1))


## Pièce de tôle arrachée : claquement métallique plus aigu qu'un choc, d'autant plus fort que
## k (0 à 1,5) est grand ; sans les cris du public ni la limite des chocs.
func tear(pos: Vector3, k: float) -> void:
	play_at("crash_2" if k > 0.8 else "crash_1", pos, clampf(0.3 + 0.4 * k, 0.3, 0.9), randf_range(1.15, 1.5))


func pop(pos: Vector3) -> void:
	play_at("pop", pos, 1.0, randf_range(0.9, 1.1))


func boom(pos: Vector3) -> void:
	play_at("boom", pos, 2.2)


func beep(fr: int) -> void:
	play_flat("beep_%d" % fr)


func horn() -> void:
	play_flat("horn")


## Pacific Fury : sirène d'alerte au tsunami, puis grondement de la vague qui déferle.
func siren() -> void:
	play_flat("siren")


func wave() -> void:
	play_flat("wave")


func thunder() -> void:
	get_tree().create_timer(randf_range(0.4, 2.2), false).timeout.connect(func() -> void: play_flat("thunder"))


## Le public crie plus fort un moment (cheer du jeu web).
func cheer(I: float) -> void:
	_cheer_k = maxf(_cheer_k, 0.05 + 0.24 * minf(I, 1.2))
	_crowd_hi = 0.9


# ---------------------------------------------------------------- mise à jour

func _process(dt: float) -> void:
	_now += dt
	for p: AudioStreamPlayer3D in _follow.keys():
		var n: Variant = _follow[p]
		if not is_instance_valid(n) or not n.is_inside_tree():
			p.stop()
			_follow.erase(p)
		elif not p.playing:
			_follow.erase(p)
		else:
			p.global_position = n.global_position
	_update_engines(dt)
	_update_loops(dt)


func _update_loops(dt: float) -> void:
	var f := focus if (is_instance_valid(focus) and focus.is_inside_tree() and not quiet) else null
	var sk := 0.0
	var sq := 0.0
	var rl := 0.0
	var wd := 0.0
	if f:
		var sp := Vector2(f.linear_velocity.x, f.linear_velocity.z).length()
		var sl := maxf(absf(f.slip_r) - 1.2, 0.0) / 6.0 + f.spin * 0.4
		sk = clampf(sl, 0.0, 1.0) * (1.0 - f.mud * 0.75) * 0.45
		sq = clampf(sl, 0.0, 1.0) * f.mud * 0.6
		rl = clampf(sp / 14.0, 0.0, 1.0) * (0.15 + f.mud * 0.45)
		wd = pow(clampf(sp / 28.0, 0.0, 1.0), 2.0) * 0.25
		# Changement de rapport et pétarade au lever de pied (petits 4 cylindres à essence).
		if f.gear > _last_gear and _last_gear > 0 and f.alive:
			play_flat("shift")
		var t: Dictionary = VehicleTypes.TYPES[f.type_id]
		if _last_thr > 0.8 and f.in_thr < 0.1 and f.rpm > f.red * 0.68 and int(t["cyl"]) == 4 \
				and not t.get("diesel", false) and not t.get("ev", false) and f.alive:
			pop(f.global_position)
		_last_gear = f.gear
		_last_thr = f.in_thr
	_scr *= exp(-dt * 12.0)
	_crowd_t += dt
	_crowd_hi -= dt
	if _crowd_hi <= 0.0:
		_cheer_k = lerpf(_cheer_k, 0.05, 1.0 - exp(-dt / 0.9))
	var crowd := maxf(_cheer_k, 0.05) + 0.016 * sin(_crowd_t * TAU * 0.21)
	_set_loop("skid", sk, 0.05, dt)
	_set_loop("squeal", sq, 0.05, dt)
	_set_loop("roll", rl, 0.08, dt)
	_set_loop("wind", wd, 0.1, dt)
	_set_loop("scrape", clampf((_scr - 1.0) / 7.0, 0.0, 1.0) * 0.4, 0.04, dt)
	_set_loop("crowd", crowd, 0.12, dt)
	_set_loop("crowd2", 0.035, 0.12, dt)
	_set_loop("rain", rain * 0.16, 0.4, dt)
	# Cri du public : le bruit monte dans les aigus (filtre 760 -> 1150 Hz du jeu web).
	(_loops["crowd"] as AudioStreamPlayer).pitch_scale = lerpf(1.0, 1.5, clampf((_cheer_k - 0.05) / 0.2, 0.0, 1.0))


## Frottement de tôle : vitesse de glissement contre un mur ou une voiture (AU.scr du jeu web).
func scrape(v: float) -> void:
	_scr = maxf(_scr, v)


func _set_loop(n: String, target: float, tau: float, dt: float) -> void:
	var v: float = _loop_v[n]
	v += (target - v) * (1.0 - exp(-dt / tau))
	_loop_v[n] = v
	var p: AudioStreamPlayer = _loops[n]
	if v < 0.002:
		if p.playing:
			p.stop()
		return
	if not p.playing and sounds_on:
		p.play(randf() * 2.5)
	p.volume_db = linear_to_db(v) + float(_gains.get("loop_" + n, 0.0))


# ---------------------------------------------------------------- moteurs (Eng du jeu web)

static func _family(t: Dictionary) -> String:
	if t.get("diesel", false):
		return "dsl"
	if t.get("fp", false):      # V8 à vilebrequin plat (cz)
		return "f8"
	return {12: "v12", 8: "v8", 6: "i6", 5: "i5"}.get(int(t["cyl"]), "i4")


func _update_engines(dt: float) -> void:
	var cp := _cam_pos()
	_pick_t -= dt
	if _pick_t <= 0.0:
		_pick_t = 0.25
		var want: Array = []
		if not quiet:
			var l: Array = []
			for c: Variant in cars:
				if is_instance_valid(c) and c.is_inside_tree() and (c.alive or c.rpm > 90.0):
					l.append([c, -1.0 if c == focus else cp.distance_to(c.global_position)])
			l.sort_custom(func(a: Array, b: Array) -> bool: return a[1] < b[1])
			for i in mini(l.size(), VOICES):
				want.append(l[i][0])
		for v in _voices:
			if not is_instance_valid(v["car"]) or not want.has(v["car"]):
				_release(v)
		for c in want:
			var has := false
			for v in _voices:
				if v["car"] == c:
					has = true
			if not has:
				for v in _voices:
					if v["car"] == null:
						v["car"] = c
						break
	for v in _voices:
		var ref: Variant = v["car"]
		if not is_instance_valid(ref) or not ref.is_inside_tree():
			v["car"] = null
			_fade_all(v, dt)
			continue
		var c: Car = ref
		var d := Vector2(c.global_position.x - cp.x, c.global_position.z - cp.z).length()
		var vol := 1.0 if c == focus else clampf(10.0 / (d + 6.0), 0.0, 0.8) * 0.75
		if c.mis_t > 0.0:
			vol *= 0.3
		_engine_set(v, c, vol, dt)


func _release(v: Dictionary) -> void:
	v["car"] = null
	for p: AudioStreamPlayer3D in (v["src"] as Dictionary).values():
		p.stop()
		(v["free"] as Array).append(p)
	(v["src"] as Dictionary).clear()
	v["vol"] = 0.0


func _fade_all(v: Dictionary, dt: float) -> void:
	var src: Dictionary = v["src"]
	if src.is_empty():
		return
	v["vol"] = float(v["vol"]) * exp(-dt / 0.06)
	if float(v["vol"]) < 0.002:
		_release(v)
		return
	for k in src:
		var p: AudioStreamPlayer3D = src[k]
		p.volume_db = linear_to_db(maxf(db_to_linear(p.volume_db) * exp(-dt / 0.06), 1e-5))


## Mélange des 4 morceaux autour du régime : 2 à pleine charge, 2 au lever de pied (sset du jeu web).
func _engine_set(v: Dictionary, c: Car, vol: float, dt: float) -> void:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var fam := _family(t)
	if fam != v["fam"]:
		for p: AudioStreamPlayer3D in (v["src"] as Dictionary).values():
			p.stop()
			(v["free"] as Array).append(p)
		(v["src"] as Dictionary).clear()
		v["fam"] = fam
	var segs: Array = ENGT[fam]
	var on: Array = segs.slice(0, 5)
	var off: Array = segs.slice(5, 10)
	var rs := maxf(c.rpm, 200.0) * float(ENGP.get(c.type_id, 1.0))
	var i := 0
	while i < on.size() - 2 and rs > float(on[i + 1][0]):
		i += 1
	var w := clampf((rs - float(on[i][0])) / (float(on[i + 1][0]) - float(on[i][0])), 0.0, 1.0)
	v["ld"] = float(v["ld"]) + (clampf(c.engine_load, 0.0, 1.0) - float(v["ld"])) * minf(1.0, 0.2 * dt * 60.0)
	var lo := sqrt(float(v["ld"]))
	var lf := sqrt(1.0 - float(v["ld"]))
	var a := cos(w * PI * 0.5)
	var b := sin(w * PI * 0.5)
	var want := {i: a * lo, i + 1: b * lo, 5 + i: a * lf, 6 + i: b * lf}
	var target := vol * 0.95 if c.rpm > 80.0 else 0.0
	v["vol"] = float(v["vol"]) + (target - float(v["vol"])) * (1.0 - exp(-dt / 0.06))
	var src: Dictionary = v["src"]
	var free: Array = v["free"]
	var focus_car := c == focus
	# Morceaux qui ne servent plus : coupés en fondu.
	for k in src.keys():
		if not want.has(k):
			var p: AudioStreamPlayer3D = src[k]
			var g := db_to_linear(p.volume_db) * exp(-dt / 0.04)
			if g < 0.003:
				p.stop()
				src.erase(k)
				free.append(p)
			else:
				p.volume_db = linear_to_db(g)
				p.global_position = c.global_position
	for k in want:
		var q: Array = segs[k]
		var p: AudioStreamPlayer3D = src.get(k)
		if p == null:
			if free.is_empty():
				continue
			p = free.pop_back()
			var seg: Array = _eng_segs[fam][k]
			if p.stream != seg[0]:
				p.stream = seg[0]
			p.volume_db = -60.0
			p.pitch_scale = clampf(rs / float(q[0]), 0.5, 2.0)
			p.global_position = c.global_position
			if sounds_on:
				p.play((float(seg[1]) + randf() * float(q[3]) * 0.9) / 22050.0)
			src[k] = p
		p.global_position = c.global_position
		p.panning_strength = 0.15 if focus_car else 0.8
		p.pitch_scale = lerpf(p.pitch_scale, clampf(rs / float(q[0]), 0.5, 2.0), 1.0 - exp(-dt / 0.025))
		var g0 := db_to_linear(p.volume_db)
		var g1 := float(want[k]) * float(v["vol"])
		p.volume_db = linear_to_db(maxf(g0 + (g1 - g0) * (1.0 - exp(-dt / 0.035)), 1e-5))
