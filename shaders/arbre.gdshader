// Arbres de la Clairière : couleur (arbres_a) et lumière enregistrées sous Blender (arbres_l : soleil à gauche, à droite,
// derrière ; alpha : part du ciel), pesées selon la place du soleil. Le bas passe à l'ombre des arbres voisins, l'air se
// charge de brume au loin et près du sol, plus chaude vers le soleil. Même calcul dans docs/index.html (treeSet).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, world_vertex_coords, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/arbre.gdshaderinc"
#include "res://shaders/inc/front.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D arbres_l : filter_linear_mipmap, repeat_disable;
uniform bool lumiere = true;       // Low : volume approché, sans la seconde image
uniform bool front = false;        // Champ de maïs : chaque arbre suit l'ombre du nuage à son pied (Arbres.lointain)
uniform vec3 sun_c = vec3(1.0);    // soleil, ciel, sol, appoint : couleur x force (linéaire)
uniform vec3 sky_c = vec3(0.5);
uniform vec3 gnd_c = vec3(0.1);
uniform vec3 fil_c = vec3(0.1);
uniform vec3 brume = vec3(0.4);
uniform vec3 brume_k = vec3(0.0046, 0.5, 0.2);      // densité, part en haut de l'arbre, halo vers le soleil

varying vec2 v_uv;
varying vec3 v_t;
varying vec4 v_w;
varying vec2 v_s;
varying vec3 v_p;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz, rt;
	vec4 c = INSTANCE_CUSTOM;
	float hv, row = UV.y;
	vec2 uv;
	vec2 to = CAMERA_POSITION_WORLD.xz - o.xz;
	vec3 w = arbre(o, c, UV, to, CAMERA_POSITION_WORLD.y - o.y, MODEL_MATRIX[1].xz, rt, hv, uv);
	v_uv = uv;
	VERTEX = w;
	float fl = c.y > 0.5 ? -1.0 : 1.0, sx = dot(sun_dir, rt) * fl, sz = dot(sun_dir.xz, normalize(to));
	v_w = vec4(max(-sx, 0.0), max(sx, 0.0), max(sz, 0.0), max(-sz, 0.0));
	v_w *= v_w;
	v_w.xy += sun_dir.y * sun_dir.y * 0.55;
	float h = fract(c.y * 7.31);
	v_t = mix(vec3(0.84, 0.94, 1.02), vec3(1.2, 1.06, 0.84), h) * (0.84 + 0.32 * fract(h * 9.7));
	if (lumiere && c.x > 3.5 && fract(h * 3.17) > 0.9) {
		v_t *= vec3(1.42, 0.8, 0.52);      // un feuillu sur dix a tourné
	}
	if (front) {
		v_t *= front_light(o.xz);
	}
	v_s = vec2(smoothstep(c.z - 1.4, c.z + 1.8, hv * c.w + o.y), row * 0.25);
	v_p = w - CAMERA_POSITION_WORLD;
}

void fragment() {
	vec4 c = texture(arbres_a, v_uv);
	float d = length(v_p), th = mix(0.5, 0.32, smoothstep(20.0, 130.0, d));
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.06 : th;      // sinon découpe franche au bord
	ALPHA_ANTIALIASING_EDGE = th - 0.06;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	vec4 l;
	if (lumiere) {
		l = texture(arbres_l, v_uv);
		l.a = max(l.a - 0.3, 0.0) / 0.7;
		l *= l * 1.25;
	} else {
		float x = fract(v_uv.x * 4.0) - 0.5;
		l = vec4(0.24 - x * 0.5, 0.24 + x * 0.5, 0.04 + abs(x) * 0.5, 0.45 + abs(x));
	}
	vec3 su = sun_c * v_s.x;
	vec3 e = su * (l.r * v_w.x + l.g * v_w.y + (l.r + l.g) * 0.62 * v_w.z) + su * vec3(1.15, 1.05, 0.55) * (l.b * v_w.w * 1.25)
		+ (mix(gnd_c, sky_c, 0.5 + 0.4 * v_s.y) * 0.95 + fil_c * 0.4) * l.a;
	vec3 al = df_in(c.rgb) * v_t;
	al = mix(vec3(dot(al, vec3(0.3, 0.6, 0.1))), al, 0.82);
	float w = pow(max(dot(v_p / d, sun_dir), 0.0), 5.0);
	float hz = (1.0 - exp(-max(d - 45.0, 0.0) * brume_k.x)) * (brume_k.y + (1.0 - brume_k.y) * (1.0 - v_s.y))
		* (14.0 / max(CAMERA_POSITION_WORLD.y, 14.0));      // vue d'en haut : la nappe de brume se traverse vite
	ALBEDO = df_out(mix(al * e, brume + sun_c * w * brume_k.z, hz));
}
