class_name MainMenu
extends Control
## Menus du jeu : accueil, Jouer en trois étapes (arène avec aperçus, véhicule, départ),
## Garage (peinture, déco, équipements, skins et boutique, un onglet à la fois), Pilote,
## Multijoueur, Paramètres. Charte du jeu web (UiTheme) : brun sombre, crème, un seul orange,
## Anton et Barlow Condensed.
## Mise en page : paysage (panneau sur le côté) ou portrait (empilé), recalculée à chaque
## changement de taille ; ce qui ne tient pas défile à l'intérieur de son cadre, rien ne sort
## de l'écran. Sur les écrans Véhicule, Départ et Garage, une zone vide (« scène », stage_rect)
## laisse voir le vrai véhicule 3D, que la caméra du menu cadre dedans (main.gd).
## Tous les choix sont enregistrés (SaveGame).
## Raccourcis : Entrée = étape suivante / lancer le match, Échap = retour.

signal start
signal showroom_changed       # mode, véhicule ou passage par une scène de véhicule : le décor du menu est refait
signal quit_game
signal quality_changed        # réglage graphique appliqué tout de suite
signal weather_changed        # météo choisie dans les paramètres
signal night_changed          # jour / nuit : l'arène est rechargée
signal reload_with(title: String, sub: String, arena_preview: bool)   # rechargement avec écran de chargement (arène, matériaux)

const MODES := [["classic", "Classique", "Véhicules d'origine, bandes de course"],
	["fury", "Fury", "Pointes, béliers et lance-flammes"],
	["nawak", "Nawak", "Bonus : foudre, bouclier, missiles, TNT…"]]
const DIFFS := [["easy", "Easy"], ["medium", "Medium"], ["hard", "Hard"]]
## Onglets et cartes des véhicules : catalogue de la boutique (CATS du jeu web).
const CATS := Shop.CATS
## Choix de météo (#wxSel du jeu web).
const WX := [["auto", "Évolutive"], ["clear", "Soleil"], ["rain", "Pluie"], ["storm", "Orage"], ["fog", "Brouillard"]]
## Arènes de l'écran Jouer : description, sol, taille (index = numéro d'arène, voir Arena).
const MAP_INFO := {
	0: ["Piste de bitume autour d'une pelouse défoncée, tribunes pleines et écran géant.", "Bitume et herbe", "Grande"],
	1: ["Piste ronde en pleine forêt, plaques d'herbe glissantes au milieu du bitume.", "Bitume et herbe", "Moyenne"],
	2: ["Béton, bowls et rampes : ça décolle.", "Béton", "Grande"],
	3: ["Arène couverte, sable profond sous les projecteurs.", "Sable", "Compacte"],
	5: ["Terre battue semée d'épaves.", "Terre", "Compacte"],
	6: ["Bitume, places marquées et abris à percuter.", "Bitume", "Moyenne"],
	7: ["Une place pavée en ville, cernée de rues et de façades.", "Pavés", "Compacte"],
	8: ["Cuvette de terre rouge sous l'orage, percées dans le maïs, une mare et une grange.", "Terre et boue", "Immense"],
	9: ["Vallée glaciaire sous les aurores : lac gelé, plaine de neige et crête de la forêt. Réservée aux 4 roues motrices.", "Neige et glace", "Immense"],
	10: ["Une grande dune au-dessus de l'océan : un plateau de sable face aux villas, une pente jusqu'aux vagues, une crête à sauter.", "Sable et roche", "Immense"],
	11: ["Séquoias géants, rivière et cascade : une clairière pour se battre, une boucle dans la forêt, un vieux pont et un grand saut.", "Terre et sous-bois", "Immense"],
	12: ["Une ancienne carrière au pied d'un volcan qui s'éveille : caldeira de gravier, corniche au-dessus de la lave et tunnel éclairé.", "Gravier et basalte", "Immense"],
}
## Couleur des messages d'avertissement (arène réservée, salon).
const WARN := Color("ffb27a")
const TIP := "Bottes de paille et plots de chantier se percutent. Gauche : glisse le pouce pour braquer. " \
	+ "Droite : gaz, frein (maintenu à l'arrêt = marche arrière), frein à main ; à côté des pédales, glisse un doigt pour tourner la caméra. Un contact obligatoire toutes les 60 s. " \
	+ "Les zones goudronnées accrochent mieux, les bosses font décoller. Propulsion : l'arrière décroche et les chocs " \
	+ "arrière coupent la puissance. Traction : élargit à pleins gaz et craint les chocs avant. " \
	+ "Intégrale : accroche partout, pertes réparties. 4x4 : fort dans la boue, moins vif sur goudron. " \
	+ "Clavier : flèches ou ZQSD, Espace frein à main, C vue (dont l'intérieur), Échap pause, Entrée pour lancer."
const GOLD := Color("ffd27a")       # prix, points
const OWNED := Color("8fd17a")      # objet déjà acheté
const ICONS := {"spoiler": "▲", "scoop": "◆", "skirts": "▬", "splitter": "◣", "lightbar": "✦", "goldrims": "◎",
	"pipes": "≡", "studs": "✹", "roofspikes": "▲", "plates": "▦", "skull": "☠"}

## Écran affiché à l'ouverture (« garage » depuis l'écran de résultats, « set » après un rechargement…).
static var start_screen := "home"

var screen := "home"
var _ql := 0                # niveau de matériaux chargé (QL du jeu web) : « Appliquer ↻ » s'il change
var _arena_loaded := 0      # arène chargée derrière le menu
var _from := ""             # garage ouvert depuis Véhicule ou Départ : « Valider » y ramène (sinon au choix du véhicule, « pick »)
var _gtab := "paint"        # onglet du garage
var _stab := "gfx"          # onglet des paramètres
var _cat := ""
var _pending := {}          # achat en attente : id, nom, prix, action
var _shade: TextureRect
var _page: VBoxContainer
var _head: HFlowContainer
var _body: Control
var _stage: Control         # zone où se voit le véhicule 3D (null : match d'IA en fond)
var _scrolls: Array[ScrollContainer] = []
var _modal: Control
var _art: KeyArt            # visuel de la voiture nº 17 derrière l'accueil
var _sheet: Control         # fiche ouverte par-dessus l'écran
var _fid := ""              # véhicule de cette fiche ("" : fermée)
var _scroll_key := ""       # écran et liste affichés : tant qu'ils ne changent pas, le défilement est gardé
var _show: Control          # carte à amener à l'écran quand la liste vient d'être ouverte
var _fiches := {}
var _render_queued := false
var _laid := Vector2.ZERO   # taille pour laquelle l'écran a été construit
# Mise en page en cours (voir _layout).
var _w := 1280.0
var _h := 720.0
var _safe := Vector4.ZERO   # marges de sécurité du téléphone (Phone.margins)
var _land := true           # paysage
var _short := false         # peu de hauteur (téléphone en paysage)
var _thin := false          # téléphone debout : la hauteur va aux listes et aux réglages
var _pad := 20.0
var _cw := 780.0            # largeur utile du contenu
var _look := {}             # tenue en cours de choix (CarPilot), vide hors de l'écran « Pilote »
var _look_tab := "h"        # onglet ouvert : casque, motif, combinaison ou détails
var _pilot_art: PilotArt    # aperçu
var _pilot_opt: VBoxContainer
var _pilot_edit: LineEdit
var _pilot_msg: Label
var _ip_edit: LineEdit
var _q_preset_btns: Array[Button] = []
var _q_sliders := {}
var _q_values := {}
var _q_note: Label
var _q_apply: Button
var _thumbs := {}
var _optw := 780.0          # largeur du cadre des réglages (_opt : libellé à côté ou dessus)


func _init() -> void:
	theme = UiTheme.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ql = Quality.level()
	_shade = TextureRect.new()
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_shade.stretch_mode = TextureRect.STRETCH_SCALE
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_shade)
	_page = VBoxContainer.new()
	_page.set_anchors_preset(Control.PRESET_FULL_RECT)
	_page.add_theme_constant_override("separation", 12)
	_page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_page)
	_head = HFlowContainer.new()
	_head.add_theme_constant_override("h_separation", 12)
	_head.add_theme_constant_override("v_separation", 8)
	_head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_page.add_child(_head)
	_body = Control.new()
	_body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_page.add_child(_body)
	resized.connect(_fit)


func _ready() -> void:
	SaveGame.load_game()
	_cat = _catalogue(vehicle())
	_arena_loaded = Arena.valid(int(SaveGame.pref("arena")))
	Net.lobby_changed.connect(func() -> void:
		if screen == "mp":
			render())
	Controls.music_toggled.connect(func() -> void:
		if screen == "set":
			render())
	var sc := start_screen
	start_screen = "home"
	go(sc)


## Taille de l'écran changée (rotation du téléphone, fenêtre) : l'écran est reconstruit.
func _fit() -> void:
	if size.distance_to(_laid) < 1.0 and Phone.margins() == _safe or _render_queued:
		return
	_render_queued = true
	render.call_deferred()


## Mise en page selon la taille (pixels « CSS » dans le navigateur), marges de sécurité du téléphone retirées.
func _layout() -> void:
	var s := size if size.x > 0.0 else get_viewport_rect().size
	_safe = Phone.margins()
	_w = s.x - _safe.x - _safe.z
	_h = s.y - _safe.y - _safe.w
	_laid = s
	_land = _w > _h * 1.1
	_short = _h < 520.0
	_thin = not _land and _w < 600.0
	UiTheme.narrow = _w < 400.0
	_pad = 12.0 if (_w < 600.0 or _short) else 22.0
	var pv := 10.0 if _short else _pad
	_page.offset_left = _safe.x + _pad
	_page.offset_right = -_safe.z - _pad
	_page.offset_top = _safe.y + pv
	_page.offset_bottom = -_safe.w - pv
	_page.add_theme_constant_override("separation", 8 if _short or _thin else 14)
	_head.add_theme_constant_override("h_separation", 8 if _thin else 12)
	_cw = _w - _pad * 2.0


func mode() -> String:
	return SaveGame.pref("mode")


## Le catalogue est indépendant du gabarit physique (cat).
func _catalogue(id: String) -> String:
	for c in CATS:
		if id in c[2]:
			return c[0]
	return CATS[0][0]


func vehicle() -> String:
	var v: String = SaveGame.pref("vehicle")
	return v if VehicleTypes.TYPES.has(v) else "x4"


## Vrai si le véhicule choisi est admis dans l'arène choisie (Pacific Fury : 4x4 et transmissions intégrales).
func _veh_ok() -> bool:
	var a := Arena.valid(int(SaveGame.pref("arena")))
	return Shop.allowed(a, vehicle()) and Arena.allows(a, vehicle())      # Pacific Fury (Shop), Alaska (Arena)


## Lance le match, sauf si le véhicule n'est pas admis dans l'arène : retour à l'étape Véhicule, qui l'explique.
func _try_start() -> void:
	if _veh_ok():
		start.emit()
	else:
		go("veh")


static func mode_color(m: String) -> Color:
	return UiTheme.FURY if m == "fury" else (UiTheme.NAWAK if m == "nawak" else UiTheme.ORG)


static func max_opponents() -> int:
	return 11


## Écrans où le véhicule du joueur est montré en 3D (au lieu du match d'IA).
func shows_car() -> bool:
	return screen in ["veh", "pick", "ready", "garage"]


## Zone de l'écran (unités d'interface) où la caméra du menu cadre le véhicule ; vide sinon.
func stage_rect() -> Rect2:
	if _stage == null or not is_instance_valid(_stage) or not _stage.is_visible_in_tree():
		return Rect2()
	var r := _stage.get_global_rect()
	return r if r.size.x > 40.0 and r.size.y > 40.0 else Rect2()


## Change d'écran (et redessine).
func go(sc: String) -> void:
	if SaveGame.profile()["name"] == "":
		sc = "pilot"           # premier lancement : créer son pilote d'abord
	if sc == "ready" and not _veh_ok():
		sc = "veh"             # véhicule non admis dans l'arène : l'étape Véhicule l'explique et attend un véhicule admis
	var had_car := shows_car()
	if sc not in ["veh", "ready", "garage"]:
		_from = ""
	screen = sc
	_look = {}
	_scroll_key = ""
	_pending = {}
	_fid = ""
	if sc == "mp":
		Net.send_info()          # véhicule ou garage peut-être changé depuis
	_td = -1
	_fling = 0.0
	render()
	if had_car != shows_car():
		showroom_changed.emit()


## Retour : étape précédente de Jouer, écran d'où vient le garage, sinon l'accueil.
func back() -> void:
	match screen:
		"veh": go("play")
		"ready": go("veh")
		"garage": go(_from if _from != "" else "pick")
		_: go("home")


func render() -> void:
	_render_queued = false
	_layout()
	_optw = _cw - 60.0
	# Même écran et même liste (choix d'un véhicule, d'une couleur…) : chaque cadre garde sa position.
	var key := "/".join([screen, _cat if screen in ["veh", "pick"] else "", _gtab, _stab, mode() if screen == "garage" else ""])
	var keep: Array[int] = []
	if key == _scroll_key:
		for sc in _scrolls:
			if is_instance_valid(sc):
				keep.append(sc.scroll_vertical)
	_scroll_key = key
	_show = null
	_scrolls.clear()
	_stage = null
	for c in _head.get_children() + _body.get_children():
		c.get_parent().remove_child(c)
		c.queue_free()
	if _modal:
		_modal.queue_free()
		_modal = null
	_close_sheet()
	if _art:
		_art.queue_free()
		_art = null
	if screen == "home":
		_art = KeyArt.new()
		add_child(_art)
		move_child(_art, 0)
	_set_shade()
	_head.visible = screen != "home"
	match screen:
		"home": _home()
		"play": _play()
		"veh", "pick": _veh()
		"ready": _ready_scr()
		"garage": _garage()
		"pilot": _pilot()
		"set": _settings()
		"mp": _mp()
	for i in mini(keep.size(), _scrolls.size()):
		_scroll_back(_scrolls[i], keep[i])
	if keep.is_empty() and _show:
		_scroll_show(_scrolls[0], _show)
	if _fid != "":
		_open_sheet(_fid)


## Remet un cadre reconstruit à sa position, dès que sa hauteur est connue (même image : la liste ne bouge pas).
func _scroll_back(sc: ScrollContainer, y: int) -> void:
	if y <= 0:
		return
	var bar := sc.get_v_scroll_bar()
	var put := func() -> void:
		if bar.max_value - bar.page >= 1.0 and sc.scroll_vertical != y:
			sc.scroll_vertical = y
	bar.changed.connect(put)
	for i in 5:
		await get_tree().process_frame
	if is_instance_valid(sc) and bar.changed.is_connected(put):
		bar.changed.disconnect(put)


## Liste qui vient de s'ouvrir : montre la carte choisie si elle est hors du cadre.
func _scroll_show(sc: ScrollContainer, c: Control) -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	if is_instance_valid(sc) and is_instance_valid(c) and sc.is_ancestor_of(c):
		sc.ensure_control_visible(c)


## Fond : voiture nº 17 (KeyArt) à l'accueil, voile sombre uniforme ailleurs ; rien devant le véhicule 3D (ses panneaux ont leur propre fond).
func _set_shade() -> void:
	var c0 := Color8(18, 13, 9)
	var gr := Gradient.new()
	var g := GradientTexture2D.new()
	g.width = 256
	g.height = 4
	if shows_car():
		gr.offsets = PackedFloat32Array([0.0, 1.0])
		gr.colors = PackedColorArray([Color(c0, 0.8), Color(c0, 0.0)])
		g.width = 4
		g.height = 256
		g.fill_to = Vector2(0, 0.25)
	elif screen == "home":     # voile à gauche (en bas en portrait) : boutons devant la voiture nº 17
		gr.offsets = PackedFloat32Array([0.0, 0.35, 0.62] if _land else [0.35, 0.36, 1.0])
		gr.colors = PackedColorArray([Color(KeyArt.BG, 0.85 if _land else 0.0), Color(KeyArt.BG, 0.7 if _land else 0.0),
			Color(KeyArt.BG, 0.0 if _land else 0.9)])
		if _land:
			g.fill_to = Vector2(1, 0)
		else:
			g.width = 4
			g.height = 256
			g.fill_to = Vector2(0, 1)
	else:
		gr.offsets = PackedFloat32Array([0.0, 1.0])
		gr.colors = PackedColorArray([Color(c0, 0.93), Color(c0, 0.97)])
		g.fill_to = Vector2(0, 1)
	g.gradient = gr
	_shade.texture = g


# ---------------------------------------------------------------- éléments

## Bouton à fond dégradé (cartes, boutons de l'accueil, modes) : boîte cliquable.
func _tap(top: Color, bot: Color, border: Color, bw: float, r: float, pad: Vector4) -> Tap:
	var t := Tap.new()
	t.top = top
	t.bottom = bot
	t.border = border
	t.border_w = bw
	t.radius = r
	t.set_pad(pad)
	return t


## Carte cliquable de la charte (fond brun dégradé, bord orange et anneau quand choisie).
func _card_tap(on: bool, pad := Vector4(10, 8, 10, 8), r := 12.0) -> Tap:
	var b := _tap(Color("2e2318"), Color("1d1610"), UiTheme.ORG if on else UiTheme.LINE, 2, r, pad)
	if on:
		b.ring = Color("ff6a1338")
	return b


## Panneau (fond dégradé de la charte, bord brun).
func _panel(pad := Vector4(16, 14, 16, 14)) -> UiBox:
	return UiBox.make(UiTheme.BG, UiTheme.BG2, UiTheme.LINE, 2, 16, pad)


## Rend un contrôle et ses enfants transparents aux clics (contenu d'un bouton).
static func _ignore(c: Control) -> Control:
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for x in c.find_children("*", "Control", true, false):
		(x as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


static func _wrap(l: Label) -> Label:
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


## Texte sur toute la largeur offerte, qui passe à la ligne au lieu d'être coupé ou de déborder.
static func _fill(l: Label) -> Label:
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.custom_minimum_size.x = 10
	return _wrap(l)


## Corps du texte réduit au besoin pour que son mot le plus long tienne dans la largeur w.
static func _fit_fs(text: String, font: Font, fs: int, w: float) -> int:
	for word in text.split(" "):
		while fs > 12 and font.get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w:
			fs -= 1
	return fs


## Petit titre en capitales espacées (.lab).
static func _cap(text: String, col := UiTheme.DIM) -> Label:
	var l := UiTheme.label(text.to_upper(), 15, col, UiTheme.barlow_bold())
	l.add_theme_constant_override("outline_size", 0)
	return l


static func _vgap(v: Control, h: float) -> void:
	var g := Control.new()
	g.custom_minimum_size = Vector2(0, h)
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(g)


static func _spacer(vertical := false) -> Control:
	var s := Control.new()
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if vertical:
		s.size_flags_vertical = Control.SIZE_EXPAND_FILL
	else:
		s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return s


static func _vbox(sep := 10) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v


static func _hbox(sep := 10) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	return h


## Cadre qui défile verticalement (au doigt, à la molette) ; inner prend toute sa largeur.
func _vscroll(inner: Control) -> ScrollContainer:
	var sc := ScrollContainer.new()
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	inner.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var m := MarginContainer.new()
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	m.size_flags_vertical = inner.size_flags_vertical      # un contenu extensible remplit le cadre (arènes)
	m.add_theme_constant_override("margin_right", 8)
	m.add_theme_constant_override("margin_left", 4)    # anneau des cartes choisies
	m.add_theme_constant_override("margin_top", 4)
	m.add_theme_constant_override("margin_bottom", 6)
	m.add_child(inner)
	sc.add_child(m)
	_scrolls.append(sc)
	return sc


## Barre de titre : « ‹ Retour », titre sur sa plaque, puis à droite les éléments donnés (étapes, points…).
func _header(title: String, right: Array = [], with_back := true) -> void:
	if with_back and SaveGame.profile()["name"] != "":
		var b := UiTheme.back("‹ Retour", back)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		_head.add_child(b)
	var t := Plaque.title(title, 22 if _short or _w < 600.0 else 30, _w < 600.0, _w >= 390.0)      # téléphone étroit : sans tirets, l'en-tête tient sur une ligne
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_head.add_child(t)
	if right.is_empty():
		return
	_head.add_child(_spacer())
	for c in right:
		(c as Control).size_flags_vertical = Control.SIZE_SHRINK_CENTER
		_head.add_child(c)


## Pastille de texte (points, mode et arène en cours).
func _pill(text: String, col := UiTheme.INK, border := UiTheme.LINE) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiTheme.box(Color(Plaque.BLACK, 0.85), border, 1, 15, Vector4(12, 3, 12, 3)))
	p.add_child(UiTheme.label(text, 17, col, UiTheme.barlow_bold()))
	return p


func _points_pill() -> PanelContainer:
	return _pill("★ %s points" % _thousands(SaveGame.points()), GOLD)


static func _thousands(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = " " + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out


## Étapes de Jouer (1 Arène · 2 Véhicule · 3 Départ) ; les étapes faites ramènent en arrière.
func _steps(n: int) -> Control:
	var h := _hbox(6 if _w >= 600.0 else 4)
	var names := ["Arène", "Véhicule", "Départ"]
	var targets := ["play", "veh", "ready"]
	for i in 3:
		if i > 0:
			var ln := ColorRect.new()
			ln.color = UiTheme.LINE
			ln.custom_minimum_size = Vector2(8 if _w < 600.0 else 22, 2)
			ln.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			ln.mouse_filter = Control.MOUSE_FILTER_IGNORE
			h.add_child(ln)
		var done := i + 1 < n
		var cur := i + 1 == n
		var t := _tap(UiTheme.ORG if cur else Color(0, 0, 0, 0), UiTheme.ORG if cur else Color(0, 0, 0, 0),
			UiTheme.ORG if (cur or done) else UiTheme.LINE, 2, 13, Vector4(0, 0, 0, 0))
		t.custom_minimum_size = Vector2(26, 26)
		t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var num := UiTheme.label("✓" if done else str(i + 1), 14, UiTheme.DARK if cur else (UiTheme.ORG if done else UiTheme.DIM), UiTheme.anton())
		num.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		num.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		t.add_child(_ignore(num))
		var row := _hbox(6)
		row.add_child(t)
		if _w >= 600.0:
			var l := UiTheme.label(names[i], 17, UiTheme.INK if cur else (UiTheme.SOFT if done else UiTheme.DIM), UiTheme.barlow_bold())
			l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			row.add_child(l)
		if done:
			var target: String = targets[i]
			t.pressed.connect(func() -> void: go(target))
		else:
			t.mouse_filter = Control.MOUSE_FILTER_IGNORE
			t.focus_mode = Control.FOCUS_NONE
		h.add_child(row)
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiTheme.box(Color(Plaque.BLACK, 0.85), Color(0, 0, 0, 0), 0, 21, Vector4(8, 6, 14 if _w >= 600.0 else 8, 6)))
	p.add_child(h)
	return p


## Groupe à choix unique (.seg du jeu web) ; options = [[valeur, texte], ...]. Les boutons
## passent à la ligne s'ils ne tiennent pas.
func _seg(options: Array, current: Variant, cb: Callable, fs := 17) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.33), Color(0, 0, 0, 0), 0, 12, Vector4(4, 4, 4, 4)))
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 4)
	f.add_theme_constant_override("v_separation", 4)
	for o in options:
		var val: Variant = o[0]
		var b := UiTheme.seg_button(o[1], func() -> void: cb.call(val), val == current)
		b.add_theme_font_size_override("font_size", fs)
		b.custom_minimum_size.y = 40
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(b)
	p.add_child(f)
	return p


## Compteur − / + (.step du jeu web). wrap : passe de la borne haute à la basse (numéro).
func _stepper(val: int, lo: int, hi: int, cb: Callable, wrap := false) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.33), Color(0, 0, 0, 0), 0, 12, Vector4(4, 4, 4, 4)))
	p.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var h := _hbox(4)
	var mk := func(s: String, nv: int) -> Button:
		var b := UiTheme.button(s, func() -> void: cb.call(nv), 24, 42)
		b.custom_minimum_size.x = 44
		b.add_theme_font_override("font", UiTheme.barlow_bold())
		return b
	h.add_child(mk.call("−", (hi if val <= lo else val - 1) if wrap else maxi(lo, val - 1)))
	var l := UiTheme.label(str(val), 26, UiTheme.INK, UiTheme.anton())
	l.custom_minimum_size = Vector2(50, 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	h.add_child(mk.call("+", (lo if val >= hi else val + 1) if wrap else mini(hi, val + 1)))
	p.add_child(h)
	return p


## Ligne « libellé : contenu » des réglages ; le contenu passe dessous sur un écran étroit.
func _opt(parent: Control, text: String, content: Control, lw := 120.0) -> void:
	var l := UiTheme.label(text, 17, UiTheme.SOFT)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	if _optw < 480.0 and lw >= 100.0:
		var v := _vbox(6)
		v.add_child(l)
		v.add_child(content)
		parent.add_child(v)
		return
	var h := _hbox(14)
	l.custom_minimum_size = Vector2(lw, 0)
	h.add_child(l)
	if content.size_flags_horizontal != Control.SIZE_SHRINK_BEGIN:
		content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(content)
	parent.add_child(h)


## Heure et météo de l'arène choisie : réglables au Stade, à la Clairière et au Parking (météo en qualité High et xHigh,
## comme le jeu web). Ailleurs, le nom de la lumière unique de l'arène (Weather.SOLE) ; renvoie alors true.
func _hour_weather(parent: Control, lw := 120.0) -> bool:
	var k := Arena.valid(int(SaveGame.pref("arena")))
	if Weather.SOLE.has(k):
		_opt(parent, "Météo", _fill(UiTheme.label(str(Weather.SOLE[k][1]), 17)), lw)
		return true
	_opt(parent, "Heure", _seg([[false, "☀ Jour"], [true, "☾ Nuit"]], bool(SaveGame.pref("night")), func(v: Variant) -> void:
		if bool(v) != bool(SaveGame.pref("night")):
			SaveGame.set_pref("night", v)
			night_changed.emit()), lw)
	if k == Arena.ALASKA:      # une seule météo, à tous les niveaux graphiques (Weather.snow) ; l'heure choisit crépuscule ou nuit polaire
		_opt(parent, "Météo", _fill(UiTheme.label("Ciel clair, puis chutes de neige", 17)), lw)
	elif _ql >= 2:
		var wx: String = SaveGame.pref("weather")
		_opt(parent, "Météo", _seg(WX, wx if wx != "cloudy" else "auto", func(v: Variant) -> void:
			SaveGame.set_pref("weather", v)
			weather_changed.emit()
			render(), 15), lw)
	return false


## Aperçu d'une arène (assets/ui/maps, fabriqués par tools/gen_map_previews.gd).
func _thumb(k: int) -> Texture2D:
	if not _thumbs.has(k):
		var p := "res://assets/ui/maps/%s.webp" % Arena.FILES[k]
		_thumbs[k] = load(p) if ResourceLoader.exists(p) else null
	return _thumbs[k]


func _thumb_rect(k: int, h: float) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = _thumb(k)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	tr.custom_minimum_size = Vector2(0, h)
	tr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr


## Nombre de colonnes d'une grille de cartes d'au moins min_w de large.
static func _cols(avail: float, min_w: float, gap := 10.0, lo := 2, hi := 6) -> int:
	return clampi(int((avail + gap) / (min_w + gap)), lo, hi)


static func _grid(cols: int, gap := 10) -> GridContainer:
	var g := GridContainer.new()
	g.columns = cols
	g.add_theme_constant_override("h_separation", gap)
	g.add_theme_constant_override("v_separation", gap)
	return g


func _set_pref(k: String, v: Variant, rebuild := false) -> void:
	SaveGame.set_pref(k, v)
	render()
	if rebuild:
		showroom_changed.emit()


# ---------------------------------------------------------------- accueil

func _home() -> void:
	var col := _vbox(14 if not _short else 10)
	var cw := (minf(_cw, 480.0) if _short and _cw * 0.56 < 480.0 else minf(560.0, _cw * 0.56)) if _land else _cw - 12.0
	col.custom_minimum_size.x = cw
	col.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var pilot := _pilot_card()
	var pilot_inline := not _land or _short or _w < 900.0
	var side: VBoxContainer = null                    # téléphone en paysage : pilote et accroche à côté du logo
	if not KeyArt.shows_logo(Vector2(_w, _h)):       # en portrait, le logo est dessiné par le visuel
		var top := _hbox(14)
		top.add_child(UiTheme.brand_logo(214.0 if _short else minf(minf(cw, 460.0), _h * 0.58)))
		if _short:
			side = _vbox(6)
			side.alignment = BoxContainer.ALIGNMENT_CENTER
			side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			pilot.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
			side.add_child(pilot)
			top.add_child(side)
		col.add_child(top)
	var sub := _wrap(UiTheme.label("Destruction derby · le dernier véhicule encore capable de rouler gagne", 18 if _short else 20, UiTheme.INK))
	sub.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	sub.add_theme_constant_override("shadow_offset_y", 2)
	(side if side else col).add_child(sub)
	if pilot_inline and pilot.get_parent() == null:
		pilot.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		col.add_child(pilot)
	col.add_child(UiTheme.cta("JOUER ▸", func() -> void: go("play"), 30 if _short else 38, 56 if _short else 78))
	var tiny := cw < 440.0 and not _short
	var grid := _grid(1 if cw < 280.0 else 2, 8 if tiny else 10)
	for e in [["Garage", "Peinture, déco, skins", "pick", "🔧"], ["Pilote", "Casque et combinaison", "pilot", "★"],
			["Multijoueur", "PC et téléphones", "mp", "⇄"], ["Paramètres", "Graphismes et sons", "set", "⚙"]]:
		var target: String = e[2]
		var b := _card_tap(false, Vector4(10, 8, 8, 8) if tiny or _short else Vector4(12, 10, 12, 10))
		b.custom_minimum_size = Vector2(0, 54 if _short else 80)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void: go(target))
		var h := _hbox(8 if tiny else 12)
		var ic := PanelContainer.new()
		ic.add_theme_stylebox_override("panel", UiTheme.box(Color(UiTheme.ORG, 0.13), Color(0, 0, 0, 0), 0, 9, Vector4.ZERO))
		ic.custom_minimum_size = Vector2.ONE * (30 if tiny else (36 if _short else 44))
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var il := UiTheme.label(e[3], 17 if tiny else 22, UiTheme.ORG)
		il.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		il.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		ic.add_child(il)
		h.add_child(ic)
		var v := _vbox(2)
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var tfs := (18 if cw < 320.0 else 20) if tiny else 24
		v.add_child(UiTheme.label(e[0], tfs, UiTheme.INK, UiTheme.anton_lh(tfs, 1.15)))
		h.add_child(v)
		var note := _wrap(UiTheme.label(e[1], 16, UiTheme.DIM))
		if tiny:             # la légende sous l'icône et le nom, sur toute la largeur
			var tv := _vbox(4)
			tv.add_child(h)
			tv.add_child(note)
			b.add_child(_ignore(tv))
		else:
			if _short:
				note.free()
			else:
				v.add_child(note)
			b.add_child(_ignore(h))
		grid.add_child(b)
	col.add_child(grid)
	if OS.get_name() != "Android" and OS.get_name() != "iOS" and not OS.has_feature("web"):
		# Pas de bouton Quitter dans le jeu web (onglet du navigateur) : ajouté pour l'ordinateur.
		var q := UiTheme.back("Quitter le jeu", func() -> void: quit_game.emit())
		q.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		col.add_child(q)
	var outer := _vbox(0)
	if KeyArt.shows_logo(Vector2(_w, _h)):
		_vgap(outer, _w * KeyArt.LOGO_BOTTOM - _pad + 14.0)
	outer.add_child(_spacer(true))
	outer.add_child(col)
	if _land:
		outer.add_child(_spacer(true))
	var sc := _vscroll(outer)
	sc.set_anchors_preset(Control.PRESET_FULL_RECT)
	outer.custom_minimum_size.y = maxf(0.0, _laid.y + _page.offset_bottom - _page.offset_top - 14.0)
	_body.add_child(sc)
	if not pilot_inline:
		pilot.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
		pilot.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		pilot.grow_vertical = Control.GROW_DIRECTION_BEGIN
		_body.add_child(pilot)


## Carte du pilote (casque, pseudo, points) : ouvre l'écran Pilote.
func _pilot_card() -> Tap:
	var p := SaveGame.profile()
	var t := _tap(Color(Plaque.BLACK, 0.85), Color(Plaque.BLACK, 0.85), UiTheme.LINE, 2, 14, Vector4(14, 6, 18, 6) if _short else Vector4(14, 10, 18, 10))
	t.pressed.connect(func() -> void: go("pilot"))
	var h := _hbox(12)
	var hm := PilotArt.new(CarPilot.mine())
	hm.custom_minimum_size = Vector2(44, 44)
	hm.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(hm)
	var v := _vbox(0)
	v.add_child(UiTheme.label(p["name"] if p["name"] != "" else "Crée ton pilote", 22, UiTheme.INK, UiTheme.anton_lh(22)))
	v.add_child(UiTheme.label("★ %s points · %d victoire%s" % [_thousands(int(p["pts"])), SaveGame.wins(), "s" if SaveGame.wins() > 1 else ""], 16, UiTheme.DIM))
	h.add_child(v)
	t.add_child(_ignore(h))
	return t


# ---------------------------------------------------------------- jouer · 1 : mode et arène

func _mode_row() -> HBoxContainer:
	var md := mode()
	var row := _hbox(8)
	var small := _cw < 620.0 or _short
	for m in MODES:
		var id: String = m[0]
		var on := id == md
		var top := Plaque.BLACK
		var bot := top
		var bc := UiTheme.LINE
		if on:
			bc = mode_color(id)
			top = {"fury": Color("5a1a0e"), "nawak": Color("5a0e3a")}.get(id, Color("3a2410"))
			bot = {"fury": Color("2a0d06"), "nawak": Color("2a0620")}.get(id, Color("3a2410"))
		var b := _tap(top, bot, bc, 2, 10, Vector4(12, 4, 12, 4))
		b.custom_minimum_size = Vector2(0, 44 if small else 58)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void:
			if id != mode():
				_set_pref("mode", id, true))
		var col := UiTheme.INK if on else UiTheme.SOFT
		var v := _vbox(0)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		var n := UiTheme.label(m[1], 20 if small else 22, col, UiTheme.anton_lh(20 if small else 22))
		if small:
			n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(n)
		if not small:
			v.add_child(_fill(UiTheme.label(m[2], 16, col)))
		b.add_child(_ignore(v))
		row.add_child(b)
	return row


func _play() -> void:
	var cur := Arena.valid(int(SaveGame.pref("arena")))
	_header("Jouer", [_steps(1)])
	var side := _land and _w >= 900.0 and not _short
	var pw := clampf(_cw * 0.32, 300.0, 420.0)
	var grid_w := (_cw - pw - 18.0 if side else _cw) - 14.0
	var cols := _cols(grid_w, 150.0 if _w < 600.0 else 175.0, 10.0, 2, 4)
	var cell := (grid_w - 10.0 * (cols - 1)) / cols
	var left := _vbox(12)
	if _thin:      # les huit arènes tiennent dans la hauteur, sans glisser
		left.add_theme_constant_override("separation", 6)
		left.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left.add_child(_mode_row())
	left.add_child(_cap("Choisis ton arène · %d maps" % Arena.KINDS.size()))
	var grid := _grid(cols, 8 if _thin else 10)
	if _thin:
		grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for k in Arena.KINDS:
		grid.add_child(_map_card(k, k == cur, cell))
	left.add_child(grid)
	var go_next := UiTheme.cta("Suivant : véhicule ▸", _play_next, 22, 54)
	if side:
		var row := _hbox(18)
		row.set_anchors_preset(Control.PRESET_FULL_RECT)
		row.add_child(_vscroll(left))
		var pan := _panel(Vector4(0, 0, 0, 0))
		pan.custom_minimum_size.x = pw
		var pv := _vbox(0)
		var info := _vbox(10)
		var big := _thumb_rect(cur, pw * 0.6)
		pv.add_child(big)
		var im := MarginContainer.new()
		for s in ["left", "right"]:
			im.add_theme_constant_override("margin_" + s, 18)
		im.add_theme_constant_override("margin_top", 14)
		im.add_child(info)
		info.add_child(UiTheme.label(Arena.TITLES[cur], 32, UiTheme.INK, UiTheme.anton_lh(32)))
		var mi: Array = MAP_INFO.get(cur, ["", "", ""])
		info.add_child(_wrap(UiTheme.label(mi[0], 17, UiTheme.SOFT)))
		if Shop.arena_restricted(cur):
			info.add_child(_wrap(UiTheme.label("Réservée aux %s." % Shop.arena_cats_text(cur), 17, WARN, UiTheme.barlow_bold())))
		var facts := _grid(2, 8)
		for f in [["Sol", mi[1]], ["Taille", mi[2]]]:
			var fp := PanelContainer.new()
			fp.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.35), Color(0, 0, 0, 0), 0, 10, Vector4(10, 6, 10, 6)))
			fp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			var fv := _vbox(0)
			fv.add_child(_cap(f[0]))
			fv.add_child(_wrap(UiTheme.label(f[1], 19, UiTheme.INK, UiTheme.anton_lh(19, 1.1))))
			fp.add_child(fv)
			facts.add_child(fp)
		info.add_child(facts)
		pv.add_child(_vscroll(im))
		var bm := MarginContainer.new()
		for s in ["left", "right", "bottom"]:
			bm.add_theme_constant_override("margin_" + s, 16)
		bm.add_theme_constant_override("margin_top", 8)
		bm.add_child(go_next)
		pv.add_child(bm)
		pan.add_child(pv)
		row.add_child(pan)
		_body.add_child(row)
		return
	# Sans panneau latéral : barre du bas toujours visible ; description sous l'arène choisie, sauf sur un téléphone debout.
	var v := _vbox(8 if _thin else 10)
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.add_child(_vscroll(left))
	var mi: Array = MAP_INFO.get(cur, ["", "", ""])
	v.add_child(_footer(_cap("Arène"), Arena.TITLES[cur], go_next, "%s · %s" % [mi[1], mi[2]] if _thin else ""))
	_body.add_child(v)


## Barre du bas : ce qui est choisi, et le bouton de l'étape suivante.
func _footer(cap: Control, name: String, btn: Button, sub := "") -> UiBox:
	var f := _panel(Vector4(14, 8, 10, 8))
	var h := _hbox(12)
	var v := _vbox(0)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	v.add_child(cap)
	v.add_child(_fill(UiTheme.label(name, 22, UiTheme.INK, UiTheme.anton_lh(22, 1.1))))
	if sub != "":
		v.add_child(_fill(UiTheme.label(sub, 16, UiTheme.DIM)))
	h.add_child(v)
	btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	if _cw < 420.0:
		btn.add_theme_font_size_override("font_size", 20)
		btn.text = btn.text.split(" : ")[0].replace(" ▸", "") + " ▸"
	h.add_child(btn)
	f.add_child(h)
	return f


func _map_card(k: int, on: bool, cell: float) -> Tap:
	var b := _card_tap(on, Vector4(4, 4, 4, 3 if _thin else 8))
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.pressed.connect(func() -> void:
		if k != Arena.valid(int(SaveGame.pref("arena"))):
			SaveGame.set_pref("arena", k)
			SaveGame.set_pref("opponents", clampi(int(SaveGame.pref("opponents")), 3, max_opponents()))
			render())
	var v := _vbox(2 if _thin else 6)
	var th := _thumb_rect(k, (44.0 if _h >= 600.0 else 28.0) if _thin else roundf(cell * 0.58))
	if _thin:
		b.size_flags_vertical = Control.SIZE_EXPAND_FILL
		th.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var mi: Array = MAP_INFO.get(k, ["", "", ""])
	var tag := PanelContainer.new()
	tag.add_theme_stylebox_override("panel", UiTheme.box(Color(Plaque.BLACK, 0.88), Color(0, 0, 0, 0), 0, 8, Vector4(7, 1, 7, 1)))
	tag.add_child(UiTheme.label(mi[2], 15, UiTheme.SOFT, UiTheme.barlow_bold()))
	tag.position = Vector2(6, 6)
	th.add_child(tag)
	if on:
		var ck := PanelContainer.new()
		ck.add_theme_stylebox_override("panel", UiTheme.box(UiTheme.ORG, Color(0, 0, 0, 0), 0, 12, Vector4(6, 0, 6, 0)))
		ck.add_child(UiTheme.label("✓", 17, UiTheme.DARK, UiTheme.barlow_bold()))
		ck.set_anchors_preset(Control.PRESET_TOP_RIGHT)
		ck.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		ck.offset_left = -6.0
		ck.offset_right = -6.0
		ck.offset_top = 6.0
		th.add_child(ck)
	v.add_child(th)
	var nm := MarginContainer.new()
	nm.add_theme_constant_override("margin_left", 6)
	nm.add_theme_constant_override("margin_right", 6)
	var nv := _vbox(2)
	nv.add_child(_fill(UiTheme.label(Arena.TITLES[k], 20, UiTheme.INK, UiTheme.anton_lh(20, 1.1))))
	if Shop.arena_restricted(k):
		nv.add_child(_wrap(_cap(Shop.arena_cats_text(k) + " seulement", WARN)))
	# Sans panneau latéral, la description de l'arène choisie est sur sa carte.
	if on and not _thin and not (_land and _w >= 900.0 and not _short):
		nv.add_child(_wrap(UiTheme.label(mi[0], 16, UiTheme.DIM)))
	nm.add_child(nv)
	v.add_child(nm)
	b.add_child(_ignore(v))
	return b


## Étape suivante : si l'arène choisie n'est pas celle du menu, elle est chargée d'abord.
func _play_next() -> void:
	var cur := Arena.valid(int(SaveGame.pref("arena")))
	if cur != _arena_loaded:
		screen = "veh"
		reload_with.emit("Changement d'arène", Arena.TITLES[cur], true)
		return
	go("veh")


# ---------------------------------------------------------------- écrans avec le véhicule 3D

## Mise en page des écrans qui montrent le véhicule : side (liste, réglages) sur le côté en
## paysage, sous le véhicule en portrait ; info (nom, notes) et actions (boutons) sous le véhicule.
## snug (portrait) : side prend juste la hauteur de son contenu, le véhicule a le reste.
func _car_layout(side: Control, info: Control, actions: Control, side_right := false, side_w := 0.0, stage_k := 0.27, snug := false) -> void:
	_stage = Control.new()
	_stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if _land:
		var row := _hbox(18 if not _short else 12)
		row.set_anchors_preset(Control.PRESET_FULL_RECT)
		var col := _vbox(10)
		col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
		col.add_child(_stage)
		if info:
			col.add_child(info)
		if actions:
			col.add_child(actions)
		side.custom_minimum_size.x = side_w
		side.size_flags_vertical = Control.SIZE_EXPAND_FILL
		if side_right:
			row.add_child(col)
			row.add_child(side)
		else:
			row.add_child(side)
			row.add_child(col)
		_body.add_child(row)
		return
	var v := _vbox(8 if _thin else 10)
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	_stage.custom_minimum_size.y = clampf(_h * stage_k, 84.0 if _thin else 130.0, 380.0)
	if snug:
		_stage.custom_minimum_size.y = 64.0 if _h >= 600.0 else 0.0
		_stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(_stage)
	if info:
		v.add_child(info)
	side.size_flags_vertical = Control.SIZE_FILL if snug else Control.SIZE_EXPAND_FILL
	v.add_child(side)
	if actions:
		v.add_child(actions)
	_body.add_child(v)


## Largeur du panneau latéral en paysage.
func _side_w(lo: float, k: float, hi: float) -> float:
	return clampf(_cw * k, lo, minf(hi, _cw * 0.55))


## Nom, description et transmission du véhicule, et ses notes s'il y a la place (w : largeur du panneau).
func _veh_info(with_stats: bool, w: float) -> UiBox:
	var id := vehicle()
	var t: Dictionary = VehicleTypes.TYPES[id]
	if _thin:
		return _veh_info_thin(id, t)
	var pan := _panel(Vector4(16, 10, 16, 12))
	var h := _hbox(18)
	var v := _vbox(4)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(_fill(UiTheme.label(t["name"], 28 if not _short else 24, UiTheme.INK, UiTheme.anton_lh(28 if not _short else 24, 1.1))))
	var ds := _fill(UiTheme.label(t["desc"], 17, UiTheme.SOFT))
	v.add_child(ds)
	var drv := PanelContainer.new()
	drv.add_theme_stylebox_override("panel", UiTheme.box(Plaque.BLACK, Color("6b5636"), 1, 10, Vector4(10, 2, 10, 3)))
	drv.size_flags_horizontal = Control.SIZE_FILL
	var dh := _hbox(8)
	var dn := VehicleTypes.drive_name(id)
	var dl := UiTheme.label(dn.to_upper(), 20, UiTheme.ORG, UiTheme.anton_lh(20, 1.2))
	dh.add_child(dl)
	var hint := UiTheme.label(VehicleTypes.drive_hint(id), 16, Color("e8d6b2"), UiTheme.barlow_bold())
	hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	# Tablette debout : deux lignes réservées aux textes, la liste dessous garde sa hauteur d'un véhicule à l'autre.
	if not _land:
		ds.custom_minimum_size.y = 2.0 * UiTheme.barlow().get_height(17) + 4.0
		hint.custom_minimum_size.y = 2.0 * UiTheme.barlow_bold().get_height(16) + 4.0
	dh.add_child(_fill(hint))
	drv.add_child(dh)
	var fb := UiTheme.sec("Fiche", func() -> void: _open_sheet(id))
	fb.add_theme_font_size_override("font_size", 19)
	fb.custom_minimum_size.y = 50
	fb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_theme_constant_override("separation", 12)
	h.add_child(v)
	h.add_child(fb)
	var low := _vbox(6)
	low.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	low.add_child(h)
	low.add_child(drv)
	if not with_stats:
		pan.add_child(low)
		return pan
	# Notes à côté du nom, ou dessous si le panneau est étroit.
	var box: BoxContainer = _vbox(10) if w < 660.0 else _hbox(24)
	box.add_child(low)
	box.add_child(_stats(id, false))
	pan.add_child(box)
	return pan


## Téléphone debout : nom, transmission et fiche sur une ligne, description dessous (deux lignes toujours réservées :
## la liste garde sa hauteur d'un véhicule à l'autre).
func _veh_info_thin(id: String, t: Dictionary) -> UiBox:
	var pan := _panel(Vector4(12, 6, 10, 6))
	var v := _vbox(2)
	var h := _hbox(8)
	var fb := UiTheme.sec("Fiche", func() -> void: _open_sheet(id))
	fb.add_theme_font_size_override("font_size", 18)
	fb.custom_minimum_size.y = 40
	fb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var avail := _cw - 26.0 - fb.get_combined_minimum_size().x - 8.0
	var drv: PanelContainer = null
	if _w >= 380.0:      # plus étroit : la transmission est dans la fiche
		drv = PanelContainer.new()
		drv.add_theme_stylebox_override("panel", UiTheme.box(Plaque.BLACK, Color("6b5636"), 1, 8, Vector4(8, 1, 8, 2)))
		drv.add_child(UiTheme.label(VehicleTypes.drive_name(id).to_upper(), 16, UiTheme.ORG, UiTheme.anton_lh(16, 1.2)))
		drv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		drv.mouse_filter = Control.MOUSE_FILTER_IGNORE
		avail -= drv.get_combined_minimum_size().x + 8.0
	var fs := 24
	while fs > 17 and UiTheme.anton().get_string_size(t["name"], HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > avail - 2.0:
		fs -= 1
	var n := _fill(UiTheme.label(t["name"], fs, UiTheme.INK, UiTheme.anton_lh(fs, 1.1)))
	n.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(n)
	if drv:
		h.add_child(drv)
	h.add_child(fb)
	v.add_child(h)
	var ds := _fill(UiTheme.label(t["desc"], 16, UiTheme.SOFT))
	ds.add_theme_constant_override("line_spacing", -2)
	ds.custom_minimum_size.y = 2.0 * UiTheme.barlow().get_height(16) - 2.0
	v.add_child(ds)
	pan.add_child(v)
	return pan


## Notes du véhicule (0 à 1) en barres, avec leur valeur sur 100 dans la fiche.
func _stats(id: String, with_value: bool) -> GridContainer:
	var st := _grid(3 if with_value else 2, 10)
	st.add_theme_constant_override("v_separation", 5)
	st.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	st.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var notes: Dictionary = VehicleTypes.TYPES[id]["stats"]
	for k in notes:
		st.add_child(UiTheme.label(k, 17, UiTheme.SOFT))
		var bar := StatBar.new()
		bar.value = notes[k]
		bar.custom_minimum_size.x = 50
		st.add_child(bar)
		if with_value:
			var n := UiTheme.label(str(roundi(float(notes[k]) * 100.0)), 17, UiTheme.INK, UiTheme.barlow_bold())
			n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			st.add_child(n)
	return st


## Image d'un véhicule : sa planche (<id>) ou sa vignette (<id>_v), voir tools/gen_fiches.gd.
func _fiche_tex(file: String) -> Texture2D:
	if not _fiches.has(file):
		var p := "res://assets/ui/fiches/%s.res" % file
		var tex: Texture2D = load(p) if ResourceLoader.exists(p) else null
		if not file.ends_with("_v"):      # planche : seulement en mémoire tant que la fiche est ouverte
			return tex
		_fiches[file] = tex
	return _fiches[file]


## Vignette d'un véhicule sur papier crème (silhouette si elle n'est pas encore fabriquée).
func _vignette(id: String, w: float) -> PanelContainer:
	var p := PanelContainer.new()
	var sb := UiTheme.box(Color("e2d7bc"), Color(0, 0, 0, 0), 0, 9, Vector4.ZERO)
	sb.corner_radius_bottom_left = 0
	sb.corner_radius_bottom_right = 0
	p.add_theme_stylebox_override("panel", sb)
	var tex := _fiche_tex(id + "_v")
	var c: Control
	if tex:
		var tr := TextureRect.new()
		tr.texture = tex
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		c = tr
	else:
		var sil := SilView.new()
		sil.id = id
		sil.color = Color("5b4a35")
		c = sil
	c.custom_minimum_size = Vector2(0, roundf(w * 0.625))
	p.add_child(c)
	return p


# ---------------------------------------------------------------- fiche du véhicule

func _close_sheet() -> void:
	if _sheet:
		_sheet.queue_free()
		_sheet = null
		_scrolls = _scrolls.filter(func(sc: ScrollContainer) -> bool: return is_instance_valid(sc) and not sc.is_queued_for_deletion())


## Vue de la planche (1280 x 1280) : région de l'image, légende numérotée.
func _view(tex: Texture2D, r: Rect2, cap: String, h: float) -> VBoxContainer:
	var v := _vbox(0)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var l := UiTheme.label(cap.to_upper(), 17, Color("a8230f"), UiTheme.barlow_bold())
	v.add_child(l)
	var at := AtlasTexture.new()
	at.atlas = tex
	at.region = r
	var tr := TextureRect.new()
	tr.texture = at
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	tr.custom_minimum_size.y = h
	v.add_child(tr)
	return v


## Fiche d'un véhicule, dans la composition des planches Classics : avant, arrière, coque grise et peinture,
## puis ses données de jeu. Les flèches passent d'un véhicule à l'autre sans changer le choix en cours.
func _open_sheet(id: String) -> void:
	_close_sheet()
	_fid = id
	var t: Dictionary = VehicleTypes.TYPES[id]
	_sheet = Control.new()
	_sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	_sheet.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_sheet)
	var bg := ColorRect.new()
	bg.color = Plaque.BLACK
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sheet.add_child(bg)
	var page := _vbox(0)
	page.set_anchors_preset(Control.PRESET_FULL_RECT)
	Phone.inset(page)
	_sheet.add_child(page)
	# En-tête : catégorie, nom, description ; fiche précédente, suivante, fermer.
	var hm := MarginContainer.new()
	for m in [["left", _pad], ["right", _pad], ["top", 4.0 if _short else 10.0], ["bottom", 4.0 if _short else 10.0]]:
		hm.add_theme_constant_override("margin_" + String(m[0]), int(m[1]))
	var hh := _hbox(8)
	var tv := _vbox(0)
	tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var cn := ""
	for c in CATS:
		if (c[2] as Array).has(id):
			cn = c[1]
	var nfs := _fit_fs(t["name"], UiTheme.anton(), 24 if _short else (28 if _w < 600.0 else 42), _w - _pad * 2.0 - 166.0)
	if not _short:
		tv.add_child(_cap("%s · %s" % [cn, id], Color("ffb27a")))
	tv.add_child(_fill(UiTheme.label(t["name"], nfs, Color("f6e7c4"), UiTheme.anton_lh(nfs, 1.2))))
	if not _short and _w >= 400.0:
		tv.add_child(_fill(UiTheme.label(t["desc"], 18, UiTheme.SOFT)))
	hh.add_child(tv)
	if _w >= 900.0 and not _short:
		var logo := UiTheme.brand_logo(124.0)
		logo.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		hh.add_child(logo)
	var all: Array = []
	for c in CATS:
		all.append_array(c[2])
	var at := all.find(id)
	for e in [["‹", func() -> void: _open_sheet(all[(at - 1 + all.size()) % all.size()])],
			["›", func() -> void: _open_sheet(all[(at + 1) % all.size()])],
			["✕", func() -> void:
				_fid = ""
				_close_sheet()]]:
		var b := UiTheme.button(e[0], e[1], 24, 46)
		b.custom_minimum_size.x = 46
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		hh.add_child(b)
	hm.add_child(hh)
	page.add_child(hm)
	var ln := ColorRect.new()
	ln.color = UiTheme.ORG
	ln.custom_minimum_size.y = 4
	page.add_child(ln)
	# Planche sur papier crème.
	var paper := PanelContainer.new()
	paper.add_theme_stylebox_override("panel", UiTheme.box(Color("e6dcc4"), Color(0, 0, 0, 0), 0, 0, Vector4(14, 8, 14, 8)))
	paper.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tex := _fiche_tex(id)
	var dw := clampf(_w * 0.27, 270.0, 380.0)
	if tex:
		var va := Rect2(0, 0, 640, 480)
		var vr := Rect2(640, 0, 640, 480)
		var ga := Rect2(0, 480, 640, 400)
		var pa := Rect2(640, 480, 640, 400)
		var gr := Rect2(0, 880, 640, 400)
		var pr := Rect2(640, 880, 640, 400)
		if _land:
			var rowh := (_h - (48.0 if _short else 118.0) - 24.0) * 0.5 - 28.0
			var cell := (_w - dw - 44.0) / 3.0
			var g := _grid(3, 8)
			g.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			for e in [[va, "01   Avant"], [ga, "03   Coque grise"], [pa, "04   Peinture"], [vr, "02   Arrière"], [gr, " "], [pr, " "]]:
				g.add_child(_view(tex, e[0], e[1], minf(rowh, cell * 0.75)))
			paper.add_child(g)
		else:
			var pv := _vbox(6)
			var full := minf(_w - 28.0, 560.0)
			pv.add_child(_view(tex, va, "01   Avant", full * 0.75))
			pv.add_child(_view(tex, vr, "02   Arrière", full * 0.75))
			var g := _grid(2, 10)
			var half := (_w - 38.0) * 0.5
			for e in [[ga, "03   Coque grise"], [pa, "04   Peinture"]]:
				g.add_child(_view(tex, e[0], e[1], half * 0.625))
			pv.add_child(g)
			var g2 := _grid(2, 10)
			for r in [gr, pr]:
				var w := _view(tex, r, "", half * 0.625)
				w.get_child(0).free()
				g2.add_child(w)
			pv.add_child(g2)
			paper.add_child(pv)
	# Données de jeu : notes, masse, transmission, cotes réelles (× 1,38 en jeu), conduite.
	var data := PanelContainer.new()
	data.add_theme_stylebox_override("panel", UiTheme.box(UiTheme.BG2, Color(0, 0, 0, 0), 0, 0, Vector4(12, 10, 8, 10)))
	data.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dv := _vbox(12)
	dv.add_child(_cap("En jeu"))
	dv.add_child(_stats(id, true))
	var real: Dictionary = VehicleTypes.REAL[id]
	var dn := VehicleTypes.drive_name(id)
	var facts := _grid(2, 8)
	for f in [["Masse", _thousands(roundi(float(t["mass"]))) + " kg"], ["Transmission", dn], ["Longueur", _meters(real["L"])],
			["Largeur", _meters(real["W"])], ["Empattement", _meters(real["wb"])], ["Rapports", str((t["gears"] as Array).size())]]:
		var fp := PanelContainer.new()
		fp.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.4), Color(0, 0, 0, 0), 0, 10, Vector4(10, 4, 8, 6)))
		fp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		fp.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var fv := _vbox(0)
		fv.add_child(UiTheme.label(f[0], 16, UiTheme.DIM))
		fv.add_child(_fill(UiTheme.label(f[1], 19, UiTheme.INK, UiTheme.anton_lh(19, 1.15))))
		fp.add_child(fv)
		facts.add_child(fp)
	dv.add_child(facts)
	dv.add_child(_wrap(UiTheme.label("Conduite : %s." % VehicleTypes.drive_hint(id), 18, UiTheme.SOFT)))
	var pick := UiTheme.cta("Véhicule choisi ✓" if id == vehicle() else "Choisir ce véhicule", func() -> void:
		_fid = ""
		if id == vehicle():
			_close_sheet()
			return
		_cat = _catalogue(id)
		_pending = {}
		_set_pref("vehicle", id, true), 22, 54)
	if _land:
		var row := _hbox(0)
		row.size_flags_vertical = Control.SIZE_EXPAND_FILL
		row.add_child(paper)
		data.custom_minimum_size.x = dw
		var col := _vbox(10)
		col.add_child(_vscroll(dv))
		col.add_child(pick)
		_vgap(col, 2)
		data.add_child(col)
		row.add_child(data)
		page.add_child(row)
		return
	var tall := _vbox(0)
	tall.add_child(paper)
	dv.add_child(pick)
	_vgap(dv, 8)
	data.add_child(dv)
	tall.add_child(data)
	page.add_child(_vscroll(tall))


static func _meters(v: float) -> String:
	return ("%.2f m" % v).replace(".", ",")


# ---------------------------------------------------------------- jouer · 2 : véhicule

## Choix du véhicule ; « pick » : même liste, page 1 du garage (la personnalisation est la page 2, _garage).
func _veh() -> void:
	var cur := vehicle()
	var gp := screen == "pick"
	# Garage (« pick ») : tout le catalogue ; la réserve d'une arène ne vaut qu'à l'étape Véhicule de « Jouer ».
	var ar := -1 if gp else Arena.valid(int(SaveGame.pref("arena")))
	var ok := Shop.allowed(ar, cur)
	if gp:
		_header("Garage")
	else:
		_header("Jouer", [_steps(2)])
	var sw := _side_w(300.0, 0.4, 540.0)
	var side := _panel(Vector4(8, 8, 6, 4) if _thin else Vector4(10, 10, 8, 10))
	var sv := _vbox(4 if _thin else 8)
	# Arène réservée (Alaska : transmission intégrale, d'après la donnée physique « drive ») : la règle est écrite
	# au-dessus de la liste, les véhicules refusés sont grisés, et « Suivant » attend un véhicule admis.
	var ak := Arena.valid(int(SaveGame.pref("arena")))
	var lim := not gp and Arena.allowed_types(ak).size() < VehicleTypes.TYPES.size()
	var ok_cur := not lim or Arena.allows(ak, cur)
	if lim:
		var msg := "%s : transmission intégrale obligatoire · %d véhicules admis" % [Arena.TITLES[ak], Arena.allowed_types(ak).size()]
		if not ok_cur:
			msg = "%s (%s) n'est pas admis en %s : choisis un véhicule à transmission intégrale." % [
				VehicleTypes.TYPES[cur]["name"], VehicleTypes.drive_name(cur), Arena.TITLES[ak]]
		var note := PanelContainer.new()
		note.add_theme_stylebox_override("panel", UiTheme.box(Color("3a2410") if not ok_cur else Color(0, 0, 0, 0.35),
			UiTheme.ORG if not ok_cur else UiTheme.LINE, 1, 10, Vector4(10, 5, 10, 5)))
		note.add_child(_wrap(UiTheme.label(msg, 16, Color("ffb27a") if not ok_cur else UiTheme.SOFT, UiTheme.barlow_bold())))
		sv.add_child(note)
	var aw := (sw if _land else _cw) - 20.0
	var two := aw < 560.0  # sept onglets : deux rangées (4 + 3) quand une seule ne tient pas
	var tabs := _vbox(4)
	var row: HBoxContainer = null
	for i in CATS.size():
		var c: Array = CATS[i]
		if row == null or (two and i == 4):
			row = HBoxContainer.new()
			row.add_theme_constant_override("separation", 4)
			tabs.add_child(row)
		var cid: String = c[0]
		var list: Array = c[2]
		# Catégorie sans véhicule admis dans l'arène (Pacific Fury) : l'onglet reste lisible mais ne choisit aucun
		# véhicule. Ailleurs dans une arène réservée, l'onglet prend son premier véhicule admis.
		var open := Shop.cat_allowed(ar, cid)
		var tfs := 19 if not two else (17 if aw >= 310.0 else 15)
		var tp := 5 if not two else 1
		var b := UiTheme.button(c[1], func() -> void:
			_cat = cid
			if open and not list.has(vehicle()):
				var pick: String = list[0]
				for v: String in list:          # Pacific Fury : le premier véhicule admis de l'onglet
					if Shop.allowed(ar, v):
						pick = v
						break
				if lim:             # Alaska : le premier véhicule admis de l'onglet, s'il y en a un
					for vid: String in list:
						if Arena.allows(ak, vid):
							pick = vid
							break
					if not Arena.allows(ak, pick) and ok_cur:
						render()        # aucun véhicule admis dans cet onglet : on garde le véhicule admis déjà choisi
						return
				_set_pref("vehicle", pick, true)
			else:
				render(), tfs, 38 if two else 46)
		if not open:
			b.modulate.a = 0.5
		b.toggle_mode = true
		b.button_pressed = cid == _cat
		b.add_theme_font_override("font", UiTheme.anton_lh(tfs))
		UiTheme.style_toggle(b, UiTheme.box(Plaque.BLACK, UiTheme.LINE, 2, 10, Vector4(tp, 0, tp, 0)),
			UiTheme.box(Color("3a2410"), UiTheme.ORG, 2, 10, Vector4(tp, 0, tp, 0)), UiTheme.SOFT, UiTheme.INK)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(b)
	sv.add_child(tabs)
	var avail := (sw if _land else _cw) - 18.0 - 12.0
	var cols := 3 if avail < 400.0 else _cols(avail, 128.0, 8.0, 3, 4)
	var cell := (avail - 8.0 * (cols - 1)) / cols
	var open_cat := Shop.cat_allowed(ar, _cat)
	var body := _vbox(10)
	if not ok or not open_cat:
		# Arène réservée : la raison, un véhicule admis à prendre d'un geste, ou le retour au choix de l'arène.
		# Rien n'est remplacé d'office. Le message passe avant la liste, où les véhicules refusés sont estompés.
		var nb := _vbox(10)
		nb.add_child(_wrap(UiTheme.label("%s : %s seulement" % [Arena.TITLES[ar], Shop.arena_cats_text(ar)], 22, WARN, UiTheme.anton_lh(22, 1.15))))
		var why := "Cette catégorie n'y roule pas." if ok else "%s (%s) n'y est pas admis : aucun véhicule n'est remplacé à ta place." % [VehicleTypes.TYPES[cur]["name"], VehicleTypes.drive_name(cur).to_lower()]
		nb.add_child(_wrap(UiTheme.label(why + " Prends un véhicule admis, ou change d'arène.", 17, UiTheme.SOFT)))
		var pick := cur if ok else Shop.eligible(ar, cur)
		nb.add_child(UiTheme.cta(("Revenir à %s" if ok else "Prendre %s") % VehicleTypes.TYPES[pick]["name"], func() -> void:
			_cat = _catalogue(pick)
			if pick != vehicle():
				_set_pref("vehicle", pick, true)
			else:
				render(), 20, 50))
		nb.add_child(UiTheme.sec("Changer d'arène", func() -> void: go("play")))
		body.add_child(nb)
	if open_cat:
		var grid := _grid(cols, 8)
		for c in CATS:
			if c[0] != _cat:
				continue
			for id in c[2]:
				var card := _veh_card(id, id == cur, cell, lim and not Arena.allows(ak, id))
				if not Shop.allowed(ar, id):
					card.modulate.a = 0.45      # refusé dans l'arène : lisible et sélectionnable, le message l'explique
				grid.add_child(card)
				if id == cur and ok:
					_show = card
		body.add_child(grid)
	sv.add_child(_vscroll(body))
	side.add_child(sv)
	var acts := _hbox(10)
	if not gp:
		var cust := UiTheme.sec("Personnaliser", func() -> void:
			_from = "veh"
			go("garage"))
		if _thin:
			cust.text = "🔧"
			cust.custom_minimum_size.x = 56
		else:
			cust.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		acts.add_child(cust)
	var nx := UiTheme.cta("Personnaliser ▸" if gp else "Suivant ▸", func() -> void: go("garage" if gp else "ready"), 22, 54)
	nx.disabled = not ok
	if not ok_cur:
		nx.text = "Choisis un 4x4"
		nx.disabled = true
	nx.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	acts.add_child(nx)
	_car_layout(side, _veh_info(not _short and (_land or _h >= 900.0), (_cw - sw - 18.0) if _land else _cw), acts, false, sw, 0.175 if _thin else 0.25)


## off : véhicule refusé dans l'arène choisie (grisé, étiqueté de sa transmission, non sélectionnable).
func _veh_card(id: String, on: bool, cell: float, off := false) -> Tap:
	var t: Dictionary = VehicleTypes.TYPES[id]
	var bg := UiTheme.ORG if on else Plaque.BLACK
	var b := _tap(bg, bg, UiTheme.ORG if on else UiTheme.LINE, 2, 11, Vector4(2, 2, 2, 3))
	if on:
		b.ring = Color("ff6a1366")
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.pressed.connect(func() -> void:
		if id != vehicle() and not off:
			_set_pref("vehicle", id, true))
	var v := _vbox(0)
	var vg := _vignette(id, cell - 4.0)
	if off:
		if not on:
			b.modulate = Color(1, 1, 1, 0.42)
		var tag := PanelContainer.new()
		tag.add_theme_stylebox_override("panel", UiTheme.box(Color(Plaque.BLACK, 0.9), Color(0, 0, 0, 0), 0, 8, Vector4(6, 0, 6, 0)))
		tag.add_child(UiTheme.label(VehicleTypes.drive_name(id), 13, Color("ffb27a"), UiTheme.barlow_bold()))
		tag.position = Vector2(4, 4)
		var hold := Control.new()       # hors mise en page : l'étiquette reste dans le coin de la vignette
		hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hold.add_child(tag)
		vg.add_child(hold)
	v.add_child(vg)
	# Téléphone debout : nom sur une ligne en Barlow, pour montrer plus de rangées.
	var f: Font = UiTheme.barlow_bold() if _thin else UiTheme.anton()
	var fs := _fit_fs(t["name"], f, 17 if _thin else (18 if cell >= 120.0 else 16), cell - 12.0)
	while _thin and fs > 15 and f.get_string_size(t["name"], HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > cell - 12.0:
		fs -= 1
	var l := _fill(UiTheme.label(t["name"], fs, UiTheme.DARK if on else UiTheme.INK, f if _thin else UiTheme.anton_lh(fs, 1.2)))
	if _thin:
		l.add_theme_constant_override("line_spacing", -3)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.size_flags_vertical = Control.SIZE_EXPAND_FILL
	l.add_theme_stylebox_override("normal", UiTheme.box(Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 0, Vector4(2, 1, 2, 2) if _thin else Vector4(2, 5, 2, 4)))
	v.add_child(l)
	b.add_child(_ignore(v))
	return b


# ---------------------------------------------------------------- jouer · 3 : départ

func _ready_scr() -> void:
	_header("Jouer", [_steps(3)])
	var cur := Arena.valid(int(SaveGame.pref("arena")))
	var sw := _side_w(320.0, 0.42, 520.0)
	_optw = (sw if _land else _cw) - 44.0
	var tight := _thin or _short      # téléphone : libellés à gauche, tout tient sans glisser
	var lw := 84.0 if tight else 120.0
	var low := _thin and _h < 600.0
	var side := _panel(Vector4(12, 6, 12, 6) if low else Vector4(12, 10, 12, 10) if tight else Vector4(16, 14, 16, 14))
	var sv := _vbox(4 if low else (8 if tight else 14))
	if not _short and (not _thin or _h >= 600.0):
		sv.add_child(_cap("Réglages du match"))
	# Jamais plus d'adversaires que de modèles admis dans l'arène (Alaska : 19 transmissions intégrales).
	var omax := clampi(Arena.allowed_types(cur).size(), 3, max_opponents())
	var opp := clampi(int(SaveGame.pref("opponents")), 3, omax)
	_opt(sv, "Adversaires", _stepper(opp, 3, omax, func(v: int) -> void: _set_pref("opponents", v)), lw)
	_opt(sv, "Difficulté", _seg(DIFFS, SaveGame.pref("difficulty"), func(v: Variant) -> void: _set_pref("difficulty", v)), lw)
	_hour_weather(sv, lw)
	var gain := UiTheme.label("Victoire : +%d ★ · +%d ★ par véhicule détruit" % [Shop.WIN_POINTS.get(SaveGame.pref("difficulty"), 300), Shop.KILL_POINTS], 16, UiTheme.DIM)
	var snug := _thin and _h >= 540.0 and _w >= 340.0
	if snug and _h < 600.0:      # très peu de hauteur : seulement les réglages
		gain.free()
	else:
		sv.add_child(_wrap(gain))
	side.add_child(sv if snug else _vscroll(sv))
	# Sous le véhicule : arène, véhicule et mode choisis (chacun ramène à son étape).
	var info := _panel(Vector4(10, 6, 6, 6) if _thin else Vector4(10, 8, 10, 8))
	var nfs := 20 if not _thin else (19 if _w >= 380.0 else 17)
	var ih := HFlowContainer.new()
	ih.add_theme_constant_override("h_separation", 4 if _thin else 12)
	ih.add_theme_constant_override("v_separation", 8)
	var ar := _tap(Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 10, Vector4(2, 2, 8, 2))
	ar.pressed.connect(func() -> void: go("play"))
	var ah := _hbox(10)
	if not _thin:
		var th := _thumb_rect(cur, 46)
		th.custom_minimum_size.x = 74
		th.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		ah.add_child(th)
	var av := _vbox(0)
	av.add_child(_cap("Arène"))
	av.add_child(UiTheme.label(Arena.TITLES[cur], nfs, UiTheme.INK, UiTheme.anton_lh(nfs, 1.1)))
	ah.add_child(av)
	ar.add_child(_ignore(ah))
	ih.add_child(ar)
	var ve := _tap(Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 10, Vector4(6, 2, 8, 2))
	ve.pressed.connect(func() -> void: go("veh"))
	var vv := _vbox(0)
	vv.add_child(_cap("Véhicule"))
	vv.add_child(UiTheme.label(VehicleTypes.TYPES[vehicle()]["name"], nfs, UiTheme.INK, UiTheme.anton_lh(nfs, 1.1)))
	ve.add_child(_ignore(vv))
	ih.add_child(ve)
	var mo := _tap(Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 10, Vector4(6, 2, 8, 2))
	mo.pressed.connect(func() -> void: go("play"))
	var mv := _vbox(0)
	mv.add_child(_cap("Mode"))
	var mn := ""
	for m in MODES:
		if m[0] == mode():
			mn = m[1]
	mv.add_child(UiTheme.label(mn, nfs, mode_color(mode()), UiTheme.anton_lh(nfs, 1.1)))
	mo.add_child(_ignore(mv))
	ih.add_child(mo)
	info.add_child(ih)
	var acts := _hbox(10)
	var cust := UiTheme.sec("Personnaliser", func() -> void:
		_from = "ready"
		go("garage"))
	acts.add_child(cust)
	# Largeur sous le véhicule : à côté du panneau en paysage, tout l'écran en portrait.
	var colw := (_cw - sw - 18.0) if _land else _cw
	var go_b := UiTheme.cta("ENTRER DANS L'ARÈNE ▸", _try_start, 26 if colw >= 520.0 else 20, 58)
	go_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	acts.add_child(go_b)
	if colw < 470.0:
		cust.text = "🔧"
		cust.custom_minimum_size.x = 56
	_car_layout(side, info, acts, true, sw, 0.22, snug)


# ---------------------------------------------------------------- garage

func _cust(k: String, v: Variant) -> void:
	SaveGame.set_cust(mode(), k, v, vehicle())
	_pending = {}
	render()
	showroom_changed.emit()


func _ask_buy(id: String, n: String, price: int, apply: Callable) -> void:
	_pending = {"id": id, "n": n, "p": price, "apply": apply}
	render()


func _garage() -> void:
	var md := mode()
	var fury := md == "fury"
	if fury and _gtab == "skin":
		_gtab = "paint"
	var ms: Array = []
	for m in MODES:
		ms.append([m[0], m[1]])
	var mseg := _seg(ms, md, func(v: Variant) -> void:
		if v != mode():
			_set_pref("mode", v, true), 15)
	if _cw >= 620.0:
		mseg.custom_minimum_size.x = minf(300.0, _cw - 8.0)
		_header("Garage", [mseg, _points_pill() if _cw >= 760.0 else _pill("★ " + _thousands(SaveGame.points()), GOLD)])
	else:
		# Écran étroit : les modes sur toute la largeur, sous le titre et les points.
		_header("Garage", [_pill("★ " + _thousands(SaveGame.points()), GOLD)])
		mseg.custom_minimum_size.x = _cw
		_head.add_child(mseg)
	var sw := _side_w(330.0, 0.38, 470.0)
	# Panneau des réglages : onglets, contenu qui défile, bas du panneau.
	var side := _panel(Vector4(0, 0, 0, 0))
	var sv := _vbox(0)
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 0)
	for t in [["paint", "Peinture", "🎨"], ["deco", "Guerre" if fury else "Déco", "✎"], ["kit", "Équipements", "🔧"], ["skin", "Skins", "★"]]:
		if t[0] == "skin" and fury:
			continue
		var tid: String = t[0]
		var on := _gtab == tid
		var b := _tap(Color(UiTheme.ORG, 0.1) if on else Color(0, 0, 0, 0), Color(UiTheme.ORG, 0.1) if on else Color(0, 0, 0, 0),
			Color(0, 0, 0, 0), 0, 14, Vector4(4, 6, 4, 6))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void:
			_gtab = tid
			_pending = {}
			render())
		var v := _vbox(0)
		var ic := UiTheme.label(t[2], 20, UiTheme.ORG if on else UiTheme.DIM)
		ic.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(ic)
		var tl := UiTheme.label(t[1], 16, UiTheme.INK if on else UiTheme.DIM, UiTheme.barlow_bold())
		tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(tl)
		var under := ColorRect.new()
		under.color = UiTheme.ORG if on else Color(0, 0, 0, 0)
		under.custom_minimum_size = Vector2(0, 3)
		v.add_child(under)
		b.add_child(_ignore(v))
		tabs.add_child(b)
	sv.add_child(tabs)
	var sep := ColorRect.new()
	sep.color = UiTheme.LINE
	sep.custom_minimum_size = Vector2(0, 2)
	sep.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sv.add_child(sep)
	var body := _vbox(16)
	var pw := (sw if _land else _cw) - 32.0 - 12.0
	match _gtab:
		"paint": _g_paint(body, pw)
		"deco": _g_deco(body, pw)
		"kit": _g_kit(body)
		"skin": _g_skins(body, pw)
	var bm := MarginContainer.new()
	for s in ["left", "right", "top"]:
		bm.add_theme_constant_override("margin_" + s, 14)
	bm.add_theme_constant_override("margin_bottom", 4)
	bm.add_child(body)
	var sc := _vscroll(bm)
	sv.add_child(sc)
	side.add_child(sv)
	# Sous le véhicule : son nom et « Valider » (le véhicule se choisit sur la page d'avant).
	var info := _panel(Vector4(14, 8, 10, 10))
	var nh := _hbox(10)
	var t: Dictionary = VehicleTypes.TYPES[vehicle()]
	var nv := _vbox(0)
	nv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nv.add_child(_fill(UiTheme.label(t["name"], 24, UiTheme.INK, UiTheme.anton_lh(24, 1.1))))
	if _land and not _short:
		nv.add_child(_fill(UiTheme.label(t["desc"], 16, UiTheme.DIM)))
	nh.add_child(nv)
	var ok := UiTheme.cta("Valider ▸", back, 20, 44)
	ok.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nh.add_child(ok)
	info.add_child(nh)
	_car_layout(side, info, null, true, sw, 0.22 if not _thin else 0.19)
	if not _pending.is_empty():
		_buy_modal()


## Titre d'une partie d'un onglet, avec un texte à droite.
func _sect(parent: Control, title: String, right := "", right_col := UiTheme.DIM) -> VBoxContainer:
	var v := _vbox(9)
	var h := _hbox(8)
	var l := _cap(title)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(l)
	if right != "":
		h.add_child(_cap(right, right_col))
	v.add_child(h)
	parent.add_child(v)
	return v


static func _swatches(gap := 10) -> HFlowContainer:
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", gap)
	f.add_theme_constant_override("v_separation", gap)
	return f


func _g_paint(body: VBoxContainer, pw: float) -> void:
	var md := mode()
	var c := SaveGame.cust(md, vehicle())
	var sk_on: bool = md != "fury" and String(c.get("sk", "")) != ""
	var free := _swatches()
	var cols: Array = (Shop.BODY[md] as Array).duplicate()
	if VehicleTypes.REAL[vehicle()].has("col"):
		cols.push_front(VehicleTypes.REAL[vehicle()]["col"])      # couleur d'origine du véhicule
	for col in cols:
		var cv: int = col
		free.add_child(_dot(Shop.color(cv), cv == c["base"] and not sk_on, func() -> void: _paint(cv), int(Shop.finish(md, cv, vehicle())[0])))
	_sect(body, "Couleurs gratuites").add_child(free)
	var prem := _grid(_cols(pw, 120.0, 8.0, 2, 3), 8)
	for p in Shop.premium(md):
		var cv: int = p[0]
		var pn: String = p[1]
		var owned := SaveGame.owns("col:%d" % cv)
		var b := _item_card(cv == c["base"] and not sk_on and owned)
		b.pressed.connect(func() -> void:
			if owned:
				_paint(cv)
			else:
				_ask_buy("col:%d" % cv, "Peinture " + pn, Shop.PREMIUM_PRICE, func() -> void: _paint(cv)))
		var h := _hbox(8)
		var d := ColorDot.new()
		d.color = Shop.color(cv)
		d.fin = int(p[2])
		d.tone2 = Shop.color(int(p[3]))
		d.custom_minimum_size = Vector2(28, 28)
		d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(d)
		h.add_child(_name_state(pn, owned, Shop.PREMIUM_PRICE, "Acquise"))
		b.add_child(_ignore(h))
		prem.add_child(b)
	_sect(body, "Peintures premium", "%d ★ chacune" % Shop.PREMIUM_PRICE, GOLD).add_child(prem)
	if sk_on:
		body.add_child(_wrap(UiTheme.label("Un skin est posé : choisir une couleur l'enlève.", 16, UiTheme.DIM)))


## Couleur de carrosserie choisie : enlève le skin (il remplace la peinture).
func _paint(cv: int) -> void:
	if mode() != "fury":
		SaveGame.set_cust(mode(), "sk", "")
	_cust("base", cv)


## Nom d'un objet et son état (acquis, ou prix avec cadenas).
func _name_state(n: String, owned: bool, price: int, got := "Acquis") -> VBoxContainer:
	var v := _vbox(0)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	v.add_child(_fill(UiTheme.label(n, 17, UiTheme.INK if owned else UiTheme.SOFT, UiTheme.barlow_bold())))
	v.add_child(UiTheme.label(("✓ " + got) if owned else ("🔒 %d ★" % price), 15, OWNED if owned else GOLD, UiTheme.barlow_bold()))
	return v


func _item_card(on: bool) -> Tap:
	var b := _tap(Color("3a2410") if on else Color(0, 0, 0, 0.35), Color("3a2410") if on else Color(0, 0, 0, 0.35),
		UiTheme.ORG if on else UiTheme.LINE, 1.5 if not on else 2.0, 10, Vector4(8, 7, 8, 7))
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return b


func _dot(col: Color, on: bool, cb: Callable, fin := -1) -> Button:
	var s := UiTheme.swatch(col, on, false, cb, fin)
	s.custom_minimum_size = Vector2(40, 40)
	return s


func _g_deco(body: VBoxContainer, pw: float) -> void:
	var md := mode()
	var fury := md == "fury"
	var c := SaveGame.cust(md, vehicle())
	var key := "w" if fury else "t"
	var tiles := _grid(_cols(pw, 110.0, 8.0, 2, 3), 8)
	for l in Shop.LIVERIES[md]:
		var lv: int = l[0]
		var on := lv == int(c[key])
		var b := _item_card(on)
		b.pressed.connect(func() -> void: _cust(key, lv))
		var v := _vbox(5)
		var pv := LivTile.new()
		pv.kind = lv
		pv.fury = fury
		pv.base = Shop.color(int(c["base"]))
		pv.c2 = Shop.color(int(c["c2"]))
		pv.c3 = Shop.color(int(c.get("c3", c["c2"])))
		pv.custom_minimum_size = Vector2(0, 30)
		v.add_child(pv)
		var tl := _fill(UiTheme.label(l[1], 16, UiTheme.INK if on else UiTheme.SOFT, UiTheme.barlow_bold()))
		tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(tl)
		b.add_child(_ignore(v))
		tiles.add_child(b)
	_sect(body, "Peinture de guerre" if fury else "Motif").add_child(tiles)
	var c2 := _swatches()
	for col in Shop.DECO:
		var cv: int = col
		c2.add_child(_dot(Shop.color(cv), cv == c["c2"], func() -> void: _cust("c2", cv)))
	_sect(body, "Couleur de la peinture" if fury else "Couleur du motif").add_child(c2)
	if not fury:
		var c3 := _swatches()
		for col in Shop.DECO:
			var cv: int = col
			c3.add_child(_dot(Shop.color(cv), cv == c["c3"], func() -> void: _cust("c3", cv)))
		_sect(body, "Liseré").add_child(c3)
	_sect(body, "Numéro").add_child(_stepper(int(c["num"]), 1, 99, func(v: int) -> void: _cust("num", v), true))
	if md != "fury" and String(c.get("sk", "")) != "":
		body.add_child(_wrap(UiTheme.label("Un skin est posé : il cache la peinture et le motif.", 16, UiTheme.DIM)))


func _g_kit(body: VBoxContainer) -> void:
	var md := mode()
	var kit: Array = SaveGame.cust(md)["kit"]
	var items: Array = Shop.ITEMS["fury" if md == "fury" else "classic"]
	var own := _vbox(8)
	var shop := _vbox(8)
	var nm := 0
	for it in items:
		var id: String = it["id"]
		var owned := SaveGame.owns(id)
		var on := owned and kit.has(id)
		nm += int(on)
		var row := _item_card(false)
		var h := _hbox(12)
		var ic := PanelContainer.new()
		ic.add_theme_stylebox_override("panel", UiTheme.box(Color("3a2d20"), Color(0, 0, 0, 0), 0, 10, Vector4.ZERO))
		ic.custom_minimum_size = Vector2(38, 38)
		var il := UiTheme.label(ICONS.get(id, "◆"), 19, UiTheme.INK if owned else UiTheme.DIM)
		il.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		il.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		ic.add_child(il)
		h.add_child(ic)
		var v := _vbox(0)
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		v.add_child(_fill(UiTheme.label(it["n"], 17, UiTheme.INK if owned else UiTheme.SOFT, UiTheme.barlow_bold())))
		if owned:
			v.add_child(UiTheme.label("Monté sur le véhicule" if on else "Au garage", 15, UiTheme.DIM))
		h.add_child(v)
		if owned:
			var sw := Switch.new()
			sw.on = on
			sw.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			h.add_child(sw)
			row.pressed.connect(func() -> void: _toggle_kit(id, false))
		else:
			var pr := PanelContainer.new()
			pr.add_theme_stylebox_override("panel", UiTheme.box(Color(UiTheme.ORG, 0.12), UiTheme.ORG, 1, 9, Vector4(10, 4, 10, 4)))
			pr.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			pr.add_child(UiTheme.label("%d ★" % int(it["p"]), 17, GOLD, UiTheme.barlow_bold()))
			h.add_child(pr)
			row.pressed.connect(func() -> void: _ask_buy(id, it["n"], it["p"], func() -> void: _toggle_kit(id, true)))
		row.add_child(_ignore(h))
		(own if owned else shop).add_child(row)
	if own.get_child_count() > 0:
		_sect(body, "Tes équipements", "%d monté%s" % [nm, "s" if nm > 1 else ""]).add_child(own)
	if shop.get_child_count() > 0:
		_sect(body, "Boutique").add_child(shop)


func _g_skins(body: VBoxContainer, pw: float) -> void:
	var c := SaveGame.cust(mode(), vehicle())
	var cur: String = c.get("sk", "")
	body.add_child(_wrap(UiTheme.label("Un skin remplace la peinture et la déco.", 16, UiTheme.DIM)))
	var grid := _grid(_cols(pw, 150.0, 8.0, 1, 3), 8)
	var none := _item_card(cur == "")
	none.pressed.connect(func() -> void: _cust("sk", ""))
	var nh := _hbox(10)
	var nd := ColorDot.new()
	nd.color = Shop.color(int(c["base"]))
	nd.square = true
	nd.custom_minimum_size = Vector2(32, 32)
	nd.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nh.add_child(nd)
	var nv := _vbox(0)
	nv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nv.add_child(UiTheme.label("Aucun", 17, UiTheme.INK, UiTheme.barlow_bold()))
	nv.add_child(UiTheme.label("Ta peinture", 15, UiTheme.DIM, UiTheme.barlow_bold()))
	nh.add_child(nv)
	none.add_child(_ignore(nh))
	grid.add_child(none)
	var vcat: String = VehicleTypes.TYPES[vehicle()]["cat"]
	for s in Shop.SKINS:
		if s.has("cat") and s["cat"] != vcat:
			continue
		var id: String = s["id"]
		var owned := SaveGame.owns("sk:" + id)
		var b := _item_card(cur == id and owned)
		b.pressed.connect(func() -> void:
			if owned:
				_cust("sk", id)
			else:
				_ask_buy("sk:" + id, "Skin " + s["n"], s["p"], func() -> void: _cust("sk", id)))
		var h := _hbox(10)
		var d := ColorDot.new()
		d.color = Shop.color(int(s["base"]))
		d.square = true
		d.custom_minimum_size = Vector2(32, 32)
		d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(d)
		h.add_child(_name_state(s["n"], owned, int(s["p"])))
		b.add_child(_ignore(h))
		grid.add_child(b)
	body.add_child(grid)


## Fenêtre d'achat : prix, points, solde après achat.
func _buy_modal() -> void:
	_modal = Control.new()
	_modal.set_anchors_preset(Control.PRESET_FULL_RECT)
	_modal.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_modal)
	var dim := ColorRect.new()
	dim.color = Color(0.04, 0.03, 0.02, 0.72)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and not e.is_pressed():
			_pending = {}
			render())
	_modal.add_child(dim)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_modal.add_child(cc)
	var pan := _panel(Vector4(22, 18, 22, 20))
	pan.custom_minimum_size.x = minf(440.0, _w - 24.0)
	var v := _vbox(10)
	var price: int = _pending["p"]
	var pts := SaveGame.points()
	var ok := pts >= price
	v.add_child(_cap("Boutique"))
	v.add_child(_wrap(UiTheme.label(_pending["n"], 30, UiTheme.INK, UiTheme.anton_lh(30, 1.1))))
	for r in [["Prix", "%d ★" % price, GOLD], ["Tes points", "%s ★" % _thousands(pts), UiTheme.INK],
			["Après achat", ("%s ★" % _thousands(pts - price)) if ok else "il t'en manque %d" % (price - pts), UiTheme.INK if ok else Color("ff8a6a")]]:
		var h := _hbox(8)
		var l := UiTheme.label(r[0], 18, UiTheme.SOFT)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		h.add_child(UiTheme.label(r[1], 18, r[2], UiTheme.barlow_bold()))
		v.add_child(h)
	var bh := _hbox(10)
	var cancel := UiTheme.back("Annuler", func() -> void:
		_pending = {}
		render())
	cancel.custom_minimum_size.y = 54
	cancel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bh.add_child(cancel)
	var buy := UiTheme.cta("Acheter", func() -> void:
		var p := _pending
		if SaveGame.buy(p["id"], p["p"]):
			_pending = {}
			(p["apply"] as Callable).call(), 24, 54)
	buy.disabled = not ok
	buy.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bh.add_child(buy)
	_vgap(v, 4)
	v.add_child(bh)
	pan.add_child(v)
	cc.add_child(pan)


func _toggle_kit(id: String, force: bool) -> void:
	var kit: Array = (SaveGame.cust(mode())["kit"] as Array).duplicate()
	if force or not kit.has(id):
		if not kit.has(id):
			kit.append(id)
	else:
		kit.erase(id)
	_cust("kit", kit)


# ---------------------------------------------------------------- pilote

func _pilot() -> void:
	var p := SaveGame.profile()
	var first: bool = p["name"] == ""
	_header("Crée ton pilote" if first else "Pilote", [] if first else [_points_pill()], not first)
	if _look.is_empty():
		_look = CarPilot.mine()
	var wide := _cw >= 600.0
	var pw := minf(680.0, _cw - 12.0)
	var pan := _panel(Vector4(18, 10, 18, 10) if _short else (Vector4(18, 14, 18, 14) if wide else Vector4(18, 16, 18, 18)))
	pan.custom_minimum_size.x = pw
	pan.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var v := _vbox(10 if _short else (12 if wide else 16))

	# Aperçu à gauche ; pseudo et réglages à droite, ou réglages dessous sur un écran étroit.
	var fr := UiBox.make(Color("6e4c2d"), Color("2a1c12"), Color(0, 0, 0, 0), 0, 12, Vector4.ZERO)
	fr.custom_minimum_size = Vector2(clampf(pw * 0.3, 150.0, 200.0) if wide else 112.0, 124.0)
	_pilot_art = PilotArt.new(_look, true)
	fr.add_child(_pilot_art)
	var nv := _vbox(8)
	nv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nv.add_child(_cap("Pseudo"))
	_pilot_edit = LineEdit.new()
	_pilot_edit.max_length = 14
	_pilot_edit.placeholder_text = "Ton nom"
	_pilot_edit.text = p["name"]
	_pilot_edit.custom_minimum_size = Vector2(0, 48)
	_pilot_edit.text_submitted.connect(func(_t: String) -> void: _save_pilot())
	WebText.attach(_pilot_edit)
	nv.add_child(_pilot_edit)
	_pilot_msg = _wrap(UiTheme.label("", 17, Color("ffb27a")))
	_pilot_msg.visible = false
	nv.add_child(_pilot_msg)
	if first and _pilot_edit.focus_mode != Control.FOCUS_NONE and not Phone.app():     # téléphone : le clavier s'ouvrirait tout seul
		# Une reconstruction du menu peut retirer le champ avant le prochain tour.
		var field := _pilot_edit
		(func() -> void:
			if is_instance_valid(field) and field == _pilot_edit and field.is_visible_in_tree():
				field.grab_focus()
		).call_deferred()
	_pilot_opt = _vbox(12 if wide else 14)
	_pilot_opt.set_meta("w", pw - 36.0 - (fr.custom_minimum_size.x + 18.0 if wide else 0.0))
	_fill_pilot()
	var top := _hbox(18 if wide else 16)
	top.add_child(fr)
	if wide:
		var side := _vbox(12)
		side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		side.add_child(nv)
		side.add_child(_pilot_opt)
		top.add_child(side)
		v.add_child(top)
	else:
		top.add_child(nv)
		v.add_child(top)
		v.add_child(_pilot_opt)

	var objs := 0
	for id in p["owned"]:
		if not String(id).begins_with("col:"):
			objs += 1
	var grid := _grid(3, 8)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for e in [["Points", _thousands(int(p["pts"]))], ["Victoires", str(SaveGame.wins())], ["Objets", str(objs)]]:
		var sp := PanelContainer.new()
		sp.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.4), Color(0, 0, 0, 0), 0, 10, Vector4(12, 8, 12, 8)))
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var sv := _vbox(0)
		sv.add_child(UiTheme.label(e[0], 15, UiTheme.DIM))
		sv.add_child(UiTheme.label(e[1], 26, UiTheme.INK, UiTheme.anton()))
		sp.add_child(sv)
		grid.add_child(sp)
	var save := UiTheme.cta("Enregistrer", _save_pilot, 24, 54)
	if wide:
		var foot := _hbox(18)
		save.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		foot.add_child(grid)
		foot.add_child(save)
		v.add_child(foot)
	else:
		v.add_child(grid)
		v.add_child(save)
	pan.add_child(v)
	var holder := _vbox(0)
	holder.add_child(pan)
	var sc := _vscroll(holder)
	sc.set_anchors_preset(Control.PRESET_FULL_RECT)
	_body.add_child(sc)


## Tenue du pilote : onglets, puis couleurs ou motifs (redessinés seuls : garde le pseudo en cours de saisie).
func _fill_pilot() -> void:
	_pilot_art.look = _look.duplicate()
	for c in _pilot_opt.get_children():
		_pilot_opt.remove_child(c)
		c.queue_free()
	var w: float = _pilot_opt.get_meta("w")
	var tabs := _seg([["h", "Casque"], ["m", "Motif"], ["s", "Combinaison"], ["a", "Détails"]], _look_tab, func(k: String) -> void:
		_look_tab = k
		_fill_pilot.call_deferred())
	if w < 400.0:                                      # téléphone : les quatre onglets sur une ligne
		for b: Button in tabs.find_children("*", "Button", true, false):
			for st in ["normal", "hover", "pressed", "hover_pressed"]:
				var sb := b.get_theme_stylebox(st).duplicate() as StyleBox
				sb.content_margin_left = 6.0
				sb.content_margin_right = 6.0
				b.add_theme_stylebox_override(st, sb)
	_pilot_opt.add_child(tabs)
	var row := _swatches(10)
	row.custom_minimum_size.y = 52.0 if w >= 390.0 else 90.0   # même hauteur dans tous les onglets
	var pick := func(x: int) -> void:
		_look[_look_tab] = x
		_fill_pilot.call_deferred()
	if _look_tab == "m":
		var side := clampf((w - 51.0) / 6.0, 36.0, 52.0)
		for i in CarPilot.MOTIFS.size():
			var on := i == int(_look["m"])
			var t := _tap(Color(0, 0, 0, 0.4), Color(0, 0, 0, 0.4), UiTheme.ORG if on else Color(0, 0, 0, 0), 3, 12, Vector4(5, 5, 5, 5))
			t.custom_minimum_size = Vector2.ONE * side
			t.pressed.connect(pick.bind(i))
			var l := _look.duplicate()
			l["m"] = i
			t.add_child(PilotArt.new(l))
			row.add_child(t)
	else:
		for col: int in Shop.HELMETS:
			row.add_child(_dot(Shop.color(col), col == int(_look[_look_tab]), pick.bind(col)))
	_pilot_opt.add_child(row)


func _save_pilot() -> void:
	var n := " ".join(_pilot_edit.text.strip_edges().split(" ", false)).left(14)
	if n == "":
		_pilot_msg.text = "Choisis un pseudo pour ton pilote."
		_pilot_msg.visible = true
		_pilot_edit.grab_focus()
		return
	var p := SaveGame.profile()
	p["name"] = n
	p.merge({"helmet": _look["h"], "motif": _look["m"], "suit": _look["s"], "accent": _look["a"]}, true)
	SaveGame.save()
	go("home")


# ---------------------------------------------------------------- multijoueur

func _mp() -> void:
	_header("Multijoueur")
	var v := _vbox(14)
	var sc := _vscroll(v)
	sc.set_anchors_preset(Control.PRESET_FULL_RECT)
	_body.add_child(sc)
	var cw := minf(900.0, _cw - 16.0)
	if not Net.online() and not Net.connecting():
		var cards := _grid(2 if cw >= 640.0 else 1, 16)
		cards.custom_minimum_size.x = cw
		cards.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		var hp := _panel(Vector4(20, 18, 20, 18))
		hp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var hv := _vbox(12)
		hv.add_child(UiTheme.label("Héberger", 30, UiTheme.INK, UiTheme.anton_lh(30)))
		hv.add_child(_wrap(UiTheme.label("Tu choisis le mode, l'arène et les bots, puis tu donnes ton adresse IP aux autres joueurs.", 17, UiTheme.SOFT)))
		hv.add_child(_spacer(true))
		hv.add_child(UiTheme.cta("Héberger une partie", func() -> void: Net.host(), 22, 54))
		hp.add_child(hv)
		cards.add_child(hp)
		var jp := _panel(Vector4(20, 18, 20, 18))
		jp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var jv := _vbox(12)
		jv.add_child(UiTheme.label("Rejoindre", 30, UiTheme.INK, UiTheme.anton_lh(30)))
		jv.add_child(_wrap(UiTheme.label("Entre l'adresse affichée chez l'hôte. Tu gardes ton véhicule (Jouer) et ton look (Garage).", 17, UiTheme.SOFT)))
		_ip_edit = LineEdit.new()
		_ip_edit.placeholder_text = "Adresse IP de l'hôte (ex. 192.168.1.20)"
		_ip_edit.text = str(SaveGame.pref("mpip"))
		_ip_edit.custom_minimum_size = Vector2(0, 48)
		WebText.attach(_ip_edit)
		var do_join := func(_t := "") -> void:
			SaveGame.set_pref("mpip", _ip_edit.text.strip_edges())
			Net.join(_ip_edit.text)
		_ip_edit.text_submitted.connect(do_join)
		jv.add_child(_ip_edit)
		jv.add_child(UiTheme.sec("Rejoindre", do_join))
		jp.add_child(jv)
		cards.add_child(jp)
		v.add_child(cards)
		if Net.status != "":
			v.add_child(_wrap(UiTheme.label(Net.status, 18, Color("ffb27a"))))
		var tip := _wrap(UiTheme.label("Si ça ne se connecte pas : autorise « Destruction Fury » (ou Godot) dans le pare-feu "
			+ "de l'ordinateur qui héberge, Windows ou macOS (port UDP %d). Par Internet, l'hôte doit ouvrir ce port sur sa box." % Net.PORT, 15, UiTheme.DIM))
		tip.custom_minimum_size.x = cw
		tip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		v.add_child(tip)
		return
	if Net.connecting():
		v.add_child(UiTheme.label(Net.status, 18, UiTheme.SOFT))
		var cb := UiTheme.back("Annuler", func() -> void: Net.leave())
		cb.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		v.add_child(cb)
		return
	var host := Net.is_host()
	var c: Dictionary = Net.cfg
	var mdn := {"classic": "Classique", "fury": "Fury", "nawak": "Nawak"}
	var n := Net.players.size()
	var st := "En attente d'autres joueurs… (tu peux aussi jouer seul contre les bots)" if n <= 1 else \
		"%d joueurs connectés · arène %s · mode %s" % [n, Arena.TITLES[int(c.get("ar", 0))], mdn.get(c.get("md", ""), "?")]
	v.add_child(_wrap(UiTheme.label(st, 18, UiTheme.SOFT)))
	if host:
		var ips := Net.local_ips()
		v.add_child(_wrap(UiTheme.label("Ton adresse IP à donner aux autres : %s" % (", ".join(ips) if not ips.is_empty() else "introuvable"), 18, UiTheme.ORG)))
	elif Net.status != "":
		v.add_child(_wrap(UiTheme.label(Net.status, 18, UiTheme.SOFT)))
	# Arène réservée : tant qu'un joueur a un véhicule refusé, l'hôte ne peut pas lancer (Net.start_game).
	var bad := Net.refused_players()
	if not bad.is_empty():
		v.add_child(_wrap(UiTheme.label("%s : véhicule non admis en %s. Transmission intégrale obligatoire : à choisir dans Jouer avant le lancement." % [
			", ".join(bad), Arena.TITLES[Arena.valid(int(c.get("ar", 0)))]], 18, Color("ffb27a"))))
	# Joueurs du salon (.mplist du jeu web).
	var ids: Array = Net.players.keys()
	ids.sort()
	var lar := Arena.valid(int(c.get("ar", SaveGame.pref("arena"))))
	var out: Array = Net.not_allowed()        # pilotes dont le véhicule n'est pas admis dans l'arène de l'hôte
	var list := _vbox(6)
	list.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	list.custom_minimum_size.x = minf(640.0, cw)
	for id in ids:
		var p: Dictionary = Net.players[id]
		var me := int(id) == Net.my_id()
		var pan := PanelContainer.new()
		pan.add_theme_stylebox_override("panel", UiTheme.box(Color(0, 0, 0, 0.47), UiTheme.ORG if me else UiTheme.LINE, 1, 10, Vector4(12, 8, 12, 8)))
		var r := _hbox(10)
		var dot := Dot.new()
		dot.color = Shop.color(int(p.get("hc", 0xff6a13)))
		r.add_child(dot)
		var nv := _vbox(0)
		nv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		nv.add_child(_fill(UiTheme.label(str(p.get("n", "Pilote")).left(14) + (" (toi)" if me else ""), 20, UiTheme.INK, UiTheme.anton_lh(20))))
		var ty: String = p.get("ty", "x4")
		var tn: String = VehicleTypes.TYPES[ty]["name"] if VehicleTypes.TYPES.has(ty) else "?"
		var no_pf := not Shop.allowed(lar, ty)        # Pacific Fury
		var p_ok := Arena.allows(lar, ty)          # Alaska : le véhicule refusé est signalé à tout le salon
		var where: String = "%s · %s" % [tn, "non admis dans " + Arena.TITLES[lar] if no_pf else Arena.TITLES[lar]]
		if not p_ok:
			where = "%s · non admis en %s (transmission intégrale obligatoire)" % [tn, Arena.TITLES[lar]]
		nv.add_child(_fill(UiTheme.label(where, 17, WARN if no_pf else UiTheme.DIM if p_ok else Color("ffb27a"))))
		r.add_child(nv)
		# État (.mpr em du jeu web) : « Prêt » en vert, sinon « En attente ».
		var rd := bool(p.get("rd", false))
		r.add_child(UiTheme.label(("Prêt" if rd else "En attente") + (" · hôte" if int(id) == 1 else ""), 16,
			Color("8fd16a") if rd else UiTheme.DIM, UiTheme.barlow_bold()))
		for x in r.get_children():
			(x as Control).size_flags_vertical = Control.SIZE_SHRINK_CENTER
		pan.add_child(r)
		list.add_child(pan)
	v.add_child(list)
	if not out.is_empty():
		# Arène réservée : dit qui doit changer, et propose à ce joueur un véhicule admis (rien n'est remplacé d'office).
		var wv := _vbox(8)
		wv.custom_minimum_size.x = minf(640.0, cw)
		wv.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		wv.add_child(_wrap(UiTheme.label("%s est réservée aux %s. À changer de véhicule avant le départ : %s." % [Arena.TITLES[lar], Shop.arena_cats_text(lar), ", ".join(out)], 17, WARN)))
		if not Shop.allowed(lar, vehicle()):
			var pick := Shop.eligible(lar, vehicle())
			var pb := UiTheme.sec("Prendre %s" % VehicleTypes.TYPES[pick]["name"], func() -> void:
				SaveGame.set_pref("vehicle", pick)
				_cat = _catalogue(pick)
				Net.send_info()
				render())
			pb.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
			wv.add_child(pb)
		v.add_child(wv)
	if host:
		var md := []
		for m in MODES:
			md.append([m[0], m[1]])
		var hs := _vbox(10)
		hs.custom_minimum_size.x = minf(640.0, cw)
		hs.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		_opt(hs, "Mode", _seg(md, mode(), func(val: Variant) -> void:
			SaveGame.set_pref("mode", val)
			Net.send_info()
			render()))
		var ars: Array = []
		for i in Arena.KINDS:
			ars.append([i, Arena.TITLES[i]])
		_opt(hs, "Arène", _seg(ars, Arena.valid(int(SaveGame.pref("arena"))), func(val: Variant) -> void:
			SaveGame.set_pref("arena", int(val))
			Net.send_info()
			render(), 15))
		var maxb := Net.max_cars(int(SaveGame.pref("arena"))) - 1
		_opt(hs, "Bots", _stepper(clampi(int(SaveGame.pref("mpbots")), 0, maxb), 0, maxb, func(val: int) -> void:
			SaveGame.set_pref("mpbots", val)
			Net.send_info()
			render()))
		v.add_child(hs)
	var bottom := HFlowContainer.new()
	bottom.add_theme_constant_override("h_separation", 10)
	bottom.add_theme_constant_override("v_separation", 10)
	bottom.custom_minimum_size.x = minf(640.0, cw)
	bottom.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	bottom.add_child(UiTheme.sec("Prêt ✓" if Net.lobby_ready else "Prêt", func() -> void: Net.toggle_ready()))
	if host:
		var go_b := UiTheme.cta("Lancer la partie", func() -> void: Net.start_game(), 24, 54)
		go_b.disabled = not out.is_empty()
		go_b.custom_minimum_size.x = 200
		go_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bottom.add_child(go_b)
	else:
		bottom.add_child(_wrap(UiTheme.label("En attente du lancement par l'hôte…", 18, Color("ffb27a"))))
	bottom.add_child(UiTheme.back("Quitter le salon", func() -> void: Net.leave()))
	v.add_child(bottom)
	var tip := _wrap(UiTheme.label("Chacun choisit son véhicule dans Jouer et son look au Garage. Celui qui héberge impose le mode, "
		+ "l'arène et le nombre de bots. Jusqu'à %d véhicules au total." % Net.max_cars(int(SaveGame.pref("arena"))), 15, UiTheme.DIM))
	tip.custom_minimum_size.x = minf(640.0, cw)
	tip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	v.add_child(tip)


# ---------------------------------------------------------------- paramètres

func _settings() -> void:
	_header("Paramètres")
	# Cinq appuis sur le titre : compteur d'images caché (FpsCounter).
	var tt := _head.get_child(-1) as Control
	tt.mouse_filter = Control.MOUSE_FILTER_STOP
	tt.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			FpsCounter.tap(get_tree().current_scene))
	var tabs_def := [["gfx", "Graphismes"], ["game", "Jeu"], ["snd", "Sons"]]
	var pan := _panel(Vector4(18, 16, 18, 16))
	pan.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pan.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var v := _vbox(14)
	match _stab:
		"gfx": _s_gfx(v)
		"game": _s_game(v)
		"snd": _s_snd(v)
	pan.add_child(_vscroll(v))
	if _land and _cw >= 700.0:
		var row := _hbox(18)
		row.set_anchors_preset(Control.PRESET_FULL_RECT)
		var tv := _vbox(8)
		tv.custom_minimum_size.x = 200
		for t in tabs_def:
			var tid: String = t[0]
			var b := UiTheme.seg_button(t[1], func() -> void:
				_stab = tid
				render(), tid == _stab)
			b.add_theme_font_size_override("font_size", 19)
			b.custom_minimum_size.y = 50
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			tv.add_child(b)
		row.add_child(tv)
		pan.custom_minimum_size.x = 0
		var holder := _vbox(0)
		holder.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pan.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN if _cw > 1100.0 else Control.SIZE_EXPAND_FILL
		pan.custom_minimum_size.x = minf(760.0, _cw - 218.0) if _cw > 1100.0 else 0.0
		holder.add_child(pan)
		row.add_child(holder)
		_body.add_child(row)
		return
	var col := _vbox(12)
	col.set_anchors_preset(Control.PRESET_FULL_RECT)
	col.add_child(_seg(tabs_def, _stab, func(val: Variant) -> void:
		_stab = val
		render()))
	col.add_child(pan)
	_body.add_child(col)


func _s_gfx(v: VBoxContainer) -> void:
	v.add_child(_cap("Préréglage"))
	var qn: Array = []
	for i in Quality.NAMES.size() - (1 if OS.has_feature("web") else 0):      # « PC » : ordinateur seulement
		qn.append([i, Quality.NAMES[i]])
	var qseg := _seg(qn, Quality.preset_index(), func(val: Variant) -> void:
		Quality.use_preset(int(val))
		if Quality.level() != _ql:
			_reload_quality()
			return
		_q_sync()
		quality_changed.emit())
	v.add_child(qseg)
	_q_preset_btns.clear()
	for b in qseg.find_children("*", "Button", true, false):
		_q_preset_btns.append(b as Button)
	# Curseurs (.qsb du jeu web).
	_q_sliders.clear()
	_q_values.clear()
	for sd in Quality.SLIDERS:
		var k: String = sd[0]
		var h := _hbox(12)
		h.custom_minimum_size = Vector2(0, 40)
		var name: String = "Matériaux ↻" if k == "mat" else String(sd[1])
		var lab := UiTheme.label(name, 17, UiTheme.SOFT)
		lab.custom_minimum_size = Vector2(104 if UiTheme.narrow else 140, 0)
		lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(lab)
		var sl := HSlider.new()
		sl.min_value = sd[2]
		sl.max_value = mini(sd[3], 3) if k == "tx" and OS.has_feature("web") else sd[3]
		sl.step = sd[4]
		sl.value = Quality.value(k)
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sl.custom_minimum_size = Vector2(60, 32)
		sl.focus_mode = Control.FOCUS_NONE
		h.add_child(sl)
		var val := UiTheme.label("", 18, UiTheme.INK, UiTheme.barlow_bold())
		val.custom_minimum_size = Vector2(70 if UiTheme.narrow else 90, 0)
		val.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		val.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(val)
		sl.value_changed.connect(func(x: float) -> void:
			if int(x) == Quality.value(k):
				return
			Quality.set_value(k, int(x))
			_q_sync()
			if k != "mat":       # les matériaux attendent « Appliquer ↻ » (rechargement)
				quality_changed.emit())
		v.add_child(h)
		_q_sliders[k] = sl
		_q_values[k] = val
	var foot := _hbox(10)
	_q_note = _wrap(UiTheme.label("", 16, UiTheme.DIM))
	_q_note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_q_note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	foot.add_child(_q_note)
	_q_apply = UiTheme.cta("Appliquer ↻", _reload_quality, 19, 44)
	_q_apply.add_theme_stylebox_override("normal", _q_flat(_q_apply.get_theme_stylebox("normal")))
	_q_apply.add_theme_stylebox_override("hover", _q_flat(_q_apply.get_theme_stylebox("hover")))
	_q_apply.add_theme_stylebox_override("pressed", _q_flat(_q_apply.get_theme_stylebox("pressed")))
	foot.add_child(_q_apply)
	v.add_child(foot)
	_q_sync()


func _s_game(v: VBoxContainer) -> void:
	_opt(v, "Difficulté", _seg(DIFFS, SaveGame.pref("difficulty"), func(val: Variant) -> void: _set_pref("difficulty", val)))
	if not _hour_weather(v) and _ql < 2:
		v.add_child(_wrap(UiTheme.label("Météo : en qualité High ou xHigh.", 16, UiTheme.DIM)))
	_vgap(v, 4)
	v.add_child(_cap("Commandes"))
	v.add_child(_wrap(UiTheme.label(TIP, 17, UiTheme.DIM)))


func _s_snd(v: VBoxContainer) -> void:
	_opt(v, "Musique", _seg([[true, "Oui"], [false, "Non"]], bool(SaveGame.pref("music")), func(val: Variant) -> void:
		if bool(val) != bool(SaveGame.pref("music")):
			Controls.toggle_music()))
	_opt(v, "Sons", _seg([[true, "Oui"], [false, "Non"]], bool(SaveGame.pref("sounds")), func(val: Variant) -> void:
		SaveGame.set_pref("sounds", bool(val))
		Sound.set_sounds(bool(val))
		render()))


static func _q_flat(s: StyleBox) -> StyleBox:
	var f := s.duplicate() as StyleBoxFlat
	if f:
		f.shadow_size = 0
		f.shadow_color = Color(0, 0, 0, 0)
		return f
	return s


## Matériaux changés : le jeu est rechargé (écran « Changement de qualité »).
func _reload_quality() -> void:
	start_screen = "set"
	reload_with.emit("Changement de qualité", Quality.NAMES[4 if Quality.xq() and Quality.pc() else Quality.level()], false)


## Met à jour les curseurs, le préréglage choisi et la note après un changement de qualité.
func _q_sync() -> void:
	var pi := Quality.preset_index()
	for i in _q_preset_btns.size():
		_q_preset_btns[i].set_pressed_no_signal(i == pi)
	for k in _q_sliders:
		var v := Quality.value(k)
		(_q_sliders[k] as HSlider).set_value_no_signal(v)
		(_q_values[k] as Label).text = Quality.text(k, v)
	var mat_wait := Quality.level() != _ql
	if _q_note:
		_q_note.text = ("Réglages perso" if pi < 0 else "Préréglage " + Quality.NAMES[pi]) \
			+ (" · matériaux au rechargement" if mat_wait else "") + " · * au prochain match"
	if _q_apply:
		_q_apply.visible = mat_wait


# ---------------------------------------------------------------- défilement au doigt

const DRAG_DEADZONE := 10.0      # px : en dessous, le geste reste un appui (un clic)
const FLING_DECAY := 3.0         # 1/s : l'élan laissé par le doigt s'éteint en à peu près une seconde
var _td := -1                    # doigt posé sur un cadre qui défile (index), -1 : aucun
var _tsc: ScrollContainer        # ce cadre
var _td_from := Vector2.ZERO     # où il s'est posé
var _td_on := false              # le cadre suit le doigt
var _td_horiz := false           # geste plutôt horizontal (curseur de réglage) : le cadre reste en place
var _td_pos := 0.0               # défilement suivi au pixel près (scroll_vertical est entier)
var _td_v := 0.0                 # vitesse du doigt (px/s, vers le bas = contenu qui descend), lissée
var _td_t := 0                   # date du dernier déplacement (µs)
var _fling := 0.0                # élan après le geste (px/s)


## Glisser le doigt sur un cadre qui défile le fait défiler, comme sur une page web.
## Les boutons et cartes touchés au départ abandonnent leur appui dès que le cadre bouge.
func _input(event: InputEvent) -> void:
	if not (event is InputEventScreenTouch or event is InputEventScreenDrag) or not is_visible_in_tree():
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			if _td != -1:
				return
			var sc := _scroll_at(t.position)
			if sc == null:
				return
			if _fling != 0.0:        # un doigt posé arrête le cadre lancé : ce n'est pas un clic
				_fling = 0.0
				Tap.guard_until = Time.get_ticks_msec() + 300
				_page_moves()
			_tsc = sc
			_td = t.index
			_td_from = t.position
			_td_on = false
			_td_horiz = false
			_td_v = 0.0
			_td_t = Time.get_ticks_usec()
			_td_pos = float(sc.scroll_vertical)
		elif t.index == _td:
			_td = -1
			if _td_on and (Time.get_ticks_usec() - _td_t) < 80000 and absf(_td_v) > 150.0:
				_fling = clampf(_td_v, -4000.0, 4000.0)
			_td_on = false
		return
	var d := event as InputEventScreenDrag
	if d.index != _td or _td_horiz or not is_instance_valid(_tsc):
		return
	if not _td_on:
		var m := d.position - _td_from
		if absf(m.x) > DRAG_DEADZONE and absf(m.x) > absf(m.y):
			_td_horiz = true
			return
		if absf(m.y) <= DRAG_DEADZONE:
			return
		_td_on = true
		_td_pos = float(_tsc.scroll_vertical)
		_page_moves()
	get_viewport().set_input_as_handled()
	var now := Time.get_ticks_usec()
	var dt := maxf((now - _td_t) / 1000000.0, 0.004)
	_td_t = now
	_td_v = lerpf(_td_v, -d.relative.y / dt, clampf(dt / 0.06, 0.0, 1.0))
	_scroll_by(-d.relative.y)


## Le cadre se met à bouger : les appuis en cours (cartes, boutons) ne sont plus des clics.
func _page_moves() -> void:
	Tap.drag_gen += 1
	if is_instance_valid(_tsc):
		_tsc.propagate_notification(Control.NOTIFICATION_SCROLL_BEGIN)


## Cadre qui défile sous le doigt (seulement s'il a de quoi défiler).
func _scroll_at(p: Vector2) -> ScrollContainer:
	if _modal:
		return null
	for i in range(_scrolls.size() - 1, -1, -1):
		var sc := _scrolls[i]
		if not is_instance_valid(sc) or not sc.is_visible_in_tree() or (_sheet and not _sheet.is_ancestor_of(sc)):
			continue
		var local := sc.get_global_transform_with_canvas().affine_inverse() * p
		if Rect2(Vector2.ZERO, sc.size).has_point(local):
			var bar := sc.get_v_scroll_bar()
			return sc if bar.max_value - bar.page > 0.5 else null
	return null


## Fait défiler de dy pixels ; renvoie false si le cadre est arrivé en haut ou en bas.
func _scroll_by(dy: float) -> bool:
	if not is_instance_valid(_tsc):
		return false
	var bar := _tsc.get_v_scroll_bar()
	var hi := maxf(0.0, bar.max_value - bar.page)
	_td_pos = clampf(_td_pos + dy, 0.0, hi)
	_tsc.scroll_vertical = roundi(_td_pos)
	return _td_pos > 0.0 and _td_pos < hi


## Application de téléphone : les marges de sécurité peuvent n'arriver qu'après l'ouverture ; et le clavier couvre le bas de
## l'écran, donc la page monte tant qu'il cacherait le champ en cours de saisie.
func _phone() -> void:
	_fit()
	var up := 0.0
	var kb := Phone.keyboard()
	var f := get_viewport().gui_get_focus_owner() as LineEdit if kb > 0.0 else null
	if f and is_ancestor_of(f):
		up = clampf(f.get_global_rect().end.y - position.y + 12.0 - (size.y - kb), 0.0, kb)
	position.y = -up


func _process(delta: float) -> void:
	if Phone.app():
		_phone()
	if _fling == 0.0:
		return
	if not _scroll_by(_fling * delta):
		_fling = 0.0
		return
	_fling *= exp(-FLING_DECAY * delta)
	if absf(_fling) < 30.0:
		_fling = 0.0


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.is_pressed() and not event.is_echo():
		var k := (event as InputEventKey).physical_keycode
		if _sheet:
			if k == KEY_ESCAPE:
				_fid = ""
				_close_sheet()
				get_viewport().set_input_as_handled()
			return
		if k == KEY_ENTER or k == KEY_KP_ENTER:
			match screen:
				"home": go("play")
				"play": _play_next()
				"veh": go("ready")
				"ready": _try_start()
				_: return
			get_viewport().set_input_as_handled()
		elif k == KEY_ESCAPE and screen != "home" and SaveGame.profile()["name"] != "":
			if not _pending.is_empty():
				_pending = {}
				render()
			else:
				back()
			get_viewport().set_input_as_handled()


# ---------------------------------------------------------------- petits dessins

## Boîte cliquable à fond dégradé (UiBox) ; anneau orange autour quand choisie (.card.on).
class Tap extends UiBox:
	signal pressed
	## Augmente chaque fois qu'un glissement du doigt fait défiler un cadre : l'appui en cours n'est alors plus un clic.
	static var drag_gen := 0
	static var guard_until := 0      # ms : juste après l'arrêt d'un cadre lancé, un appui n'est pas un clic
	var ring := Color(0, 0, 0, 0)
	var _gen := -1

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		focus_mode = Control.FOCUS_ALL

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			if e.is_pressed():
				_gen = drag_gen
			elif _gen == drag_gen and Time.get_ticks_msec() >= guard_until \
					and Rect2(Vector2.ZERO, size).has_point((e as InputEventMouseButton).position):
				_gen = -1
				accept_event()
				pressed.emit()
		elif e.is_action_pressed("ui_accept"):
			accept_event()
			pressed.emit()

	func _draw() -> void:
		if ring.a > 0.0:
			draw_colored_polygon(UiBox.outline(Rect2(Vector2.ZERO, size).grow(3.0), radius + 3.0), ring)
		super._draw()
		if has_focus():
			var o := UiBox.outline(Rect2(Vector2.ZERO, size).grow(3.0), radius + 3.0)
			o.append(o[0])
			draw_polyline(o, UiTheme.ORG, 2.0, true)

	func _notification(what: int) -> void:
		if what == NOTIFICATION_FOCUS_ENTER or what == NOTIFICATION_FOCUS_EXIT:
			queue_redraw()


## Barre d'une note de véhicule (.st i / em du jeu web) : piste sombre, remplissage dégradé.
class StatBar extends Control:
	var value := 0.5

	func _init() -> void:
		custom_minimum_size = Vector2(0, 10)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var r := Rect2(0, (size.y - 10.0) * 0.5, size.x, 10.0)
		var track := UiBox.outline(r, 5.0)
		draw_colored_polygon(track, Color(1, 1, 1, 0.12))
		var w := r.size.x * clampf(value, 0.0, 1.0)
		if w < 1.0:
			return
		var fill := PackedVector2Array([r.position, Vector2(r.position.x + w, r.position.y),
			Vector2(r.position.x + w, r.end.y), Vector2(r.position.x, r.end.y)])
		for poly in Geometry2D.intersect_polygons(track, fill):
			var cols := PackedColorArray()
			for p in poly:
				cols.append(Color("c8400a").lerp(UiTheme.ORG, clampf(p.x / w, 0.0, 1.0)))
			draw_polygon(poly, cols)


## Pastille (ronde ou carrée) d'une couleur : peintures premium, skins.
class ColorDot extends Control:
	var color := UiTheme.ORG
	var square := false
	var fin := -1                 # finition de peinture (Shop.FINISHES) : reflet dessiné sur la pastille ronde
	var tone2 := Color.BLACK

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var rad := 7.0 if square else size.x * 0.5
		draw_colored_polygon(UiBox.outline(r.grow(1.0), rad + 1.0), Color(0, 0, 0, 0.6))
		draw_colored_polygon(UiBox.outline(r, rad), color)
		# Ombre intérieure en bas (box-shadow: inset 0 -4px 0 #0005).
		var low := Rect2(r.position.x, r.end.y - 4.0, r.size.x, 4.0)
		for poly in Geometry2D.intersect_polygons(UiBox.outline(r, rad), PackedVector2Array([low.position,
				Vector2(low.end.x, low.position.y), low.end, Vector2(low.position.x, low.end.y)])):
			draw_colored_polygon(poly, Color(0, 0, 0, 0.3))
		if fin >= 0 and not square:
			UiTheme.finish_dot(self, size * 0.5, size.x * 0.5 - 1.0, color, fin, tone2)


## Aperçu d'un motif de décoration (bandes, deux tons, damier ; en Fury : rouille, bande, griffures).
class LivTile extends Control:
	var kind := 0
	var fury := false
	var base := UiTheme.ORG
	var c2 := Color("161412")
	var c3 := Color("f3ead8")

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var w := size.x
		var h := size.y
		draw_colored_polygon(UiBox.outline(Rect2(0, 0, w, h), 5.0), base)
		if fury:
			match kind:
				0:
					draw_circle(Vector2(w * 0.3, h * 0.55), h * 0.2, Color("7a3420", 0.7))
					draw_circle(Vector2(w * 0.7, h * 0.4), h * 0.13, Color("7a3420", 0.6))
				1: draw_rect(Rect2(0, h * 0.38, w, h * 0.22), c2)
				2:
					for i in 3:
						var x := w * (0.3 + i * 0.12)
						draw_line(Vector2(x, h * 0.15), Vector2(x + h * 0.4, h * 0.85), c2, 3.0, true)
			return
		match kind:
			1:
				draw_rect(Rect2(0, h * 0.3, w, h * 0.1), c2)
				draw_rect(Rect2(0, h * 0.52, w, h * 0.1), c2)
			2:
				draw_rect(Rect2(0, h * 0.28, w, h * 0.36), c2)
				draw_rect(Rect2(0, h * 0.25, w, h * 0.04), c3)
				draw_rect(Rect2(0, h * 0.64, w, h * 0.04), c3)
			3:
				draw_rect(Rect2(0, h * 0.68, w, h * 0.14), c2)
				draw_rect(Rect2(0, h * 0.82, w, h * 0.04), c3)
			4:
				draw_colored_polygon(PackedVector2Array([Vector2(0, h * 0.52), Vector2(w, h * 0.52), Vector2(w, h - 4.0),
					Vector2(w - 4.0, h), Vector2(4.0, h), Vector2(0, h - 4.0)]), c2)
				draw_rect(Rect2(0, h * 0.49, w, h * 0.04), c3)
			5:
				var n := maxi(4, int(w / 7.0))
				var s := w / n
				for i in n:
					for j in 2:
						if (i + j) % 2 == 1:
							draw_rect(Rect2(i * s, h * 0.3 + j * s, s, s), c2)
				draw_rect(Rect2(0, h * 0.27, w, h * 0.03), c3)


## Interrupteur (équipement monté ou non).
class Switch extends Control:
	var on := false

	func _init() -> void:
		custom_minimum_size = Vector2(52, 28)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var r := Rect2(Vector2(0, (size.y - 28.0) * 0.5), Vector2(52, 28))
		draw_colored_polygon(UiBox.outline(r, 14.0), UiTheme.ORG if on else Color("3a2d20"))
		var c := Vector2(r.end.x - 14.0 if on else r.position.x + 14.0, r.get_center().y)
		draw_circle(c, 11.0, Color.WHITE if on else UiTheme.SOFT, true, -1.0, true)


## Pastille de couleur d'un joueur du salon (.mpr i).
class Dot extends Control:
	var color := UiTheme.ORG

	func _init() -> void:
		custom_minimum_size = Vector2(20, 20)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_circle(size * 0.5, 10.0, Color(0, 0, 0, 0.6), true, -1.0, true)
		draw_circle(size * 0.5, 8.0, color, true, -1.0, true)
