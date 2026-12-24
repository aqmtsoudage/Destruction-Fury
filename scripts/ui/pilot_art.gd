class_name PilotArt
extends Control
## Dessin de face du pilote (accueil, écran « Pilote ») : pilSvg du jeu web, mêmes motifs que le modèle (CarPilot, pilote.glb).

const OUTLINE := "M60 8C83 8 97 24 97 46C97 59 95 67 91 73Q87 80 76 81L44 81Q33 80 29 73C25 67 23 59 23 46C23 24 37 8 60 8Z"
## Motifs du casque, dans l'ordre de CarPilot.MOTIFS (damier : _checks).
const SHAPES := ["", "M45.7 0h28.6v90H45.7z", "M45.7 0h9v90h-9zM65.3 0h9v90h-9z", "", "M0 50Q60 62 120 50V90H0z",
	"M0 11.5h120v10H0zM0 34h120v13H0zM0 59h120v10H0zM0 78h120v9H0z"]

static var _done := {}            # dessins déjà faits (tenue, cadrage, taille) ; vidé au-delà de 32

## Tenue (CarPilot) ; full : avec le buste, sinon le casque seul.
var look := {}:
	set(v):
		look = v
		queue_redraw()
var full := false


func _init(l: Dictionary, with_bust := false) -> void:
	look = l
	full = with_bust
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	var box := Vector2(116, 128) if full else Vector2(82, 81)
	var k := minf(size.x / box.x, size.y / box.y)
	if k <= 0.0 or look.is_empty():
		return
	var px := k * maxf(1.0, get_window().content_scale_factor)
	var key := "%s %s %.2f" % [look, full, px]
	if not _done.has(key):
		var im := Image.new()
		if im.load_svg_from_string(svg(look, full), px) != OK:
			return
		if _done.size() > 32:
			_done.clear()
		_done[key] = ImageTexture.create_from_image(im)
	draw_texture_rect(_done[key], Rect2((size - box * k) * 0.5, box * k), false)


static func _checks() -> String:
	var s := ""
	for y in 9:
		for x in 5:
			if (x + y) % 2 == 0:
				s += "M%.1f %.1fh9v9h-9z" % [37.5 + x * 9.0, 8.5 + y * 9.0]
	return s


static func svg(l: Dictionary, with_bust: bool) -> String:
	var h := "#%06x" % int(l["h"])
	var s := "#%06x" % int(l["s"])
	var a := "#%06x" % int(l["a"])
	var m: String = _checks() if int(l["m"]) == 3 else SHAPES[int(l["m"])]
	var o := '<svg xmlns="http://www.w3.org/2000/svg" %s><defs><clipPath id="c"><path d="%s"/></clipPath><clipPath id="b"><path d="M2 134C2 108 13 101 37 95L41 74H79L83 95C107 101 118 108 118 134Z"/></clipPath></defs>' % [
		'width="116" height="128" viewBox="2 2 116 128"' if with_bust else 'width="82" height="81" viewBox="19 4 82 81"', OUTLINE]
	if with_bust:
		o += '<g clip-path="url(#b)"><path fill="%s" d="M0 70h120v64H0z"/><path fill="%s" d="M0 112h120v10H0zM36 85h48v4H36z"/>' % [s, a]
		o += '<path fill="#17171a" d="M40 90h9l2 44h-9zM80 90h-9l-2 44h9z"/><path d="M22 110L27 134M98 110L93 134M39 94Q60 104 81 94" stroke="#000" stroke-opacity=".4" stroke-width="2" fill="none"/>'
		o += '<path fill="#000" fill-opacity=".4" d="M36 70H84V80Q60 90 36 80z"/></g>'
	o += '<g clip-path="url(#c)"><path fill="%s" d="M0 0h120v90H0z"/>' % h
	if m != "":
		o += '<path fill="%s" d="%s"/>' % [a, m]
	o += '<path fill="%s" d="M22 29Q60 23 98 29V37Q60 31 22 37z"/><path fill="#101116" d="M25 37Q60 31 95 37L94 56Q60 62 26 56z"/>' % a
	o += '<path fill="#fff" fill-opacity=".2" d="M29 39.5Q60 34 91 39.5L90 43Q60 38 30 43z"/><path fill="#fff" fill-opacity=".28" d="M36 27C40 17 49 12.5 58 12C52 16 45 21 42 28z"/>'
	return o + '<path fill="#000" fill-opacity=".2" d="M97 46C97 72 90 82 60 82C82 76 88 62 88 14C95 22 97 34 97 46z"/></g></svg>'
