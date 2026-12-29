// Verdure taillée du Parking (ParkingZone), au-delà de Low et hors téléphones : haies en feuilles au bord irrégulier,
// pelouse tondue. Image de scans CC0 (tools/gen_vert.py) : R haie, V pelouse (clarté, 0,5 = moyenne), B profondeur de la haie.
// Mêmes calculs que verd() dans docs/index.html.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D vert_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool haie = false;

varying vec3 gw;
varying vec3 gn;
varying vec3 bx;      // place dans le bloc (0 à 1), et sa taille (m)
varying vec3 bs;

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
	gn = NORMAL;
	bx = VERTEX + vec3(0.5, 0.0, 0.5);
	bs = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
}

void fragment() {
	vec3 n = abs(gn);
	vec2 u = n.y > 0.5 ? gw.xz : (n.x > 0.5 ? gw.zy : gw.xy);
	vec3 c = COLOR.rgb;
	float a = 1.0;
	if (haie) {
		vec3 t = texture(vert_tex, u / 0.8).rgb;
		vec3 e = min(bx, 1.0 - bx) * bs;
		e.y = (1.0 - bx.y) * bs.y;
		e += n * 9.0;
		a = clamp(0.5 + (min(e.x, min(e.y, e.z)) - 0.075 * (1.0 - t.b)) * 6.0, 0.0, 1.0);
		c *= pow(t.r * 2.0, 1.43) * 1.5 * mix(vec3(1.05, 1.0, 0.8), vec3(1.5, 1.1, 0.55), smoothstep(0.35, 0.85, t.r))
				* (0.72 + 0.5 * vn2(gw.xz * 1.9 + gw.y * 2.3)) * mix(0.4, 1.0, smoothstep(0.0, 0.4, bx.y * bs.y));
		if (!FRONT_FACING) {
			c *= 0.2;      // dedans, entre les feuilles du bord
		}
	} else {
		float t = texture(vert_tex, u / 1.2).g, k = vn2(u * 0.45), j = vn2(u * 1.9 + 7.0);
		c *= pow(t * 2.0, 1.43) * 1.35 * (0.78 + 0.44 * j) * mix(vec3(1.5, 1.12, 0.62), vec3(1.1, 1.0, 0.78), smoothstep(0.25, 0.75, k));
	}
	ALBEDO = df_out(c);
	// Découpe répartie sur les échantillons du MSAA (a2c du jeu web) : bord à 0,5.
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 1.0;
}
