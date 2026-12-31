class_name ZoneIndus
extends RefCounted
## Zone industrielle (tools/gen_zone_indus.py, format « ZIN1 » décrit dans le script) : un atlas, un maillage par
## secteur (écarté hors champ) et par matière, pleine ou découpée (grilles, échelles). Ombres du jour et lumière des lampes cuites par sommet, aucune lampe
## ni ombre portée de plus. Parking (six dessins) et silhouettes hautes de la Casse auto ; mêmes octets que
## docs/maps/zone_indus*.bin.


## Ajoute les maillages à parent, le sol de la zone à la hauteur y ; rend les deux matériaux, plein puis découpé
## (paramètre « nuit », 0 ou 1).
static func build(parent: Node3D, donnees: String, y: float, loin := false) -> Array[ShaderMaterial]:
	var raw := Marshalls.base64_to_raw(load(donnees).B64)
	assert(raw.decode_u32(0) == 0x314e495a)
	var hi := Quality.value("tx") >= 2 and not Quality.mobile()
	var ms: Array[ShaderMaterial] = []
	for suffixe in ["", "_decoupe"]:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/zone_indus%s%s.gdshader" % ["_loin" if loin else "", suffixe])
		m.set_shader_parameter("couleur", Tribune.tex("zone_indus_c" if hi else "zone_indus_c1k"))
		m.set_shader_parameter("relief", Tribune.tex("zone_indus_n"))
		m.set_shader_parameter("lumieres", Tribune.tex("zone_indus_e" if hi else "zone_indus_e1k"))
		ms.append(m)
	var o := 8
	for s in raw.decode_u8(4):
		var ib := raw.decode_u8(o + 1)
		var percee := raw.decode_u8(o + 2)
		var nv := raw.decode_u32(o + 4)
		var ni := raw.decode_u32(o + 8)
		o += 12
		var pos := PackedVector3Array()
		var nor := PackedVector3Array()
		var uv := PackedVector2Array()
		var col := PackedColorArray()
		pos.resize(nv)
		nor.resize(nv)
		uv.resize(nv)
		col.resize(nv)
		for i in nv:
			var p := o + i * 8
			pos[i] = Vector3(raw.decode_s16(p), raw.decode_s16(p + 2), raw.decode_s16(p + 4)) * 0.01 + Vector3(0, y, 0)
		o += nv * 8
		for i in nv:
			var p := o + i * 4
			nor[i] = Vector3(raw.decode_s8(p), raw.decode_s8(p + 1), raw.decode_s8(p + 2)) / 127.0
		o += nv * 4
		for i in nv:
			var p := o + i * 4
			uv[i] = Vector2(raw.decode_u16(p), raw.decode_u16(p + 2)) / 65535.0
		o += nv * 4
		for i in nv:
			var p := o + i * 4
			col[i] = Color8(raw[p], raw[p + 1], raw[p + 2], raw[p + 3])
		o += nv * 4
		var glow := raw.slice(o, o + nv * 4)
		o += nv * 4
		var idx := PackedInt32Array()
		idx.resize(ni)
		for i in ni:
			idx[i] = raw.decode_u16(o + i * 2) if ib == 2 else raw.decode_u32(o + i * 4)
		o += (ni * ib + 3) & ~3
		# Godot tient pour face avant le sens horaire, à l'inverse du jeu web.
		for t in range(0, ni, 3):
			var k := idx[t + 1]
			idx[t + 1] = idx[t + 2]
			idx[t + 2] = k
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = pos
		arr[Mesh.ARRAY_NORMAL] = nor
		arr[Mesh.ARRAY_TEX_UV] = uv
		arr[Mesh.ARRAY_COLOR] = col
		arr[Mesh.ARRAY_CUSTOM0] = glow
		arr[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		var mi := MeshInstance3D.new()
		mi.name = "ZoneIndustrielle%d" % s
		mi.mesh = mesh
		mi.material_override = ms[percee]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mi)
	return ms
