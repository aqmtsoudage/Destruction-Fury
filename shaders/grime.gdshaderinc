// Béton et surfaces peintes du décor : petit bruit en coordonnées du monde et béton triplanaire
// (grime() du jeu web). Inclus par grime.gdshader (deux faces), grime_front.gdshader (une face)
// et grime_fade.gdshader (pièces du toit qui s'effacent en vue aérienne).
// nf = fréquence du bruit, na = force du bruit, cc = part du béton (0 = bruit seul).
// La texture de béton n'est pas lue en sRGB : R = teinte, G et B = relief (normales).

#include "res://shaders/inc/rendu.gdshaderinc"
uniform vec4 albedo : source_color = vec4(1.0);
uniform float roughness = 0.85;
uniform float metallic = 0.0;
uniform float nf = 0.7;
uniform float na = 0.28;
uniform float cc = 1.0;
uniform bool vcol = false;           // multiplie par la couleur de sommet ou d'instance (linéaire)
uniform float opacity = 1.0;
uniform sampler2D con_tex : filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 gw;
varying vec3 gn;

float hs2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vn2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	gw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	gn = mat3(MODEL_MATRIX) * NORMAL;
}

void fragment() {
	vec3 c = df_in(albedo.rgb);
	if (vcol) {
		c *= COLOR.rgb;
	}
	vec2 p = gw.xz + gw.y * 1.7;
	c *= 1.0 - na * (vn2(p * nf) * 0.7 + vn2(p * nf * 4.0) * 0.3);
	if (cc > 0.0) {
		vec3 w = abs(normalize(gn));
		w *= w;
		w *= w;
		w /= w.x + w.y + w.z + 1e-4;
		vec3 q = gw * 0.8;
		vec3 tx = texture(con_tex, q.zy).rgb;
		vec3 ty = texture(con_tex, q.xz).rgb;
		vec3 tz = texture(con_tex, q.xy).rgb;
		vec3 t = tx * w.x + ty * w.y + tz * w.z;
		c *= mix(1.0, 0.42 + 1.16 * t.r, cc);
		vec3 g = (vec3(0.0, tx.b - 0.5, tx.g - 0.5) * w.x + vec3(ty.g - 0.5, 0.0, ty.b - 0.5) * w.y
			+ vec3(tz.g - 0.5, tz.b - 0.5, 0.0) * w.z) * (2.4 * cc);
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(g, 0.0)).xyz);
	}
	ALBEDO = df_out(c);
	ROUGHNESS = roughness;
	METALLIC = metallic;
#ifdef GRIME_FADE
	ALPHA = opacity;
#endif
}
