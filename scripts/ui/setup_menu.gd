class_name SetupMenu
extends Control
## Écran de préparation du match (provisoire : les vrais menus arrivent à l'étape 6).
## Choix du mode, de l'arène, du véhicule, du nombre d'adversaires et de la difficulté.
## Raccourcis : Entrée = lancer.

signal start(arena: int, vehicle: String, opponents: int, difficulty: String, mode: String)

const DIFFS := ["easy", "medium", "hard"]
const DIFF_NAMES := ["Facile", "Moyen", "Difficile"]
const MODES := ["classic", "fury", "nawak"]
const MODE_NAMES := ["Classique  ·  véhicules d'origine", "Fury  ·  pointes, béliers et lance-flammes",
	"Nawak  ·  bonus : flammes, grenades, huile, TNT"]
const MODE_COLORS := [Color(1.0, 0.42, 0.07), Color(0.85, 0.19, 0.11), Color(1.0, 0.18, 0.66)]

var _mode: OptionButton
var _arena: OptionButton
var _title: Label
var _vehicle: OptionButton
var _opp: SpinBox
var _diff: OptionButton
var _info: Label
var _ids: Array = []


func _init(arena: int, vehicle: String, opponents: int, difficulty: String, mode := "classic") -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.05, 0.035, 0.025, 0.55)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	panel.custom_minimum_size = Vector2(520, 0)
	add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 14)
	panel.add_child(box)

	_title = Label.new()
	_title.text = "DESTRUCTION FURY !"
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.add_theme_font_size_override("font_size", 40)
	box.add_child(_title)

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 10)
	box.add_child(grid)

	_mode = OptionButton.new()
	for i in MODES.size():
		_mode.add_item(MODE_NAMES[i], i)
	_mode.select(maxi(0, MODES.find(mode)))
	_mode.item_selected.connect(func(_i: int) -> void: _update_info())
	_row(grid, "Mode", _mode)

	_arena = OptionButton.new()
	for i in Arena.TITLES.size():
		_arena.add_item(Arena.TITLES[i] + ("  (20 voitures)" if i == Arena.STADE_XL else ""), i)
	_arena.select(clampi(arena, 0, 4))
	_arena.item_selected.connect(func(_i: int) -> void: _clamp_opp())
	_row(grid, "Arène", _arena)

	_vehicle = OptionButton.new()
	_ids = VehicleTypes.TYPES.keys()
	for i in _ids.size():
		var t: Dictionary = VehicleTypes.TYPES[_ids[i]]
		_vehicle.add_item("%s  ·  %s" % [t["name"], t["desc"]], i)
	_vehicle.select(maxi(0, _ids.find(vehicle)))
	_vehicle.item_selected.connect(func(_i: int) -> void: _update_info())
	_row(grid, "Véhicule", _vehicle)

	_opp = SpinBox.new()
	_opp.min_value = 1
	_opp.max_value = 19
	_opp.value = opponents
	_row(grid, "Adversaires", _opp)

	_diff = OptionButton.new()
	for i in DIFFS.size():
		_diff.add_item(DIFF_NAMES[i], i)
	_diff.select(maxi(0, DIFFS.find(difficulty)))
	_row(grid, "Difficulté", _diff)

	_info = Label.new()
	_info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_info.add_theme_color_override("font_color", Color(0.85, 0.8, 0.7))
	box.add_child(_info)

	var go := Button.new()
	go.text = "LANCER LE MATCH  (Entrée)"
	go.add_theme_font_size_override("font_size", 24)
	go.pressed.connect(_go)
	box.add_child(go)
	_clamp_opp()
	_update_info()


func _ready() -> void:
	_mode.grab_focus()


func _row(grid: GridContainer, label: String, c: Control) -> void:
	var l := Label.new()
	l.text = label
	l.add_theme_font_size_override("font_size", 20)
	grid.add_child(l)
	c.custom_minimum_size = Vector2(360, 0)
	c.add_theme_font_size_override("font_size", 18)
	grid.add_child(c)


func _clamp_opp() -> void:
	_opp.max_value = 19 if _arena.selected == Arena.STADE_XL else 11
	_opp.value = minf(_opp.value, _opp.max_value)


func _update_info() -> void:
	_title.add_theme_color_override("font_color", MODE_COLORS[_mode.selected])
	var t: Dictionary = VehicleTypes.TYPES[_ids[_vehicle.selected]]
	_info.text = "%s · %d kg · %s · %s" % [t["name"], int(t["mass"]), VehicleTypes.DRV[t["drive"]]["n"],
		"diesel" if t.get("diesel", false) else "%d cylindres" % int(t["cyl"])]


func _go() -> void:
	start.emit(_arena.selected, String(_ids[_vehicle.selected]), int(_opp.value), DIFFS[_diff.selected], MODES[_mode.selected])


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.is_pressed() and not event.is_echo():
		var k := (event as InputEventKey).physical_keycode
		if k == KEY_ENTER or k == KEY_KP_ENTER:
			_go()
			get_viewport().set_input_as_handled()
