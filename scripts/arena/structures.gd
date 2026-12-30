extends RefCounted
## Charpentes et béton des arènes à gradins (Stade, Clairière, Dôme ; Casse auto : charpente et mâts seuls) : acier
## peint usé, tôle salie, coulures, marches, avec les images struct_* (tools/gen_structures.py), comme le même bloc de
## docs/index.html. Low et Textures « Simples » gardent les matériaux unis.

const ACIER := preload("res://shaders/struct_acier.gdshader")
const ACIER_NS := preload("res://shaders/struct_acier_ns.gdshader")
const ACIER_2F := preload("res://shaders/struct_acier_2f.gdshader")
const ACIER_FONDU := preload("res://shaders/struct_acier_fondu.gdshader")
const TOLE := preload("res://shaders/struct_tole.gdshader")
const TOLE_NS := preload("res://shaders/struct_tole_ns.gdshader")
const TOLE_FONDU := preload("res://shaders/struct_tole_fondu.gdshader")


static func actif() -> bool:
	return Quality.level() > 0 and Quality.value("tx") > 0


## Image struct_<n> ; moitié (_m) sur téléphone et en Textures 1K.
static func tex(n: String) -> Texture2D:
	return Tribune.tex("struct_" + n + ("_m" if Quality.value("tx") < 2 or Quality._phone() else ""))


static func _lin(hex: int) -> Vector3:
	var c := Color.hex((hex << 8) | 0xff).srgb_to_linear()
	return Vector3(c.r, c.g, c.b)


static func _mat(shader: Shader) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("macro_tex", load("res://assets/textures/macro.webp"))
	return m


## Acier usé (voir shaders/inc/struct_acier.gdshaderinc). hex : couleur de la peinture d'avant ; rk : rouille.
## Les pièces du toit reçoivent aussi le shader de fondu (vue aérienne).
static func acier(shader: Shader, hf: Vector3, axe: int, bande: int, hex: int, rk: float, phase := false) -> ShaderMaterial:
	var m := _mat(shader)
	var p := _lin(0x838a8e)
	var k := _lin(hex)
	m.set_shader_parameter("acier_tex", tex("acier"))
	m.set_shader_parameter("acier_n", tex("acier_n"))
	m.set_shader_parameter("relief", Quality.hq())
	m.set_shader_parameter("hf", hf)
	m.set_shader_parameter("axe", axe)
	m.set_shader_parameter("bande", bande)
	m.set_shader_parameter("phase", phase)
	m.set_shader_parameter("teinte", Vector3(k.x / p.x, k.y / p.y, k.z / p.z))
	m.set_shader_parameter("rouille", rk)
	m.set_meta("fondu", ACIER_FONDU)
	return m


static func tole(shader: Shader, image: Texture2D, hex: int, rugo: float, metal: float, lueur: float, uv_k: Vector2) -> ShaderMaterial:
	var m := _mat(shader)
	m.set_shader_parameter("tole_tex", image)
	m.set_shader_parameter("teinte", _lin(hex))
	m.set_shader_parameter("rugosite", rugo)
	m.set_shader_parameter("metal", metal)
	m.set_shader_parameter("lueur", lueur)
	m.set_shader_parameter("uv_k", uv_k)
	m.set_meta("fondu", TOLE_FONDU)
	return m


## Béton grime (ArenaDecor.sm) avec coulures. boite : blocs d'instances, couleur par instance.
static func beton(hex: int, rough: float, boite := false) -> ShaderMaterial:
	var m := ArenaDecor.grime(0xffffff if boite else hex, rough, 0.7, 0.28, 1.0, true, boite)
	m.shader = preload("res://shaders/grime_beton_boite.gdshader") if boite else preload("res://shaders/grime_beton.gdshader")
	m.set_shader_parameter("bet_tex", tex("beton"))
	return m


## pente : au Dôme, la lumière venant de la piste est trop faible dans Godot, les contremarches y viraient au noir.
static func marches(pente := 1.0) -> ShaderMaterial:
	var m := _mat(preload("res://shaders/struct_marches.gdshader"))
	m.set_shader_parameter("marches_tex", tex("marches"))
	m.set_shader_parameter("marches_n", tex("marches_n"))
	m.set_shader_parameter("relief", Quality.hq())
	m.set_shader_parameter("pente", pente)
	return m


## Mât en treillis de hauteur h (mètres).
static func treillis(h: float) -> ShaderMaterial:
	var m := _mat(preload("res://shaders/struct_treillis_a2c.gdshader") if Quality.a2c() else preload("res://shaders/struct_treillis.gdshader"))
	m.set_shader_parameter("acier_tex", tex("acier"))
	m.set_shader_parameter("acier_n", tex("acier_n"))
	m.set_shader_parameter("relief", Quality.hq())
	m.set_shader_parameter("tours", h / 2.0)
	return m
