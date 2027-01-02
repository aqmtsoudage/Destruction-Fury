class_name PilotBank
extends RefCounted
## Banque de pilotes (guides/pilotes.md, tools/blender/post_pilotes.py) : portage de docs/pilotes/pilotes.js.
##
## Rien n'est chargé tant que charge() n'est pas appelé, et rien n'est gardé : un pilote quitte la mémoire avec ses pièces.
## assis() : deux pièces, tissu et casque, à la place relevée par CarPilot.strip. Standing : debout, squelette et attente.
## Tenue : celle de CarPilot ({"h", "m", "s", "a"}). Couleurs par masque : plis, usure et taches restent.

const IDS := ["p01", "p02", "p03", "p04", "p05", "p06"]
const DIR := "res://assets/pilotes/"
## Niveaux du pilote assis : 0 xHigh sur PC, 1 High, 2 Standard et téléphone. Low garde CarPilot.
const LEVELS := ["", "_1", "_2"]
const PARTS := ["tete", "buste", "bras", "jambes"]


## Un fichier chargé : maillages par nœud et par matière, textures, fiche.
class Bank:
	var meshes := {}              # nœud -> {"peau" ou "casque" -> tableaux}
	var tex := {}                 # tc, tn, to, tm
	var info := {}                # id, nom, version, tenue, os, fume


static func path(id: String, version := "assis", phone := false) -> String:
	return DIR + id + "_" + version + ("_tel" if phone else "") + ".glb"


## version : "assis" ou "pied" ; phone : textures de 1K, pour le téléphone et la qualité Standard. null si le fichier manque.
static func charge(id: String, version := "assis", phone := false) -> Bank:
	var f := path(id, version, phone)
	if not ResourceLoader.exists(f):
		return null
	var root := (load(f) as PackedScene).instantiate()
	var b := Bank.new()
	for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if n.has_meta("extras"):
			b.info = n.get_meta("extras")
		var d := {}
		for i in n.mesh.get_surface_count():
			var m := n.mesh.surface_get_material(i) as BaseMaterial3D
			d["casque" if m.resource_name.begins_with("casque") else "peau"] = n.mesh.surface_get_arrays(i)
			if b.tex.is_empty():
				b.tex = {"tc": m.albedo_texture, "tn": m.normal_texture, "to": m.ao_texture, "tm": m.emission_texture}
		b.meshes[String(n.name)] = d
	root.free()
	return b


## Tenue d'origine du pilote.
static func own_look(b: Bank) -> Dictionary:
	var l := {}
	for k: String in b.info["tenue"]:
		l[k] = int(b.info["tenue"][k])
	return l


static func material(b: Bank, part: String, look: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/pilote_%s.gdshader" % part)
	for k: String in b.tex:
		m.set_shader_parameter(k, b.tex[k])
	if part == "casque":
		m.set_shader_parameter("verre", float(b.info.get("fume", 0.42)))
	dress(m, look)
	return m


## Change la tenue, sans nouvelle texture.
static func dress(m: ShaderMaterial, look: Dictionary) -> void:
	m.set_shader_parameter("combinaison", Shop.color(look["s"]))
	m.set_shader_parameter("details", Shop.color(look["a"]))
	m.set_shader_parameter("casque", Shop.color(look["h"]))
	m.set_shader_parameter("motif", int(look["m"]))


## Pilote assis : [tissu, casque]. fit : place relevée sur le véhicule (CarPilot.strip) ; k : échelle du véhicule.
static func assis(b: Bank, look: Dictionary, level := 0, fit: CarPilot.Fit = null, k := CarPilot.SC) -> Array[MeshInstance3D]:
	var f := fit if fit else CarPilot.Fit.new()
	var r := Vector3(0.0, 0.0, f.tz)
	var mv := {"tete": [Vector3.ZERO, Vector3.ZERO], "buste": [Vector3.ZERO, r], "bras": [r, f.hand],
		"jambes": [r, Vector3(0.0, f.foot.x, f.foot.y)]}
	var out: Array[MeshInstance3D] = []
	for part: String in ["peau", "casque"]:
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		var pos := PackedVector3Array()
		var nrm := PackedVector3Array()
		var tan := PackedFloat32Array()
		var uv := PackedVector2Array()
		var idx := PackedInt32Array()
		for n: String in PARTS:
			var a: Array = (b.meshes.get(n + LEVELS[level], {}) as Dictionary).get(part, [])
			if a.is_empty():
				continue
			var base := pos.size()
			var p: PackedVector3Array = (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).duplicate()
			var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
			var d0: Vector3 = mv[n][0]
			var d1: Vector3 = mv[n][1]
			for i in p.size():
				p[i] = (f.head + p[i] + d0.lerp(d1, c[i].g)) * k
			pos.append_array(p)
			nrm.append_array(a[Mesh.ARRAY_NORMAL])
			tan.append_array(a[Mesh.ARRAY_TANGENT])
			uv.append_array(a[Mesh.ARRAY_TEX_UV])
			for i: int in a[Mesh.ARRAY_INDEX]:
				idx.append(base + i)
		arr[Mesh.ARRAY_VERTEX] = pos
		arr[Mesh.ARRAY_NORMAL] = nrm
		arr[Mesh.ARRAY_TANGENT] = tan
		arr[Mesh.ARRAY_TEX_UV] = uv
		arr[Mesh.ARRAY_INDEX] = idx
		out.append(_piece(arr, part, material(b, part, look)))
	return out


static func _piece(arr: Array, part: String, m: ShaderMaterial, flags := 0) -> MeshInstance3D:
	var me := ArrayMesh.new()
	me.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, flags)
	var mi := MeshInstance3D.new()
	mi.name = "pilote_" + part
	mi.mesh = me
	mi.material_override = m
	if part == "casque":
		m.render_priority = -1
	return mi


## Pilote debout : respiration, balancement, regard et clignement. maj(t) est appelé à chaque image tant que auto est vrai.
class Standing:
	extends Node3D

	var auto := true
	var skel := Skeleton3D.new()
	var pieces: Array[MeshInstance3D] = []
	var _o := {}                  # os -> rang
	var _g := 0.0                 # graine : deux pilotes ne bougent pas ensemble
	var _eye := Vector2.ZERO
	var _aim := Vector2.ZERO
	var _next := 0.0
	var _blink := 2.0
	var _t := 0.0

	func _init(b: Bank, look: Dictionary) -> void:
		var os: Array = b.info["os"]
		for i in os.size():
			var e: Array = os[i]
			var p := Vector3(e[2], e[3], e[4])
			skel.add_bone(e[0])
			_o[e[0]] = i
			if int(e[1]) >= 0:
				var q: Array = os[int(e[1])]
				skel.set_bone_parent(i, int(e[1]))
				p -= Vector3(q[2], q[3], q[4])
			skel.set_bone_rest(i, Transform3D(Basis.IDENTITY, p))
		skel.reset_bone_poses()
		add_child(skel)
		var skin := skel.create_skin_from_rest_transforms()
		for part: String in ["peau", "casque"]:
			if (b.meshes["corps"] as Dictionary).has(part):
				var mi := PilotBank._piece(b.meshes["corps"][part], part, PilotBank.material(b, part, look))
				mi.skin = skin
				skel.add_child(mi)
				mi.skeleton = NodePath("..")
				pieces.append(mi)
		_g = String(b.info["id"]).unicode_at(2) * 7.3

	func dress(look: Dictionary) -> void:
		for mi in pieces:
			PilotBank.dress(mi.material_override, look)

	func _process(dt: float) -> void:
		if auto:
			_t += dt
			maj(_t)

	func _n(x: float, s: float) -> float:
		return sin(x + s) * 0.5 + sin(x * 0.43 + s * 2.1) * 0.35 + sin(x * 1.71 + s * 3.7) * 0.15

	func _r(o: String, x: float, y := 0.0, z := 0.0) -> void:
		skel.set_bone_pose_rotation(_o[o], Basis.from_euler(Vector3(x, y, z), EULER_ORDER_XYZ).get_rotation_quaternion())

	func maj(s: float) -> void:
		var r := sin(s * 1.45 + _g)
		_r("poitrine", -0.010 * r)
		var i: int = _o["poitrine"]
		skel.set_bone_pose_position(i, skel.get_bone_rest(i).origin + Vector3(0.0, 0.0016 * r, 0.0))
		_r("ventre", 0.004 * r, 0.012 * _n(s * 0.31, _g), 0.008 * _n(s * 0.27, _g + 4.0))
		_r("cou", 0.006 * r)
		_r("tete", 0.018 * _n(s * 0.37, _g + 1.0) + _eye.y * 0.35, 0.045 * _n(s * 0.23, _g + 2.0) + _eye.x * 0.45, 0.010 * _n(s * 0.19, _g + 3.0))
		if s > _next:
			var a := fposmod(absf(sin(s * 12.9898 + _g) * 43758.5453), 1.0)
			var c := fposmod(absf(sin(s * 78.233 + _g) * 12543.123), 1.0)
			_aim = Vector2.ZERO if a < 0.55 else Vector2((a - 0.77) * 0.9, (c - 0.5) * 0.14)
			_next = s + 1.2 + c * 3.2
		_eye += (_aim - _eye) * 0.22
		if s > _blink + 0.24:
			_blink = s + 2.1 + fposmod(absf(sin(s * 3.7 + _g) * 971.3), 1.0) * 3.4
		var e := s - _blink
		var f := pow(sin(PI * minf(1.0, e / 0.24)), 0.7) if e > 0.0 and e < 0.24 else 0.0
		for c: String in ["G", "D"]:
			var d := 1.0 if c == "G" else -1.0
			_r("bras_" + c, 0.0, 0.0, d * (0.004 + 0.006 * r))
			_r("avant_" + c, -0.010 * _n(s * 0.33, _g + d))
			_r("oeil_" + c, _eye.y, _eye.x)
			_r("paup_" + c, 0.59 * f + _eye.y * 0.6)
