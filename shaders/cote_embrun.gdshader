// Embruns de la grande vague (scripts/arena/cote_vague.gd) : deux voiles continus, sans particules. Le premier part de la
// crête, arraché vers le large par le vent ; le second jaillit quand la lèvre touche le sol, puis précède le
// bourrelet. Bruit étiré qui défile, bords effilochés. Même calcul que vague() (docs/index.html).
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
	float s = wave_t(x);
	float zf = shore_z(x) + c.x;
	float roll = smoothstep(2.3, 4.5, s);
	vec3 q;
	float amt;
	if (foot < 0.5) {
		// Voile de la crête : le vent l'arrache et le couche vers le large.
		vec2 p = prof_at(12.0, s).xy;
		float up = 0.34 * (0.55 + 0.9 * vn2(vec2(x * 0.09, TIME * 0.5)));
		q = vec3(x, mix(c.w, c.z, 0.6) + h * (p.y - 0.04 + up * k), zf + h * (p.x + 0.12 - 0.75 * k));
		amt = smoothstep(-1.0, 0.8, s) * mix(1.0, 0.6, roll);
	} else {
		// Voile du pied : gerbe qui jaillit au choc et retombe, puis nuage devant le bourrelet.
		float hit = clamp((s - 2.1) / 2.4, 0.0, 1.0);
		float up = (0.42 * smoothstep(0.0, 0.2, hit) + 2.4 * hit * (1.0 - hit) * (1.0 - hit)) * (0.6 + 0.8 * vn2(vec2(x * 0.12 + 5.0, TIME * 0.8)));
		q = vec3(x, c.z - 0.4 + h * up * k, zf + h * (prof_at(28.0, s).x + 0.03 + 0.12 * k) + 0.4);
		q.z += (vn2(vec2(x * 0.30, TIME * 1.1)) + 0.5 * vn2(vec2(x * 0.85, TIME * 1.7)) - 0.75) * 1.9 * min(h * 0.2, 1.0);      // les langues du pied (cote_vague)
		amt = smoothstep(2.05, 2.4, s) * mix(1.0, 0.8, roll);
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
		a = smoothstep(0.12 + 0.56 * k, 0.72, n * 0.70 + m * 0.36) * (1.0 - smoothstep(0.55, 1.0, k)) * smoothstep(0.0, 0.08, k) * 0.92;
		a *= smoothstep(0.15, 0.60, abs(v.z));      // vu par la tranche, le voile serait une feuille de papier
	}
	a *= v_p.z * smoothstep(4.0, 16.0, dc);
	if (a < 0.004) {
		discard;
	}
	float back = pow(clamp(dot(v, sun_dir) * 0.5 + 0.5, 0.0, 1.0), 3.0);
	vec3 c = vec3(0.92, 0.96, 0.97) * light * (0.62 + 0.28 * k) + sun_col * (0.16 + 0.55 * back);
	ALBEDO = df_out(c);
	ALPHA = a;
}
