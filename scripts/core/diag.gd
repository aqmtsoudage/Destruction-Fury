class_name Diag
## Journal de diagnostic du navigateur (export Web) : les dernières étapes sont gardées par la page
## (window.__dfLog, voir tools/web_pack.py) et réaffichées si la page se relance pendant une partie
## (plantage de Safari sur iPhone). Ne fait rien hors du navigateur.

static var _web := OS.has_feature("web")
## Étapes de dégâts depuis le dernier relevé : nom -> nombre.
static var _ops := {}


## in_match : 1 entrée en partie, 0 retour au menu, -1 inchangé.
static func note(s: String, in_match := -1) -> void:
	if not _web:
		return
	var m := "" if in_match < 0 else (",true" if in_match == 1 else ",false")
	JavaScriptBridge.eval("window.__dfLog&&__dfLog(%s%s)" % [JSON.stringify(s), m], true)


## Étape de dégâts d'une voiture : comptée, publiée au relevé suivant (tick).
static func car(c: Car, s: String) -> void:
	if _web and c:
		_ops[s] = int(_ops.get(s, 0)) + 1


## Relevé (une fois par seconde en partie) : images/s, mémoire du moteur, scène, dégâts depuis le dernier.
static func tick(root: Node) -> void:
	if not _web:
		return
	var heap := int(JavaScriptBridge.eval("(function(){try{return engine.rtenv.HEAP8.length}catch(e){return -1}})()", true))
	var nodes := root.get_tree().get_node_count()
	var ops := []
	for k in _ops:
		ops.append("%s ×%d" % [k, _ops[k]])
	_ops.clear()
	note("%d img/s · tas %d Mo · vidéo %d Mo · %d objets · %d nœuds · %d appels · %s" % [
		Engine.get_frames_per_second(), heap / 1048576, int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0),
		int(Performance.get_monitor(Performance.OBJECT_COUNT)), nodes,
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		", ".join(ops) if not ops.is_empty() else "aucun dégât"])
