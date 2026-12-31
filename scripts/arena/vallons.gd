class_name Vallons
extends Node3D
## Paysage d'été au loin (Stade, Clairière et Parking, High et xHigh) : vallons et coteaux boisés en maillage léger, arbres en
## cartes, montagnes en panorama sur un anneau. Mêmes données que le jeu web (tools/gen_vallons.py, format VAL1 décrit
## en tête du script) : assets/arenas/vallons*.bin et assets/textures/vallons*.webp. Quatre dessins, aucune ombre.

const R := 396.0                  # anneau des montagnes (m)
const ARCS := 128

## Matériaux qui lisent les photos du ciel (données par Weather._bind_sky).
var materials: Array[ShaderMaterial] = []


## pf : préfixe des données, « vallons » (Clairière), « vallons_stade » ou « vallons_parking ».
func _init(pf: String) -> void:
	name = "Vallons"
	var sol := _mat(preload("res://shaders/vallons_sol.gdshader"))
	sol.set_shader_parameter("sol", Tribune.tex(pf + "_sol"))
	var arbres := _mat(preload("res://shaders/vallons_arbres.gdshader"))
	arbres.set_shader_parameter("arbres", Tribune.tex(pf + "_arbres"))
	var mont := _mat(preload("res://shaders/vallons_mont.gdshader"))
	mont.set_shader_parameter("couleur", Tribune.tex(pf + "_mont_c"))
	mont.set_shader_parameter("normale", Tribune.tex(pf + "_mont_n"))
	mont.render_priority = -100      # derrière tous les autres objets transparents
	_read("res://assets/arenas/%s.bin" % pf, sol, arbres, mont)


## Lumière du moment : direction vers le soleil (ou la lune), nuit, brume du mauvais temps (0 à 0,8).
func light(sd: Vector3, night: bool, mist: float) -> void:
	for m in materials:
		m.set_shader_parameter("v_sun", sd)
		m.set_shader_parameter("v_night", 1.0 if night else 0.0)
		m.set_shader_parameter("v_mist", mist)
		m.set_shader_parameter("v_val", 0.14 if night else 0.46)


func _mat(shader: Shader) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	materials.append(m)
	return m


func _add(arrays: Array, mat: ShaderMaterial, aabb := AABB()) -> void:
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if aabb.has_volume():
		mi.custom_aabb = aabb
	add_child(mi)


func _read(path: String, sol: ShaderMaterial, arbres: ShaderMaterial, mont: ShaderMaterial) -> void:
	var b := FileAccess.get_file_as_bytes(path)
	if b.size() < 8 or b.slice(0, 4).get_string_from_ascii() != "VAL1":
		push_error("paysage illisible : " + path)
		return
	var o := 8
	for s in b.decode_u32(4):
		var nv := b.decode_u32(o)
		var ni := b.decode_u32(o + 4)
		o += 8
		var pos := _positions(b, o, nv)
		o += nv * 8
		var norm := PackedVector3Array()
		var uv := PackedVector2Array()
		var uv2 := PackedVector2Array()
		var col := PackedColorArray()
		norm.resize(nv)
		uv.resize(nv)
		uv2.resize(nv)
		col.resize(nv)
		var ou := o + nv * 4
		var oc := ou + nv * 4
		var od := oc + nv * 4
		for i in nv:
			norm[i] = Vector3(b.decode_s8(o + i * 4), b.decode_s8(o + i * 4 + 1), b.decode_s8(o + i * 4 + 2)) / 127.0
			var u := b.decode_u16(ou + i * 4)
			# Le jeu web retourne ses images (flipY) : v est inversé ici.
			uv[i] = Vector2(-1.0 if u == 65535 else u / 65534.0, 1.0 - b.decode_u16(ou + i * 4 + 2) / 65534.0)
			col[i] = Color8(b[oc + i * 4], b[oc + i * 4 + 1], b[oc + i * 4 + 2])
			uv2[i] = Vector2(b[od + i * 4], b[od + i * 4 + 1]) / 255.0
		o = od + nv * 4
		var idx := PackedInt32Array()
		idx.resize(ni)
		for i in ni:      # Godot affiche les faces tournant dans le sens horaire : deux sommets échangés
			var j: int = i - i % 3 + [0, 2, 1][i % 3]
			idx[i] = b.decode_u16(o + j * 2)
		o += (ni * 2 + 3) & ~3
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = pos
		a[Mesh.ARRAY_NORMAL] = norm
		a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_TEX_UV2] = uv2
		a[Mesh.ARRAY_COLOR] = col
		a[Mesh.ARRAY_INDEX] = idx
		_add(a, sol)
	# Arbres.
	var nv := b.decode_u32(o)
	var ni := b.decode_u32(o + 4)
	o += 8
	var pos := _positions(b, o, nv)
	o += nv * 8
	var col := PackedColorArray()
	var uv := PackedVector2Array()
	col.resize(nv)
	uv.resize(nv)
	for i in nv:
		col[i] = Color8(b[o + i * 4], b[o + i * 4 + 1], b[o + i * 4 + 2], b[o + i * 4 + 3])
		uv[i] = Vector2(b[o + nv * 4 + i * 4] / 255.0, 1.0 - b[o + nv * 4 + i * 4 + 1] / 255.0)
	o += nv * 8
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = pos
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_COLOR] = col
	a[Mesh.ARRAY_INDEX] = b.slice(o, o + ni * 4).to_int32_array()
	_add(a, arbres)
	o += ni * 4
	_ring(b.slice(o, o + ARCS), mont)


func _positions(b: PackedByteArray, o: int, n: int) -> PackedVector3Array:
	var p := PackedVector3Array()
	p.resize(n)
	for i in n:
		p[i] = Vector3(b.decode_s16(o + i * 8), b.decode_s16(o + i * 8 + 2), b.decode_s16(o + i * 8 + 4)) / 10.0
	return p


## Anneau des montagnes, de −2° à la crête de chaque arc (h : part de la hauteur de l'image).
func _ring(h: PackedByteArray, mont: ShaderMaterial) -> void:
	var y0 := 4.5 + R * tan(deg_to_rad(-2.0))
	var y1 := 4.5 + R * tan(deg_to_rad(24.0))
	var pos := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for i in ARCS + 1:
		var t := float(i) / ARCS * TAU
		var k := maxi(h[i % ARCS], h[(i + ARCS - 1) % ARCS]) / 255.0
		pos.append(Vector3(R * cos(t), y0, R * sin(t)))
		pos.append(Vector3(R * cos(t), y0 + (y1 - y0) * k, R * sin(t)))
		uv.append(Vector2(float(i) / ARCS, 1.0))
		uv.append(Vector2(float(i) / ARCS, 1.0 - k))
		if i < ARCS:
			var j := i * 2
			idx.append_array(PackedInt32Array([j, j + 2, j + 3, j, j + 3, j + 1]))
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = pos
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	_add(a, mont, AABB(Vector3(-1000.0, y0, -1000.0), Vector3(2000.0, y1 - y0, 2000.0)))
