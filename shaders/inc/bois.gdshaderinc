// Une promenade dans les bois : ce que partagent les shaders bois_*.gdshader (scripts/arena/bois_decor.gd).
// Mêmes formules que BOG et BOSKY dans docs/index.html. Lumières en valeurs linéaires, comme le jeu web.
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D ombre : filter_linear, repeat_disable;     // ombre des houppiers, dessinée au plan y = 22 m
uniform float b_t = 0.0;                                         // temps (s)
uniform vec4 b_gu = vec4(-400.0, 0.0, 0.22, 0.0);               // rafale : place du front, force, vent de fond
uniform vec4 b_go = vec4(-400.0, 0.0, 0.0, 0.0);                // vague dorée du réveil : place, force
uniform vec2 b_gv = vec2(0.9, 0.436);                           // sens des rafales
uniform vec3 b_sd = vec3(-0.76, 0.5, -0.41);                    // vers le soleil ou la Lune
uniform vec3 b_su = vec3(3.1, 2.0, 0.9);                         // soleil : couleur x force
uniform vec3 b_am = vec3(0.3, 0.4, 0.5);                         // ciel : couleur x force
uniform float b_cl = 0.0;                                        // nuages (0 à 1)
uniform float b_nt = 0.0;                                        // nuit
uniform float b_wet = 0.0;                                       // pluie sur les surfaces

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Ombre des houppiers en un point (1 : à l'ombre) : la carte, suivie le long du soleil.
float bo_ombre(vec3 p) {
	vec2 u = (p.xz + b_sd.xz * ((22.0 - p.y) / b_sd.y) + vec2(170.0, 130.0)) / vec2(340.0, 260.0), e = abs(u - 0.5);
	float s = e.x > 0.5 || e.y > 0.5 ? 0.55 : textureLod(ombre, u, 0.0).r;
	return s * (1.0 - 0.7 * smoothstep(12.0, 34.0, p.y));
}
// Rafale : un front qui traverse la forêt, net devant, long derrière.
float bo_vent(vec2 p) {
	float s = dot(p, b_gv) - b_gu.x;
	return b_gu.z + b_gu.y * exp(-max(s, 0.0) / 7.0) * exp(min(s, 0.0) / 55.0);
}
// Vague de lumière dorée du premier événement, depuis le côté du soleil.
float bo_or(vec2 p) {
	float s = -dot(p, normalize(b_sd.xz)) - b_go.x;
	return b_go.y * exp(-s * s / 1100.0);
}
