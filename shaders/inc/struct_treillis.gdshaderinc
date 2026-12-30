// Mâts en treillis : bande C de struct_acier (membrures, zigzag, goussets), découpée, sur les 4 faces du fût.
#include "res://shaders/inc/struct.gdshaderinc"

uniform sampler2D acier_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D acier_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool relief = true;
uniform float tours = 16.0;       // images de 2 m sur la hauteur du mât

varying vec3 sw;

void vertex() {
	sw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Le côté d'un CylinderMesh n'occupe que la moitié haute de l'image (v de 0 à 0,5).
	float v = UV.y * 2.0 * tours;
	vec2 u = vec2(0.629 + fract(UV.x * 4.0) * 0.367, v);
	vec2 cu = vec2(UV.x * 4.0 * 0.367, v);
	vec2 gx = dFdx(cu);
	vec2 gy = dFdy(cu);
	vec4 t = textureGrad(acier_tex, u, gx, gy);
	ALBEDO = df_out(st_sale(st_lin(t.rgb) * 1.15, sw));
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
#ifdef ST_A2C
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = u * vec2(textureSize(acier_tex, 0));
#endif
	ROUGHNESS = 0.6;
	METALLIC = 0.25;
	if (relief) {
		vec3 m = textureGrad(acier_n, u, gx, gy).xyz * 2.0 - 1.0;
		NORMAL = st_normale(NORMAL, VERTEX, vec2(cu.x, -cu.y), m);
	}
}
