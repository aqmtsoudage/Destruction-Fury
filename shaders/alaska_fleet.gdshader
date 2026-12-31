// Parc de secours de l'Alaska. Positions déjà en coordonnées monde dans AKD1.
// Le verre reste opaque, sans passe de transparence ni capture de l'écran.
shader_type spatial;
render_mode specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform float fresh = 0.0;
varying vec3 fleet_p;
varying vec3 fleet_n;

void vertex() {
	fleet_p = VERTEX;
	fleet_n = NORMAL;
}

vec3 fleet_surface(vec3 base, vec3 p, vec3 n, vec3 eye, float part, float snowfall, out float rough, out float metal) {
	// Les dépôts suivent la verticale, la neige tient sur les replats.
	vec2 st = vec2(p.x + p.z * 0.73, p.z - p.x * 0.62);
	float streak = sin(st.x * 7.0 + 1.4 * sin(st.y * 8.0 + p.y * 2.2));
	float wear = 0.5 + 0.21 * streak + 0.25 * sin(p.y * 13.0 + st.y * 9.0 + streak * 1.7);
	float sky = smoothstep(0.52, 0.95, n.y + (wear - 0.5) * 0.32);
	float salt = (1.0 - smoothstep(1.05, 2.12, p.y - streak * 0.14)) * wear;
	vec3 snow = vec3(0.245, 0.284, 0.37);
	rough = 0.39 + 0.14 * wear;
	metal = 0.09;
	if (part > 0.5 && part < 1.5) {
		float horizon = reflect(-eye, n).y;
		float rim = pow(1.0 - clamp(dot(eye, n), 0.0, 1.0), 3.0);
		// Le dégradé de teinte du vitrage repère les deux joints horizontaux.
		float border = smoothstep(0.018, 0.036, abs(base.b - 0.058));
		float frost = border * (0.13 + 0.26 * wear + 0.32 * snowfall);
		base *= 0.44 + 0.94 * smoothstep(-0.15, 0.56, horizon);
		rough = 0.21 + frost * 0.24;
		return mix(base, snow, 0.18 * rim + 0.08 * frost);
	}
	if (part > 3.5) {
		rough = 0.93;
		return mix(base, snow, snowfall * 0.7);
	}
	if (part > 2.5) {
		rough = 0.87;
		metal = 0.0;
	} else if (part > 1.5) {
		metal = 0.52;
		rough = 0.43 + wear * 0.19;
		base *= 0.9 + 0.21 * wear;
	}
	base = mix(base, vec3(0.27, 0.28, 0.29), 0.10 * salt);
	float cap = sky * (0.12 * wear + 0.72 * snowfall);
	metal *= 1.0 - cap;
	rough = mix(rough, 0.94, cap);
	return mix(base, snow, cap);
}

void fragment() {
	float rough;
	float metal;
	vec3 base = fleet_surface(COLOR.rgb, fleet_p, normalize(fleet_n), normalize(CAMERA_POSITION_WORLD - fleet_p), UV.x, fresh, rough, metal);
	ALBEDO = df_out(base);
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = 0.22;
}
