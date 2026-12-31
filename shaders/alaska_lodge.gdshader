// Refuge des Aurores, High et xHigh sur ordinateur. Coordonnées monde AKD1.
shader_type spatial;
#include "res://shaders/inc/rendu.gdshaderinc"
uniform float fresh = 0.0;
varying vec3 lodge_p;

void vertex() {
	lodge_p = VERTEX;
}

vec3 lodge_surface(vec3 base, vec3 p, float part, float snowfall, out float rough) {
	float u = p.x + p.z;
	float v = p.y;
	rough = 0.88;
	if (part < 1.5) {
		// Fil horizontal des fûts et vertical des montants.
		if (part > 0.5) {
			u = p.y;
			v = p.x + p.z;
		}
		float warp = sin(u * 3.2 + v * 8.0) + 0.42 * sin(u * 6.3 - v * 12.0);
		float grain = v * 96.0 + warp * 1.53 + 0.9 * sin(u * 0.85);
		float fibre = 1.0 - smoothstep(0.7, 2.8, fwidth(grain));
		base *= 0.96 + 0.08 * sin(v * 26.0 + warp) + fibre * (0.125 * sin(grain) + 0.054 * sin(grain * 2.4));
		rough = 0.74;
	} else if (part < 2.5) {
		base *= 0.97 + 0.12 * sin(u * 23.0 + sin(v * 31.0)) * cos(v * 20.0 - u * 13.0);
	} else if (part < 3.5) {
		rough = 0.48;
	} else if (part < 4.5) {
		base = mix(base, vec3(0.245, 0.284, 0.37), snowfall * 0.46);
	} else {
		rough = 0.23;
	}
	return base;
}

void fragment() {
	float rough;
	ALBEDO = df_out(lodge_surface(COLOR.rgb, lodge_p, UV.x, fresh, rough));
	ROUGHNESS = rough;
	SPECULAR = 0.22;
}
