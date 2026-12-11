class_name Diag
## Journal de diagnostic du navigateur (export Web) : les dernières étapes sont gardées par la page
## (window.__dfLog, voir tools/web_pack.py) et réaffichées si la page se relance pendant une partie
## (plantage de Safari sur iPhone). Ne fait rien hors du navigateur.

static var _web := OS.has_feature("web")


## in_match : 1 entrée en partie, 0 retour au menu, -1 inchangé.
static func note(s: String, in_match := -1) -> void:
	if not _web:
		return
	var m := "" if in_match < 0 else (",true" if in_match == 1 else ",false")
	JavaScriptBridge.eval("window.__dfLog&&__dfLog(%s%s)" % [JSON.stringify(s), m], true)


## Étape de dégâts d'une voiture (joueur ou adversaire).
static func car(c: Car, s: String) -> void:
	if _web and c:
		note("%s %s : %s" % ["joueur" if c.is_player else "adv.", c.type_id, s])
