class_name CasseRempart
extends RefCounted
## Rempart d'épaves de la Casse auto, à la place des gradins (visuel seulement) : le tirage fixe de
## tools/gen_casse_rempart.py, le même que le jeu web (docs/maps/casse_rempart.bin).
## Premier rang détaillé, rangs hauts et second plan en carcasses (CasseEpaves.carcasses), ferraille et talus de terre.
## Un MultiMesh par modèle et par zone (nord, sud, est, ouest) : ce qui est hors champ n'est pas dessiné ; la ferraille
## en un seul. Aucune ombre portée. Les lampes de l'atelier et les phares ne l'éclairent pas (calque du décor) : sa
## lumière est dans casse_tole.gdshader (`rempart`).

const DATA := preload("res://assets/arenas/casse_rempart_data.gd")
## Teintes de la ferraille (FER du jeu web).
const FER := [0x6a4832, 0x57524e, 0x7a5638, 0x46403a]


static func construire(decor: ArenaDecor) -> void:
	var raw := Marshalls.base64_to_raw(DATA.B64)
	if raw.size() < 5 or raw.slice(0, 4).get_string_from_ascii() != "REM1":
		push_error("CasseRempart : données illisibles")
		return
	var premiers: Array[ArrayMesh] = []
	var ferraille: Array[ArrayMesh] = []
	var off := CasseEpaves.lire(raw, 5, raw.decode_u8(4), false, premiers)
	off = CasseEpaves.lire(raw, off + 1, raw.decode_u8(off), false, ferraille)
	var jeux := [premiers, CasseEpaves.carcasses(), ferraille]

	var n := raw.decode_u16(off)
	off += 2
	var groupes := {}      # jeu, modèle, zone → octets de ses épaves
	for i in n:
		var cle := Vector3i(raw.decode_u8(off), raw.decode_u8(off + 1), raw.decode_u8(off + 2))
		if not groupes.has(cle):
			groupes[cle] = PackedInt32Array()
		groupes[cle].append(off)
		off += 40

	var neuf := Quality.level() > 0      # tôle écaillée ; Low : rouille mate, comme les piles
	var mat := CasseNight.tole_mat(true) if neuf else CasseNight.stack_mat()
	for cle: Vector3i in groupes:
		var liste: PackedInt32Array = groupes[cle]
		var mesh: ArrayMesh = jeux[cle.x][cle.y]
		var mm := decor._multimesh(mesh, mat, liste.size(), true, neuf, false)
		for i in liste.size():
			var o := liste[i]
			var p := Vector3(raw.decode_float(o + 4), raw.decode_float(o + 8), raw.decode_float(o + 12))
			var q := Quaternion(raw.decode_float(o + 16), raw.decode_float(o + 20), raw.decode_float(o + 24), raw.decode_float(o + 28)).normalized()
			var s := raw.decode_float(o + 32)
			var b := Basis(q) * Basis.from_scale(Vector3(s, s, s))
			# La tôle compte ses hauteurs depuis le bas de la voiture : le maillage est remonté, l'instance redescendue.
			mm.set_instance_transform(i, Transform3D(b, p - b * Vector3(0.0, float(mesh.get_meta("demi")), 0.0)))
			var teinte := raw.decode_u8(o + 3)
			mm.set_instance_color(i, ArenaDecor.srgb(FER[teinte % FER.size()]) if cle.x == 2
					else CasseNight.srgb_vive(teinte).lerp(Color(0.2, 0.18, 0.16), 0.14))
			if neuf:      # recouverte, graine, usure, assombrissement
				mm.set_instance_custom_data(i, Color(raw.decode_u8(o + 36) / 255.0, raw.decode_u8(o + 37) / 255.0,
						raw.decode_u8(o + 38) / 255.0, raw.decode_u8(o + 39) / 255.0 * 1.2))
	_talus(decor, raw, off)


## La terre monte de la barrière au pied du rempart : la matière du sol de l'aire (ground.gdshader replie sa peinture
## en miroir hors de l'aire, et calcule à ses sommets la lumière de l'atelier).
static func _talus(decor: ArenaDecor, raw: PackedByteArray, off: int) -> void:
	var nv := raw.decode_u16(off)
	var nt := raw.decode_u16(off + 2)
	off += 4
	var v := PackedVector3Array()
	v.resize(nv)
	for i in nv:
		v[i] = Vector3(raw.decode_float(off), raw.decode_float(off + 4), raw.decode_float(off + 8))
		off += 12
	var idx := PackedInt32Array()
	idx.resize(nt * 3)
	var nrm := PackedVector3Array()
	nrm.resize(nv)
	for t in nt:
		var a := raw.decode_u16(off)
		var b := raw.decode_u16(off + 2)
		var c := raw.decode_u16(off + 4)
		off += 6
		var f := (v[b] - v[a]).cross(v[c] - v[a])      # vers le haut ; pondéré par l'aire, comme computeVertexNormals
		nrm[a] += f
		nrm[b] += f
		nrm[c] += f
		idx[t * 3] = a      # Godot affiche les faces dont les sommets tournent dans le sens horaire.
		idx[t * 3 + 1] = c
		idx[t * 3 + 2] = b
	for i in nv:
		nrm[i] = nrm[i].normalized()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var mi := MeshInstance3D.new()
	mi.name = "Talus"
	mi.mesh = mesh
	mi.material_override = decor.arena.ground_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.set_meta("sol", true)      # Reflections.tag : garde le calque du sol (reflets de la sonde, pas les lampes)
	mi.layers = Arena.GROUND_LAYER
	decor.add_child(mi)
