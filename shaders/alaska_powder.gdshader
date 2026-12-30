// Poudre fine éjectée par les pneus. Le même volume est vu sous tous les angles.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/fx_particle.gdshaderinc"

varying vec3 cloud_offset;
varying vec3 cloud_center;

// Orienter le disque vers l’œil, même en bord d’image. À r/d ≤ 0,28,
// le rayon apparent sur ce plan vaut au plus 1,042 rayon de la sphère.
vec3 powder_offset(vec3 delta, vec2 uv) {
	vec3 axis = normalize(delta);
	vec3 up = abs(axis.y) < 0.99 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0);
	vec3 x = normalize(cross(axis, up));
	return 1.05 * (x * uv.x + cross(x, axis) * uv.y);
}

void vertex() {
	vec4 col;
	float t;
	vec4 p = fx_particle(MODEL_MATRIX, COLOR, col, t);
	vec3 delta = p.xyz - CAMERA_POSITION_WORLD;
	float dist = length(delta);
	fade = smoothstep(1.0, 2.8, dist) * (1.0 - smoothstep(22.0, 32.0, dist));
	if (p.w <= 0.0 || fade <= 0.0) {
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
	} else {
		float radius = min(p.w * 0.5, dist * 0.28);
		cloud_offset = powder_offset(delta, VERTEX.xy * 2.0);
		cloud_center = delta / radius;
		POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p.xyz + cloud_offset * radius, 1.0);
		sd = vec2(INSTANCE_CUSTOM.x, t);
		COLOR = col;
	}
}

// Intégration dans une sphère en coordonnées monde, en unités de rayon.
// La caméra traverse cinq couches de densité, du premier au dernier contact.
vec2 powder_column(vec3 offset, vec3 center, vec2 phase) {
	vec3 ray = normalize(center + offset);
	vec3 mid = offset - ray * dot(offset, ray);
	float half_path = sqrt(max(0.0, 1.0 - dot(mid, mid)));
	if (half_path <= 0.001) return vec2(0.0);
	float mass = 0.0;
	float lit = 0.0;
	vec3 key = normalize(vec3(-0.8, 0.36, -0.6));
	vec3 turn = vec3(phase.x * 31.0, phase.x * 19.0 - phase.y * 3.2, phase.x * 53.0);
	for (int i = 0; i < 5; i++) {
		vec3 q = mid + ray * (float(i) * 0.4 - 0.8) * half_path;
		vec3 wave = sin(q.yzx * 5.3 + turn + sin(q.zxy * 9.0 - turn));
		float density = max(0.0, 1.0 - dot(q, q) + dot(wave, vec3(0.42, 0.39, 0.37)));
		density *= 1.0 - smoothstep(0.54, 1.0, dot(q, q));
		mass += density;
		lit += density * clamp(0.49 + 0.69 * dot(q + wave * 0.29, key) + 0.51 * q.y, 0.0, 1.0);
	}
	float forward = pow(max(dot(ray, key), 0.0), 4.0);
	return vec2(mass * half_path * 0.4, lit / max(mass, 0.001) + 0.38 * forward);
}

void fragment() {
	vec2 cloud = powder_column(cloud_offset, cloud_center, sd);
	float opacity = 1.0 - exp(-cloud.x * COLOR.a * fade);
	if (opacity < 0.009) discard;
	vec3 tint = mix(vec3(0.50, 0.62, 0.83), vec3(1.24, 1.17, 1.08), cloud.y);
	ALBEDO = df_out(fx_web(min(tint * COLOR.rgb, vec3(0.98))));
	ALPHA = opacity;
}
