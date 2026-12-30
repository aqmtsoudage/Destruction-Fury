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

#ifdef GRIME_BETON
// Coulures sous les arêtes (vc.y : distance sous le haut), pied sali (vc.z : distance au pied) et bullage
// (beton() de docs/index.html). struct_beton : des données, pas des couleurs ; v = 0 en bas de l'image.
uniform sampler2D bet_tex : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 vc;
#endif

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
#ifdef GRIME_BETON
#ifdef GRIME_BOITE
	vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	vec3 q = VERTEX * s;
	bool plat = abs(NORMAL.y) > 0.5;
	vc = vec3((abs(NORMAL.x) > 0.5 ? q.z : q.x) + MODEL_MATRIX[3].x * 0.37 + MODEL_MATRIX[3].z * 0.29,
		plat ? -1.0 : s.y * 0.5 - q.y, plat ? 9.0 : q.y + s.y * 0.5);
#else
	vc = vec3(UV.x * 4.0, UV2);
#endif
#endif
}

void fragment() {
	vec3 c = df_in(albedo.rgb);
	if (vcol) {
		c *= COLOR.rgb;
	}
#ifdef GRIME_BETON
	{
		float u = vc.x * 0.25;
		float k = 0.5 + 0.5 * sin(vc.x * 0.19 + gw.y * 0.41) * sin(vc.x * 0.067 + min(vc.z, 4.0) * 0.9);
		float o = 0.5 + 0.5 * sin(vc.x * 0.71) * sin(vc.x * 0.237 + 1.7);
		float f = step(vc.y, -0.5);   // giron : pas de coulure, bullage pris en travers
		vec4 t = texture(bet_tex, vec2(u, 1.0 - mix(max(vc.y * 0.4, 0.002), vc.z * 0.4, f)));
		float r = t.r * (1.0 - f) * step(vc.y, 2.45);
		float g = texture(bet_tex, vec2(u * 1.3 + 0.21, 1.0 - clamp(vc.z / 1.2, 0.002, 0.998))).g;
		float b = t.b;
		c *= mix(vec3(1.0), mix(vec3(0.4, 0.37, 0.33), vec3(0.55, 0.3, 0.14), smoothstep(0.6, 0.85, o)), r * 0.85)
			* mix(vec3(1.0), vec3(0.45, 0.4, 0.32), g * 0.8) * (1.0 - b * 0.4) * (0.84 + 0.32 * k);
	}
#endif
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
