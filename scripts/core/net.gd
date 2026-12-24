extends Node
## Autoload "Net" (étape 8) : multijoueur avec le réseau de Godot (ENet).
##
## Un joueur héberge la partie (serveur), les autres le rejoignent avec son adresse IP.
## Comme dans le jeu web, chaque ordinateur calcule SA voiture (physique, dégâts) et envoie
## son état aux autres 20 fois par seconde ; l'hôte calcule en plus les bots. Les autres
## voitures sont des « pantins » qui suivent l'état reçu (voir Car.remote et Car.net_follow).
## Les objets Nawak (caisses ramassées, objet utilisé) passent par des messages sûrs.
##
## Salon : chaque joueur envoie sa fiche (nom, véhicule, décorations des 3 modes) ; l'hôte
## renvoie la liste à tout le monde avec ses réglages (mode, arène, bots, difficulté).
## Lancement : l'hôte envoie la description du match (game) ; chacun recharge la scène,
## construit l'arène, prévient l'hôte qu'il est prêt, et l'hôte donne le départ.

signal lobby_changed          # liste des joueurs, réglages de l'hôte ou état de connexion
signal message(text: String)  # à afficher (joueur parti, hôte parti...)

const PORT := 7777
const VERSION := 1            # deux versions différentes du jeu ne peuvent pas jouer ensemble
const SEND_HZ := 20.0
const STATE_LEN := 30         # nombres envoyés pour chaque voiture (voir Car.net_state)

## Fiches des joueurs du salon : id réseau -> {n, hc, ty, lv: {mode: {liv, kit, num}}}.
var players := {}
## Réglages de l'hôte : md (mode), ar (arène), bots, df (difficulté).
var cfg := {}
## Match en cours (null hors match) : voir _make_game.
var game: Variant = null
var status := ""              # texte d'état pour le menu
var lobby_ready := false      # « Prêt » affiché dans le salon (rd du jeu web, sans effet sur le lancement)
var go_received := false      # l'hôte a donné le départ
var main: Node                # scène du match (main.gd), pour appliquer les états reçus

var _ready_peers := {}
var _go_wait := 0.0
var _send_t := 0.0
var _credits := {}            # dégâts infligés par une voiture d'un autre ordinateur : indice -> points


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(_on_failed)
	multiplayer.server_disconnected.connect(_on_server_gone)


# ================================================================ connexion

func online() -> bool:
	var p := multiplayer.multiplayer_peer
	return p != null and not (p is OfflineMultiplayerPeer) \
		and p.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED


func connecting() -> bool:
	var p := multiplayer.multiplayer_peer
	return p != null and not (p is OfflineMultiplayerPeer) \
		and p.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTING


func is_host() -> bool:
	return online() and multiplayer.is_server()


func my_id() -> int:
	return multiplayer.get_unique_id()


## Version navigateur (export Web) : pas d'ENet (UDP) dans un navigateur, donc pas de réseau local.
const WEB_MSG := "Le multijoueur en réseau local n'est pas disponible dans le navigateur."


## Pair ENet, ou null s'il n'existe pas (export Web) : créé par son nom de classe pour que ce
## script se compile aussi sans le module ENet.
func _enet() -> MultiplayerPeer:
	if not ClassDB.class_exists("ENetMultiplayerPeer"):
		return null
	return ClassDB.instantiate("ENetMultiplayerPeer") as MultiplayerPeer


## Crée la partie sur cet ordinateur. Renvoie "" ou un message d'erreur.
func host() -> String:
	leave()
	var peer := _enet()
	if peer == null:
		status = WEB_MSG
		lobby_changed.emit()
		return status
	var err: int = peer.create_server(PORT, 19)
	if err != OK:
		status = "Impossible d'héberger (port %d déjà utilisé ?)" % PORT
		lobby_changed.emit()
		return status
	multiplayer.multiplayer_peer = peer
	players = {1: my_info()}
	_read_cfg()
	status = "Partie créée. Les autres joueurs entrent ton adresse IP."
	lobby_changed.emit()
	return ""


## Rejoint la partie hébergée à l'adresse ip.
func join(ip: String) -> String:
	leave()
	ip = ip.strip_edges()
	if ip == "":
		status = "Entre l'adresse IP de l'hôte."
		lobby_changed.emit()
		return status
	var peer := _enet()
	if peer == null:
		status = WEB_MSG
		lobby_changed.emit()
		return status
	var err: int = peer.create_client(ip, PORT)
	if err != OK:
		status = "Adresse invalide : %s" % ip
		lobby_changed.emit()
		return status
	multiplayer.multiplayer_peer = peer
	status = "Connexion à %s…" % ip
	lobby_changed.emit()
	return ""


## Quitte le salon (et la partie en cours).
func leave() -> void:
	if multiplayer.multiplayer_peer and not (multiplayer.multiplayer_peer is OfflineMultiplayerPeer):
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	players = {}
	cfg = {}
	game = null
	status = ""
	lobby_ready = false
	lobby_changed.emit()


## Adresses IP de cet ordinateur sur le réseau local (à donner aux autres joueurs).
static func local_ips() -> PackedStringArray:
	var out := PackedStringArray()
	for a in IP.get_local_addresses():
		if a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254."):
			out.append(a)
	return out


func _on_connected() -> void:
	status = "Connecté. En attente du lancement par l'hôte."
	_hello.rpc_id(1, VERSION, my_info())
	lobby_changed.emit()


func _on_failed() -> void:
	leave()
	status = "Connexion impossible. Vérifie l'adresse IP et que l'hôte a bien créé la partie."
	lobby_changed.emit()


func _on_server_gone() -> void:
	var in_match := game != null
	leave()
	status = "L'hôte a quitté la partie."
	message.emit(status)
	if in_match and main and main.has_method("net_host_left"):
		main.net_host_left()


func _on_peer_connected(_id: int) -> void:
	pass


func _on_peer_disconnected(id: int) -> void:
	var pn: String = (players.get(id, {}) as Dictionary).get("n", "Un joueur")
	players.erase(id)
	if is_host():
		_ready_peers.erase(id)
		_players.rpc(players, cfg)
	if game != null:
		message.emit("%s a quitté la partie" % pn)
		if main and main.has_method("net_peer_left"):
			main.net_peer_left(id)
	lobby_changed.emit()


# ================================================================ salon

## Fiche de ce joueur : nom, casque, véhicule, et sa décoration dans chacun des 3 modes.
func my_info() -> Dictionary:
	var p := SaveGame.profile()
	var ty: String = SaveGame.pref("vehicle")
	var lv := {}
	for md in ["classic", "fury", "nawak"]:
		lv[md] = {"liv": Livery.player(md, ty), "kit": Livery.player_kit(md), "num": int(SaveGame.cust(md)["num"])}
	return {"n": String(p["name"]) if String(p["name"]) != "" else "Pilote", "hc": int(p["helmet"]), "pk": CarPilot.mine(), "ty": ty, "lv": lv,
		"rd": lobby_ready}


## Bouton « Prêt » du salon.
func toggle_ready() -> void:
	lobby_ready = not lobby_ready
	send_info()


## Renvoie la fiche du joueur (après un changement de véhicule ou de garage).
func send_info() -> void:
	if not online():
		return
	if is_host():
		players[1] = my_info()
		_read_cfg()
		_players.rpc(players, cfg)
		lobby_changed.emit()
	else:
		_hello.rpc_id(1, VERSION, my_info())


func _read_cfg() -> void:
	var ar := Arena.valid(int(SaveGame.pref("arena")))
	cfg = {"md": SaveGame.pref("mode"), "ar": ar, "df": SaveGame.pref("difficulty"),
		"bots": clampi(int(SaveGame.pref("mpbots")), 0, max_cars(ar) - 1)}


## Véhicules au plus en multijoueur, bots compris (8, 20 dans le Stade XL, comme le jeu web).
static func max_cars(ar: int) -> int:
	return 20 if ar == Arena.STADE_XL else 8


@rpc("any_peer", "reliable")
func _hello(ver: int, info: Dictionary) -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	if ver != VERSION:
		_refused.rpc_id(id, "Version du jeu différente de celle de l'hôte : mettez le jeu à jour tous les deux.")
		return
	if not players.has(id) and players.size() >= max_cars(int(cfg.get("ar", 0))):
		_refused.rpc_id(id, "La partie est complète.")
		return
	players[id] = _clean_info(info)
	_players.rpc(players, cfg)
	lobby_changed.emit()


@rpc("authority", "reliable")
func _refused(why: String) -> void:
	leave()
	status = why
	lobby_changed.emit()


@rpc("authority", "reliable", "call_local")
func _players(p: Dictionary, c: Dictionary) -> void:
	players = p
	cfg = c
	lobby_changed.emit()


## Les fiches viennent d'autres ordinateurs : on ne garde que des valeurs valides.
static func _clean_info(i: Dictionary) -> Dictionary:
	var ty: String = str(i.get("ty", "x4"))
	if not VehicleTypes.TYPES.has(ty):
		ty = "x4"
	var lv := {}
	var src: Variant = i.get("lv", {})
	for md in ["classic", "fury", "nawak"]:
		var e: Variant = src.get(md, {}) if src is Dictionary else {}
		if not (e is Dictionary):
			e = {}
		var liv: Variant = e.get("liv", {})
		if not (liv is Dictionary):
			liv = {}
		var l := {"base": int(liv.get("base", 0x888888)) & 0xffffff, "t": clampi(int(liv.get("t", 0)), 0, 9),
			"w": clampi(int(liv.get("w", 0)), 0, 2), "c2": int(liv.get("c2", 0)) & 0xffffff, "c3": int(liv.get("c3", 0)) & 0xffffff}
		var sk := str(liv.get("sk", ""))
		if sk != "" and not Shop.skin(sk).is_empty():
			l["sk"] = sk
		var kit: Array = []
		var k0: Variant = e.get("kit", [])
		if k0 is Array:
			for k in k0:
				kit.append(str(k))
		lv[md] = {"liv": l, "kit": kit, "num": clampi(int(e.get("num", 1)), 1, 99)}
	return {"n": str(i.get("n", "Pilote")).left(16), "hc": int(i.get("hc", 0xff6a13)),
		"pk": CarPilot.sane(i.get("pk", {"h": i.get("hc")}), str(i.get("n", ""))), "ty": ty, "lv": lv,
		"rd": bool(i.get("rd", false))}


# ================================================================ lancement du match

## Noms des pilotes du salon dont le véhicule n'est pas admis dans l'arène de l'hôte (Pacific Fury : 4x4 et transmissions intégrales).
func not_allowed() -> Array:
	var ar := Arena.valid(int(cfg.get("ar", SaveGame.pref("arena"))))
	var out: Array = []
	var ids: Array = players.keys()
	ids.sort()
	for id: int in ids:
		var p: Dictionary = players[id]
		if not Shop.allowed(ar, str(p.get("ty", "x4"))):
			out.append(str(p.get("n", "Pilote")).left(14))
	return out


## Hôte : lance le match avec tous les joueurs du salon et des bots. Refusé tant qu'un véhicule n'est pas admis dans
## l'arène : aucun n'est remplacé d'office, le salon dit qui doit changer.
func start_game() -> void:
	if not is_host():
		return
	players[1] = my_info()
	_read_cfg()
	if not not_allowed().is_empty():
		_players.rpc(players, cfg)
		lobby_changed.emit()
		return
	# Arène réservée (Alaska : transmission intégrale) : le match ne part pas tant qu'un joueur a un véhicule refusé.
	var out := refused_players()
	if not out.is_empty():
		status = "%s : véhicule non admis en %s (transmission intégrale obligatoire)." % [", ".join(out), Arena.TITLES[int(cfg["ar"])]]
		lobby_changed.emit()
		return
	_start.rpc(_make_game())


## Noms des joueurs du salon dont le véhicule n'est pas admis dans l'arène de l'hôte (Arena.allows).
func refused_players() -> PackedStringArray:
	var out := PackedStringArray()
	var ar := int(cfg.get("ar", 0))
	for id in players:
		var p: Dictionary = players[id]
		if not Arena.allows(ar, str(p.get("ty", "x4"))):
			out.append(str(p.get("n", "Pilote")))
	return out


func _make_game() -> Dictionary:
	var ids: Array = players.keys()
	ids.sort()                                  # l'hôte (1) en premier
	var md: String = cfg["md"]
	var ar: int = cfg["ar"]
	ids = ids.slice(0, max_cars(ar))
	var nb := mini(int(cfg["bots"]), max_cars(ar) - ids.size())
	var fury := md == "fury"
	var names: Array = (Main.FURY_NAMES if fury else Main.NAMES).duplicate()
	names.shuffle()
	var cols: Array = (Main.FURY_COLORS if fury else (Main.NAWAK_COLORS if md == "nawak" else Main.COLORS)).duplicate()
	cols.shuffle()
	# Les bots aussi : seulement les véhicules admis dans une arène réservée (Pacific Fury : Shop ; Alaska : Arena).
	var types: Array = Shop.allowed_ids(ar) if Shop.arena_restricted(ar) else Arena.allowed_types(ar)
	var bots: Array = []
	for j in nb:
		bots.append({"t": types.pick_random(), "n": names[j % names.size()], "liv": Livery.random(md, int(cols[j % cols.size()])),
			"num": randi_range(2, 98)})
	# Météo et heure de l'hôte, la même pour tous (tirée ici si « Auto »).
	var wx: String = SaveGame.pref("weather")
	if not Weather.KINDS.has(wx):
		wx = (["clear", "clear", "cloudy", "rain", "storm", "fog"] as Array).pick_random()
	var info := {}
	for id in ids:
		info[id] = players[id]
	return {"id": randi(), "md": md, "ar": ar, "df": cfg["df"], "pl": ids, "info": info, "bt": bots,
		"wx": wx, "night": bool(SaveGame.pref("night"))}


@rpc("authority", "reliable", "call_local")
func _start(g: Dictionary) -> void:
	if not (g.get("pl", []) as Array).has(my_id()):
		return                                  # arrivé trop tard pour ce match
	game = g
	lobby_ready = false
	go_received = false
	_ready_peers = {}
	_go_wait = 0.0
	_credits = {}
	main = null
	if get_tree().paused:
		get_tree().paused = false
	Main.skip_menu = true
	get_tree().reload_current_scene.call_deferred()


## Appelé par main.gd quand l'arène et les voitures sont prêtes.
func match_loaded(m: Node) -> void:
	main = m
	if is_host():
		_ready_peers[1] = true
		_check_all_ready()
	else:
		_loaded.rpc_id(1)


@rpc("any_peer", "reliable")
func _loaded() -> void:
	if not multiplayer.is_server():
		return
	_ready_peers[multiplayer.get_remote_sender_id()] = true
	_check_all_ready()


func _check_all_ready() -> void:
	if game == null or go_received:
		return
	var peers := multiplayer.get_peers()
	for id in game["pl"]:
		var connected: bool = id == 1 or peers.has(id)
		if connected and not _ready_peers.has(id):
			return
	_go.rpc()


@rpc("authority", "reliable", "call_local")
func _go() -> void:
	go_received = true


## Fin du match pour cet ordinateur (retour au menu) : les autres perdent sa voiture.
func leave_match() -> void:
	if game == null:
		return
	if online() and main:
		_quit_match.rpc(main.net_my_indices())
	game = null
	main = null


@rpc("any_peer", "reliable")
func _quit_match(idx: PackedInt32Array) -> void:
	if main and main.has_method("net_cars_gone"):
		main.net_cars_gone(idx)


# ================================================================ pendant le match

func _process(dt: float) -> void:
	if game == null or main == null or not online():
		return
	# L'hôte n'attend pas éternellement un ordinateur trop lent : départ au bout de 20 s.
	if is_host() and not go_received:
		_go_wait += dt
		if _go_wait > 20.0:
			_go.rpc()
	_send_t -= dt
	if _send_t > 0.0:
		return
	_send_t = 1.0 / SEND_HZ
	var idx: PackedInt32Array = main.net_my_indices()
	var data := PackedFloat32Array()
	for i in idx:
		data.append_array(main.cars[i].net_state())
	if not idx.is_empty():
		_st.rpc(idx, data)
	if not _credits.is_empty():
		_dealt.rpc(_credits)
		_credits = {}


## États des voitures d'un autre ordinateur (indices dans Main.cars).
@rpc("any_peer", "unreliable_ordered")
func _st(idx: PackedInt32Array, data: PackedFloat32Array) -> void:
	if main == null or data.size() != idx.size() * STATE_LEN:
		return
	var from := multiplayer.get_remote_sender_id()
	for k in idx.size():
		var i := idx[k]
		if i < 0 or i >= main.cars.size() or main.owner_of(i) != from:
			continue
		main.cars[i].net_receive(data.slice(k * STATE_LEN, (k + 1) * STATE_LEN))


## Une voiture de cet ordinateur a abîmé la voiture d'un autre : points de dégâts infligés.
func credit(i: int, pts: float) -> void:
	_credits[i] = float(_credits.get(i, 0.0)) + pts


@rpc("any_peer", "reliable")
func _dealt(c: Dictionary) -> void:
	if main == null:
		return
	for i in c:
		if int(i) >= 0 and int(i) < main.cars.size() and main.owner_of(int(i)) == my_id():
			main.cars[int(i)].dealt += clampf(float(c[i]), 0.0, 500.0)


## Nawak : une voiture de cet ordinateur ramasse une caisse ou utilise son objet.
func send_event(kind: String, a: int, b: String = "") -> void:
	if online() and game != null:
		_ev.rpc(kind, a, b)


@rpc("any_peer", "reliable")
func _ev(kind: String, a: int, b: String) -> void:
	if main and main.has_method("net_event"):
		main.net_event(multiplayer.get_remote_sender_id(), kind, a, b)
