// Stade (StadeDecor) : voile de poussière fine au-dessus de la terre, révélé par les projecteurs. Nappe horizontale
// additive, très légère, en bruit lent qui dérive ; effacée près de la caméra (rien entre le joueur et l'adversaire
// le plus proche), au bord de la nappe (pied des murs) et vue par la tranche.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

uniform float t = 0.0;
uniform float k = 1.0;
uniform float seed = 0.0;
uniform vec3 col : source_color = vec3(1.0, 0.93, 0.8);
varying vec3 wp;

float hs(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = wp.xz;
	float n = vn(p * 0.045 + vec2(t * 0.05, t * 0.02) + seed) * 0.65 + vn(p * 0.13 - vec2(t * 0.09, -t * 0.04) + seed * 2.0) * 0.35;
	float d = length(wp - CAMERA_POSITION_WORLD);
	float near = smoothstep(8.0, 30.0, d);
	vec2 e = min(UV, 1.0 - UV);
	float edge = smoothstep(0.0, 0.08, min(e.x, e.y));
	vec3 v = normalize(wp - CAMERA_POSITION_WORLD);
	float graze = smoothstep(0.02, 0.25, abs(v.y));
	ALBEDO = col * smoothstep(0.35, 0.85, n) * 0.055 * k * near * edge * graze;
}
