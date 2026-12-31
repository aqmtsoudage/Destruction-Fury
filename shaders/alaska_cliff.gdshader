// Paroi sud de l’Alaska. Marble Cliff 04, Amal Kumar / Poly Haven, CC0.
// Lecture des cartes brutes comme dans akDecor, y compris les normales OpenGL.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D cliff_color : filter_linear_mipmap, repeat_enable;
uniform sampler2D cliff_normal : filter_linear_mipmap, repeat_enable;
uniform sampler2D cliff_ao : filter_linear_mipmap, repeat_enable;
uniform float fresh = 0.0;
varying vec3 wall_p;
varying vec3 wall_n;

varying vec3 wall_uv;

// Dérouler l’arc de la paroi au sommet, sans couture entre les pans.
vec3 cliff_uv(vec3 p) {
	float arc = atan(p.x, -p.z) * 86.0;
	vec2 uv = vec2(arc, -p.y) / 12.65;
	uv.y += 0.069 * sin(arc * 0.19) + 0.038 * sin(arc * 0.47 + p.y * 0.22);
	uv.x += 0.095 * sin(arc * 0.31 + p.y * 0.14);
	float exposure = sin(arc * 0.62 + p.y * 0.46) * 0.19 + sin(arc * 0.98 - p.y * 0.81) * 0.10;
	return vec3(uv, exposure);
}

void vertex() {
	wall_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wall_uv = cliff_uv(wall_p);
	wall_n = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
}

vec4 cliff_surface(vec3 p, vec3 n, vec3 coord, float snowfall, out vec3 relief) {
	vec2 uv = coord.xy;
	vec3 scan = texture(cliff_color, uv).rgb;
	vec3 grain = texture(cliff_normal, uv).rgb * 2.0 - 1.0;
	float cavity = texture(cliff_ao, uv).r;
	float broad = 0.69 + coord.z;
	vec3 t = normalize(vec3(-p.z, 0.0, p.x));
	vec3 off = t * grain.x + vec3(0.0, grain.y, 0.0);
	vec3 cut = normalize(n + 1.45 * (off - n * dot(n, off)));
	float hold = 0.57 * n.y + 0.43 * cut.y + coord.z + (scan.g - 0.69) * 0.34;
	hold += (1.0 - cavity) * 0.30 + snowfall * 0.21;
	float snow = smoothstep(0.52, 0.79, hold);
	float value = dot(scan, vec3(0.25, 0.60, 0.15));
	vec3 stone = vec3(0.107, 0.106, 0.128) * pow(max(value * 1.44, 0.01), 2.25);
	stone *= (0.32 + 0.68 * cavity) * (0.48 + 0.75 * broad);
	stone *= mix(vec3(0.62, 0.90, 1.3), vec3(1.0), smoothstep(-14.0, -3.0, p.y));
	vec3 cap = vec3(0.37, 0.43, 0.56) * (0.73 + 0.32 * cavity + 0.1 * (value - 0.7));
	relief = normalize(mix(cut, n, snow * 0.88));
	return vec4(mix(stone, cap, snow), snow);
}

void fragment() {
	vec3 relief;
	vec4 layer = cliff_surface(wall_p, normalize(wall_n), wall_uv, fresh, relief);
	NORMAL = normalize((VIEW_MATRIX * vec4(relief, 0.0)).xyz);
	ALBEDO = df_out(layer.rgb);
	ROUGHNESS = mix(0.92, 0.79, layer.a);
	SPECULAR = 0.3;
}
