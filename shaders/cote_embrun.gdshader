// Embruns de la grande vague (scripts/arena/cote_vague.gd) : deux voiles continus, sans particules. Le premier part de la
// crête, arraché vers le large par le vent ; le second se dresse devant la vague quand la lèvre retombe, puis précède le
// rouleau. Bruit étiré qui défile, bords effilochés. Même calcul que vague() (docs/index.html).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/cote_vague.gdshaderinc"

varying vec3 v_w;
varying vec4 v_p;                      // hauteur dans le voile (0 à 1), voile (0 crête, 1 pied), force, hauteur de la crête (m)

void vertex() {
	float x = VERTEX.x, k = VERTEX.y, foot = VERTEX.z;
	vec4 c = column(x);
	float h = crest_h(x, c.y);
	float st = stage_at(x);
	float zf = shore_z(x) + c.x;
	float roll = smoothstep(2.5, 3.6, st);
	vec3 q;
	float amt;
	if (foot < 0.5) {
		// Voile de la crête : monte de 0,32 h et part de 1,1 h en arrière.
		float up = 0.34 * (0.55 + 0.9 * vn2(vec2(x * 0.09, TIME * 0.5)));
		q = vec3(x, mix(c.w, c.z, 0.6) + h * (mix(0.90, 0.72, roll) + up * k), zf - h * (0.10 + 0.25 * (1.0 - roll) + 0.75 * k));
		amt = smoothstep(0.9, 1.8, st) * mix(1.0, 0.65, roll);
	} else {
		// Voile du pied : gerbe sous la lèvre qui tombe, puis nuage devant le rouleau.
		float up = mix(0.62, 0.52, roll) * (0.45 + 1.1 * vn2(vec2(x * 0.12 + 5.0, TIME * 0.8)));
		q = vec3(x, c.z - 0.4 + h * up * k, zf + h * (mix(0.62, 0.20, roll) + 0.16 * k));
		amt = smoothstep(2.1, 3.0, st);
	}
	q.y = mix(-8.0, q.y, step(0.02, c.y));
	VERTEX = q;
	v_w = q;
	v_p = vec4(k, foot, amt * smoothstep(0.06, 0.25, c.y) * vg.w, h);
}

void fragment() {
	float k = v_p.x;
	float t = TIME;
	vec3 v = normalize(v_w - CAMERA_POSITION_WORLD);
	float dc = length(v_w - CAMERA_POSITION_WORLD);
	float a;
	if (v_p.y < 0.5) {
		vec2 p = vec2(v_w.x * 0.22 + k * 1.2, k * 1.1 - t * 0.9);
		float n = fbm(p + (vn2(p * 1.7) - 0.5) * 0.9);
		float m = fbm(vec2(v_w.x * 0.9, k * 2.2 - t * 1.7));
		a = smoothstep(0.30 + 0.34 * k, 0.86, n * 0.75 + m * 0.30) * (1.0 - k) * smoothstep(0.0, 0.10, k) * 0.85;
	} else {
		vec2 p = vec2(v_w.x * 0.20, k * v_p.w * 0.17 - t * 1.3);
		float n = fbm(p + (vn2(p * 2.1 + 3.0) - 0.5) * 1.1);
		float m = fbm(vec2(v_w.x * 0.85 + 4.0, k * v_p.w * 0.62 - t * 2.6));
		a = smoothstep(0.24 + 0.50 * k, 0.80, n * 0.70 + m * 0.36) * (1.0 - smoothstep(0.55, 1.0, k)) * smoothstep(0.0, 0.08, k) * 0.92;
	}
	a *= v_p.z * smoothstep(2.0, 9.0, dc);
	if (a < 0.004) {
		discard;
	}
	float back = pow(clamp(dot(v, sun_dir) * 0.5 + 0.5, 0.0, 1.0), 3.0);
	vec3 c = vec3(0.92, 0.96, 0.97) * light * (0.62 + 0.28 * k) + sun_col * (0.16 + 0.55 * back);
	ALBEDO = df_out(c);
	ALPHA = a;
}
