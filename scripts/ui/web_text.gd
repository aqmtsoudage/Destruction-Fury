class_name WebText
extends Node
## Champ de texte du navigateur posé sur un LineEdit (export Web sur téléphone et tablette).
## Le clavier de l'iPhone ne s'ouvre que si l'on touche un vrai champ de la page : un <input>
## HTML recouvre donc exactement le LineEdit, avec le même style ; ce qu'on y tape est recopié
## dans le LineEdit (text_changed, et text_submitted à la touche Entrée).

var le: LineEdit
var _el: JavaScriptObject
var _cb_in: JavaScriptObject
var _cb_key: JavaScriptObject
var _cb_focus: JavaScriptObject
var _cb_blur: JavaScriptObject
var _last := ""


## Ajoute le champ HTML au-dessus de le, seulement dans le navigateur d'un appareil tactile.
static func attach(p_le: LineEdit) -> void:
	if not OS.has_feature("web") or Controls.kb:
		return
	p_le.focus_mode = Control.FOCUS_NONE
	var w := WebText.new()
	w.le = p_le
	p_le.add_child(w)


func _ready() -> void:
	# Le texte et le cadre du LineEdit sont cachés : seul le champ HTML se voit.
	var clear := Color(0, 0, 0, 0)
	for k in ["font_color", "font_placeholder_color", "caret_color", "font_uneditable_color"]:
		le.add_theme_color_override(k, clear)
	le.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	le.focus_mode = Control.FOCUS_NONE
	var doc := JavaScriptBridge.get_interface("document")
	_el = doc.createElement("input")
	_el.type = "text"
	_el.value = le.text
	_el.placeholder = le.placeholder_text
	if le.max_length > 0:
		_el.maxLength = le.max_length
	_el.setAttribute("autocomplete", "off")
	_el.setAttribute("autocorrect", "off")
	_el.setAttribute("autocapitalize", "words")
	_el.setAttribute("enterkeyhint", "done")
	_el.style.cssText = ("position:fixed;z-index:10;box-sizing:border-box;margin:0;outline:none;"
		+ "background:rgba(0,0,0,0.53);color:#f4f1ea;border:2px solid rgba(255,255,255,0.18);"
		+ "border-radius:10px;padding:0 12px;font:bold 16px 'Barlow Condensed',Arial,sans-serif;display:none")
	_cb_in = JavaScriptBridge.create_callback(_on_input)
	_cb_key = JavaScriptBridge.create_callback(_on_key)
	_el.addEventListener("input", _cb_in)
	_el.addEventListener("keydown", _cb_key)
	_cb_focus = JavaScriptBridge.create_callback(_on_focus)
	_cb_blur = JavaScriptBridge.create_callback(_on_blur)
	_el.addEventListener("focus", _cb_focus)
	_el.addEventListener("blur", _cb_blur)
	doc.body.appendChild(_el)


func _exit_tree() -> void:
	if _el:
		_el.blur()
		_el.remove()
		_el = null


func _process(_dt: float) -> void:
	if _el == null:
		return
	var vis := le.is_visible_in_tree() and LoadingScreen.active == 0   # caché sous un écran de chargement
	var css := "none"
	if vis:
		# Rectangle du LineEdit en pixels « CSS » de la page.
		var r := le.get_viewport().get_final_transform() * le.get_global_rect()
		var s := maxf(1.0, DisplayServer.screen_get_scale())
		css = "%d,%d,%d,%d" % [roundi(r.position.x / s), roundi(r.position.y / s), roundi(r.size.x / s), roundi(r.size.y / s)]
	if css == _last:
		return
	_last = css
	if not vis:
		_el.style.display = "none"
		return
	var p := css.split(",")
	_el.style.left = p[0] + "px"
	_el.style.top = p[1] + "px"
	_el.style.width = p[2] + "px"
	_el.style.height = p[3] + "px"
	_el.style.fontSize = "%dpx" % maxi(16, roundi(float(p[3]) * 0.42))   # 16 px au moins : pas de zoom automatique de Safari
	_el.style.display = "block"


func _on_input(_args: Array) -> void:
	var t := str(_el.value)
	if t != le.text:
		le.text = t
		le.caret_column = t.length()
		le.text_changed.emit(t)


func _on_focus(_args: Array) -> void:
	_el.style.borderColor = "#ff6a13"


func _on_blur(_args: Array) -> void:
	_el.style.borderColor = "rgba(255,255,255,0.18)"
	# iOS laisse la page décalée / zoomée quand le clavier se referme : on la remet en place.
	JavaScriptBridge.eval("(function(){const f=()=>{window.scrollTo(0,0);document.documentElement.scrollTop=0;document.body.scrollTop=0};f();setTimeout(f,150);setTimeout(f,500)})()", true)


func _on_key(args: Array) -> void:
	var ev: JavaScriptObject = args[0]
	if str(ev.key) == "Enter":
		ev.preventDefault()
		_el.blur()
		le.text_submitted.emit(le.text)
