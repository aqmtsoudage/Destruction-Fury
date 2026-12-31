class_name Phone
extends RefCounted
## Application native sur téléphone ou tablette (préréglage d'export « iOS ») : échelle de l'écran, marges de sécurité
## (encoche, coins arrondis, barre d'accueil) et hauteur du clavier. Unités : points, comme les pixels « CSS » du jeu web
## (interface à l'échelle de l'écran, voir Main.web_scale). Ailleurs (ordinateur, navigateur) app() est faux et les marges
## sont nulles : rien ne change.

## Essai sur ordinateur (tools/regression/iphone.gd) : pixels par point, puis marges gauche, haut, droite, bas ; vide : coupé.
static var sim := PackedFloat32Array()
## Essai : hauteur du clavier (points).
static var sim_kb := 0.0


static func app() -> bool:
	return OS.has_feature("mobile") or not sim.is_empty()


## Pixels par point (3 sur la plupart des iPhone, 2 sur iPad).
static func scale() -> float:
	return sim[0] if not sim.is_empty() else maxf(1.0, DisplayServer.screen_get_scale())


## Marges de sécurité : gauche (x), haut (y), droite (z), bas (w). env(safe-area-inset-*) du jeu web.
static func margins() -> Vector4:
	if not sim.is_empty():
		return Vector4(sim[1], sim[2], sim[3], sim[4])
	if not app():
		return Vector4.ZERO
	var r := DisplayServer.get_display_safe_area()
	var s := DisplayServer.screen_get_size()
	if r.size.x <= 0 or r.size.y <= 0:
		return Vector4.ZERO
	var e := s - r.end
	return Vector4(maxi(r.position.x, 0), maxi(r.position.y, 0), maxi(e.x, 0), maxi(e.y, 0)) / scale()


## Marges appliquées à un élément qui occupe tout l'écran (rien si elles y sont déjà).
static func inset(c: Control) -> void:
	var m := margins()
	if Vector4(c.offset_left, c.offset_top, -c.offset_right, -c.offset_bottom).is_equal_approx(m):
		return
	c.offset_left = m.x
	c.offset_top = m.y
	c.offset_right = -m.z
	c.offset_bottom = -m.w


## Hauteur du clavier affiché à l'écran (0 : fermé).
static func keyboard() -> float:
	if not sim.is_empty():
		return sim_kb
	return DisplayServer.virtual_keyboard_get_height() / scale() if app() else 0.0
