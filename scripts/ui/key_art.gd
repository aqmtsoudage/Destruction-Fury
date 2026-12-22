class_name KeyArt
extends Control
## Visuel de la voiture nº 17 (assets/branding/art17.webp, carré), derrière l'accueil et le chargement.
## En paysage : à droite, fondu vers la gauche. En portrait : sur toute la largeur, logo au-dessus de la voiture,
## fondu vers le bas.

const BG := Color("0c0907")
## Logo en portrait : largeur, haut et bas (parts de la largeur de l'écran).
const LOGO_W := 0.6
const LOGO_TOP := 0.02
const LOGO_BOTTOM := 0.32

## Part de la hauteur libre laissée au-dessus de l'image en portrait (chargement).
var drop := 0.0


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	resized.connect(queue_redraw)


## Portrait : le visuel dessine lui-même le logo.
static func shows_logo(s: Vector2) -> bool:
	return s.x <= s.y


func _draw() -> void:
	var tex: Texture2D = preload("res://assets/branding/art17.webp")
	draw_rect(Rect2(Vector2.ZERO, size), BG)
	if shows_logo(size):
		var y := maxf(0.0, size.y - size.x - 260.0) * drop
		draw_texture_rect(tex, Rect2(0, y, size.x, size.x), false)
		_fade(Rect2(0, y, size.x, size.x * 0.08), 1.0, 0.0, true)
		_fade(Rect2(0, y + size.x * 0.68, size.x, size.x * 0.32 + 1.0), 0.0, 1.0, true)
		var lw := size.x * LOGO_W
		draw_texture_rect(UiTheme.logo_texture(), Rect2((size.x - lw) * 0.5, y + size.x * LOGO_TOP, lw, UiTheme.logo_height(lw)), false)
		return
	var h := size.y * 1.36
	draw_texture_rect(tex, Rect2(size.x - h, size.y - h, h, h), false)
	_fade(Rect2(size.x - h, 0, size.y * 0.54, size.y), 1.0, 0.0, false)


func _fade(r: Rect2, a0: float, a1: float, vertical: bool) -> void:
	var c0 := Color(BG, a0)
	var c1 := Color(BG, a1)
	draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]),
		PackedColorArray([c0, c0, c1, c1] if vertical else [c0, c1, c1, c0]))
