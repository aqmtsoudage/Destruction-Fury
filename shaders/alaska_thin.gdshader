// Alaska, glace fragile (scripts/arena/alaska_thin.gd) : fissures qui s'ouvrent sous une voiture et trous où elle coule.
// Un carré posé sur la glace par marque ; INSTANCE_CUSTOM : x 0 fissure, 1 trou ; y force, 0 à 1 ; z tirage ;
// w date de naissance (horloge now). Couleurs affichées, comme shaders/alaska_far.gdshader ; mêmes formules que
// AKTH dans docs/index.html.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never, blend_mix;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"

uniform sampler2D ice_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 amb_sky = vec3(0.33, 0.40, 0.62);
uniform vec3 moon_c = vec3(0.26, 0.30, 0.38);
uniform vec3 moon_dir = vec3(0.5, 0.47, 0.73);
uniform float now = 0.0;
global uniform vec4 df_sky;

varying vec2 v_p;
varying vec3 v_w;
varying flat vec4 v_k;

void vertex() {
	v_p = VERTEX.xz * 2.0;
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_k = INSTANCE_CUSTOM;
}

// Géométrie exprimée dans le repère du lac. Seule la pointe avance avec l'usure.
float ice_hash(float a) {
	float x = fract(a * 0.1031);
	x *= x + 33.33;
	return fract(x * (x + x));
}

float ice_jag(float r, float seed) {
	float p = r * 13.0;
	return mix(ice_hash(floor(p) + seed), ice_hash(floor(p) + seed + 1.0), fract(p)) - 0.5;
}

// Un secteur par faille. La bifurcation part du même point quelle que soit la charge.
vec2 ice_fault(vec2 p, float seed, float wear, float aa) {
	float r = length(p);
	float a = atan(p.y, p.x + 0.00001) * 1.27323954 + 4.0 + seed * 8.0;
	float cell = floor(a);
	float key = mod(cell, 8.0) + seed * 91.0;
	float h = ice_hash(key);
	float angle = (fract(a) - 0.5 - (h - 0.5) * 0.34) * 0.78539816;
	float drift = min(r, 0.17) * 0.31 * ice_jag(r, key + 7.0);
	float cross_dist = r * angle + drift;
	float tip = (0.25 + 0.74 * wear) * (0.68 + 0.32 * ice_hash(key + 25.0));
	float active_tip = 1.0 - smoothstep(tip - 0.06, tip, r);
	float width = (0.0012 + 0.0042 * wear) * (1.0 - 0.72 * r) * (0.72 + h * 0.52);
	float fork = 0.19 + h * 0.23;
	float fork_dist = cross_dist + (r - fork) * (h < 0.5 ? -0.39 : 0.39);
	float branch = smoothstep(0.25, 0.62, wear) * step(fork, r) * (1.0 - smoothstep(fork + 0.09, fork + 0.27, r));
	float line = 1.0 - smoothstep(width, width + aa, abs(cross_dist));
	line = max(line, (1.0 - smoothstep(width * 0.3, width * 0.3 + aa, abs(fork_dist))) * branch);
	float bevel = 1.0 - smoothstep(width, width + 0.013 + aa, abs(cross_dist - 0.009));
	return vec2(line, bevel) * active_tip;
}

vec4 ice_break(vec2 uv, vec3 world, vec4 state, float age, vec3 eye, vec3 sky, vec3 moon, vec3 light_dir) {
	float seed = floor(state.z * 64.0 + 0.5) / 64.0;
	float wear = state.y;
	float scale = state.x < 0.5 ? (1.6 + 3.2 * wear) / 4.8 : 1.0;
	vec2 p = uv * scale;
	float r = length(p);
	float aa = max(0.0012, 0.62 * length(fwidth(p)));
	vec2 edge = ice_fault(p, seed, wear, aa);
	vec3 grain = texture(ice_tex, p * 0.47 + seed * 7.0).rgb;
	vec3 white = vec3(0.97, 0.99, 1.0) * (sky * 0.75 + moon * 0.4 + vec3(0.19, 0.19, 0.18));
	vec3 dark = vec3(0.012, 0.058, 0.089);
	vec3 c;
	float alpha;
	if (state.x < 0.5) {
		// D'abord des traits fins, puis des plaques blanchies, enfin de l'eau en pression.
		float radius = 0.16 + 0.61 * wear;
		float field = 1.0 - smoothstep(radius * 0.48, radius, r + (grain.b - 0.5) * 0.13);
		float stressed = smoothstep(0.29, 0.78, wear);
		float critical = smoothstep(0.67, 1.0, wear);
		float lace = min(1.0, grain.r * 1.53 + grain.g * 0.61);
		float rim = max(edge.x, lace * field * stressed);
		float shadow = max(edge.y * 0.74, field * (0.13 + critical * 0.68));
		float live = 1.0 - smoothstep(0.05, 0.88, age);
		float splinters = field * smoothstep(0.54, 0.82, grain.b) * critical;
		rim = max(rim, splinters * 0.62) * (0.72 + 0.28 * smoothstep(0.17, 0.65, grain.b));
		alpha = rim + (1.0 - rim) * shadow;
		c = mix(dark, white * (0.74 + live * (0.14 + critical * 0.18)), rim / max(alpha, 0.001));
		alpha *= smoothstep(0.02, 0.14, wear) * (0.54 + 0.46 * live);
	} else {
		// Le trou n'existe qu'après la noyade. Épaisseur visible, eau agitée, puis écume résiduelle.
		float a = atan(p.y, p.x + 0.00001) * 2.705634;
		float j = floor(a);
		float irregular = mix(ice_hash(mod(j, 17.0) + seed * 53.0), ice_hash(mod(j + 1.0, 17.0) + seed * 53.0), fract(a));
		float radius = (0.53 + 0.27 * irregular + 0.065 * (grain.b - 0.5)) * (1.0 - 0.55 * exp(-age * 5.0));
		float d = r - radius;
		float inside = 1.0 - smoothstep(-aa, aa, d);
		float swell = sin(r * 34.0 - age * 9.0) * exp(-age * 0.9) + 0.35 * sin(world.x * 3.1 + age * 1.7) * sin(world.z * 2.7 - age * 1.3);
		vec3 n = normalize(vec3(p.x * swell * 0.25, 1.0, p.y * swell * 0.25));
		vec3 rw = reflect(-eye, n);
		float fr = 0.03 + 0.7 * pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 4.0);
		vec3 water = vec3(0.006, 0.021, 0.033) + sky * mix(0.9, 0.35, clamp(rw.y, 0.0, 1.0)) * fr + moon * pow(max(dot(rw, normalize(light_dir)), 0.0), 60.0);
		float foam = texture(ice_tex, p * 0.55 + vec2(age * 0.03, -age * 0.02) + seed).b;
		foam = smoothstep(0.54, 0.92, foam + 0.43 * exp(-age * 0.8)) * exp(-age * 0.52);
		float lip = 1.0 - smoothstep(0.0, 0.012 + aa + grain.r * 0.05, abs(d));
		float cut = smoothstep(-0.066, -0.004, d) * clamp(0.39 - dot(eye.xz, p), 0.0, 1.0);
		water = mix(water, vec3(0.17, 0.55, 0.69) * (sky + moon), cut);
		c = mix(white, mix(water, white, foam * 0.81), inside * (1.0 - lip));
		alpha = max(max(inside, lip), max(edge.x, grain.r * (1.0 - smoothstep(radius, 1.0, r))) * 0.9);
	}
	return vec4(min(c, vec3(0.95)), clamp(alpha, 0.0, 1.0) * (1.0 - smoothstep(0.93, 1.0, length(uv))));
}

void fragment() {
	vec4 layer = ice_break(v_p, v_w, v_k, max(now - v_k.w, 0.0), normalize(CAMERA_POSITION_WORLD - v_w), amb_sky, moon_c, moon_dir);
	ALPHA = layer.a;
	ALBEDO = df_out(df_untonemap(layer.rgb, df_sky.w));
}
