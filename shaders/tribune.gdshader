// Rangs de sièges et de spectateurs du Stade, du Stade XL, de la Clairière et du Dôme (scripts/arena/tribune.gd) : une bande continue
// par rang, tirée d'un rendu Blender (tools/blender/blend_tribune.py : quatre bandes de 32 places de 0,55 m, sièges vides aux
// places 30 et 31). Le public bouge place par place dans le pixel ; part : sièges occupés (réglage Public).
// CUSTOM0 : bande + tirage du bloc, rang (0 à 1), place autour du stade (0 à 1). Même calcul dans docs/index.html ('rangs').
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D image : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float jump = 0.04;
uniform float wave = 0.0;
uniform float t = 0.0;
uniform float part = 0.9;
uniform float gain = 1.0;         // Dôme : 0,74, gradins dans la pénombre

varying vec3 v_d;
varying vec3 v_n;

void vertex() {
	v_d = CUSTOM0.xyz;
	v_n = (MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
}

void fragment() {
	float k = floor(UV.x * 32.0), b = floor(v_d.x), s = floor(fract(v_d.x) * 64.0), h = fract(sin(k * 12.9898 + s * 78.233) * 43758.5453);      // s : case du tirage, insensible aux erreurs d'interpolation
	float y = ((1.0 - UV.y) * 4.0 - b) * 2.2, y0 = y, po = fract(v_d.z - t * 0.11);
	y -= (abs(sin(t * (6.0 + h * 4.0) + h * 6.283)) * jump * (0.3 + 0.7 * step(0.4, h))
		+ wave * 0.4 * smoothstep(0.0, 0.05, po) * smoothstep(0.13, 0.05, po)) * smoothstep(0.55, 1.05, y);
	vec2 q = vec2(UV.x, 1.0 - (b + y / 2.2) * 0.25);
	if (fract(h * 17.31) > part) {
		q.x = (30.0 + step(0.5, fract(h * 7.7)) + fract(UV.x * 32.0)) / 32.0;
	}
	vec4 c = textureGrad(image, q, dFdx(UV), dFdy(UV));
	vec3 a = df_in(c.rgb);
	a = mix(vec3(dot(a, vec3(0.3, 0.55, 0.15))), a, 0.86) * (1.02 + 0.5 * fract(h * 5.3)) * (1.0 - 0.3 * v_d.y) * gain;
	ALBEDO = df_out(a);
	ALPHA = y0 > 2.12 ? 0.0 : c.a;
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.45;      // sinon découpe franche au bord
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	NORMAL = normalize(v_n);
}
