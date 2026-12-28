// Une promenade dans les bois : feuillages et toiles (cartes découpées, deux faces). COLOR : teinte (128 : neutre), alpha : prise
// au vent. Lumière calculée au sommet, sans celle du moteur : ciel, sol, appoint, soleil filtré par les houppiers et lumière qui
// traverse la feuille à contre-jour. Mêmes formules que boFeu dans docs/index.html.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, world_vertex_coords, alpha_to_coverage;
#include "res://shaders/inc/bois.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D image : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 ag = vec3(0.1, 0.12, 0.05);     // lumière renvoyée par le sol : couleur x force
uniform vec3 fi = vec3(0.1);                  // appoint : couleur x force
uniform vec3 fd = vec3(0.0, 1.0, 0.0);        // vers l'appoint
uniform bool toile = false;                   // panneaux et bannières
uniform bool olive = false;                   // au-delà de Low : feuilles olive d'un vrai sous-bois, pas émeraude
uniform float loin = 0.0;                     // herbes et fougères : s'effacent à cette distance (m), 0 : jamais

varying vec3 v_c;
varying float v_d;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz, c = COLOR.rgb * 2.0;
	if (INSTANCE_CUSTOM.x > 0.5) {
		float h = INSTANCE_CUSTOM.x - 1.0;
		if (loin > 0.0) {
			VERTEX = o + (VERTEX - o) * (1.0 - smoothstep(loin * 0.72, loin, distance(CAMERA_POSITION_WORLD.xz, o.xz)));
		}
		c *= mix(vec3(0.82, 0.93, 0.94), vec3(1.12, 1.04, 0.8), h) * (0.86 + 0.28 * fract(h * 7.3));
	} else {
		o = vec3(0.0, VERTEX.y - 2.0, 0.0);
	}
	vec3 n = normalize(NORMAL);
	float g = bo_vent(o.xz + VERTEX.xz * 0.15), ph = dot(VERTEX.xz, vec2(0.31, 0.23)) + VERTEX.y * 0.11, k = COLOR.a * min(1.5, 0.24 + 0.045 * max(0.0, VERTEX.y - o.y));
	VERTEX.xz += b_gv * k * g * (0.62 + 0.5 * sin(b_t * 1.9 + ph) + 0.2 * sin(b_t * 4.7 + ph * 3.1));
	VERTEX.y -= k * g * g * 0.35;
	VERTEX += vec3(sin(b_t * 6.1 + ph * 7.0), sin(b_t * 5.3 + ph * 9.0), cos(b_t * 5.7 + ph * 8.0)) * k * 0.055 * (0.3 + g);
	float s = max(1.0 - bo_ombre(VERTEX), 0.6 * min(1.0, bo_or(VERTEX.xz))), nl = dot(n, b_sd);
	if (loin > 0.0) {                         // au ras du sol : troncs et feuillages voisins cachent la moitié du soleil, pied à l'ombre
		s *= 0.55;
		c *= 0.45 + 0.55 * min(1.0, COLOR.a * 2.0);
	}
	vec3 li = mix(ag, b_am, 0.5 + 0.5 * n.y) + fi * max(dot(n, fd), 0.0);
	if (toile) {
		li += b_su * s * (0.25 + 0.75 * abs(nl));
	} else {
		float tr = pow(clamp(dot(normalize(VERTEX - CAMERA_POSITION_WORLD), b_sd), 0.0, 1.0), 3.0);
		li += b_su * s * (clamp(nl * 0.62 + 0.38, 0.0, 1.0) * 0.8 + tr * vec3(0.8, 0.85, 0.3));
	}
	v_c = c * li * (1.0 - 0.2 * b_wet) + b_su * vec3(0.95, 0.55, 0.05) * min(1.0, bo_or(VERTEX.xz)) * (0.2 + 0.8 * smoothstep(3.0, 20.0, VERTEX.y));      // la vague dorée allume les cimes
	v_d = distance(VERTEX, CAMERA_POSITION_WORLD);
}

void fragment() {
	vec4 c = texture(image, UV);
	// Découpe sur un pixel, répartie sur les échantillons du MSAA (feuillage du jeu web).
	ALPHA = c.a;
	float th = mix(0.5, 0.26, smoothstep(12.0, 110.0, v_d));
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.06 : th;      // sinon découpe franche au bord
	ALPHA_ANTIALIASING_EDGE = th - 0.06;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	vec3 a = df_in(c.rgb);
	if (olive) {
		a = mix(vec3(dot(a, vec3(0.3, 0.6, 0.1))), a, 0.72) * vec3(1.12, 1.0, 0.86);
	}
	ALBEDO = df_out(a * v_c);
}
