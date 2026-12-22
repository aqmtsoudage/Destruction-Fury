// Clairière à l'aube : nappes de brume basses entre les troncs (ArenaDecor._build_dawn).
// Quad vertical tourné vers la caméra autour de la verticale (MultiMesh) ; INSTANCE_CUSTOM =
// (largeur, hauteur, opacité, phase). Bruit lent qui dérive (pas de boucle commune : phase et
// vitesse propres à chaque nappe), dense en bas, effacé en haut, sur les côtés, au pied (pas de
// ligne au sol) et de près. Couleur : brouillard froid, réchauffée face au soleil.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 cool : source_color = vec3(0.56, 0.63, 0.7);
uniform vec3 warm : source_color = vec3(0.96, 0.8, 0.58);
uniform vec3 sun_dir = vec3(0.876, 0.26, 0.409);       // vers le soleil (DAWN_SUN normé)
uniform float k = 1.0;
uniform float t = 0.0;

varying float v_a;
varying float v_w;
varying vec2 v_c;          // largeur, phase (INSTANCE_CUSTOM n'existe qu'au sommet)

float hs(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 cam = INV_VIEW_MATRIX[3].xyz;
	vec2 d = normalize(cam.xz - o.xz + vec2(0.0001));
	vec3 side = vec3(-d.y, 0.0, d.x);
	vec3 w = o + side * ((UV.x - 0.5) * INSTANCE_CUSTOM.x) + vec3(0.0, (1.0 - UV.y) * INSTANCE_CUSTOM.y, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	float dc = length(w - cam);
	v_a = INSTANCE_CUSTOM.z * smoothstep(14.0, 30.0, dc);
	vec3 vd = normalize(w - cam);
	v_w = pow(max(dot(vd, normalize(sun_dir)), 0.0), 4.0);
	v_c = INSTANCE_CUSTOM.xw;
}

void fragment() {
	float ph = v_c.y;
	vec2 q = vec2(UV.x * v_c.x * 0.09 + t * (0.025 + 0.01 * fract(ph)) + ph * 3.0, UV.y * 1.6 + ph);
	float n = vn(q) * 0.6 + vn(q * 2.3 + 5.0) * 0.4;
	float x = abs(UV.x * 2.0 - 1.0);
	float a = smoothstep(0.25, 0.75, n) * (1.0 - x * x) * smoothstep(0.0, 0.75, UV.y) * smoothstep(1.0, 0.92, UV.y);
	ALBEDO = df_out(mix(df_in(cool), df_in(warm), v_w * 0.7));
	ALPHA = clamp(a * v_a * k, 0.0, 1.0);
}
