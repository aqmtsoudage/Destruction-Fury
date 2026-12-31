// Pont et gouffre, High et xHigh sur ordinateur. Coordonnées monde AKD1.
shader_type spatial;
#include "res://shaders/inc/rendu.gdshaderinc"
uniform float fresh = 0.0;
varying vec3 bridge_p;

void vertex() {
	bridge_p = VERTEX;
}

vec3 bridge_surface(vec3 base, vec3 p, float part, float snowfall, out float rough) {
	float u = p.z + p.x;
	float v = p.y;
	float scale = max(length(dFdx(p)), length(dFdy(p)));
	float fine = 1.0 - smoothstep(0.012, 0.039, scale);
	float mottling = sin(u * 8.3 + sin(v * 17.0)) * sin(v * 13.0 - u * 3.7);
	rough = 0.85;
	if (part < 1.5 || part > 5.5) {
		if (part > 5.5) {
			v += (part < 6.5 ? 0.36 : -0.36) * p.z;
		} else if (part > 0.5) {
			v = u;
			u = p.y;
		}
		float warp = sin(u * 2.6 + v * 13.2) + 0.52 * sin(u * 7.2 - v * 8.2);
		float grain = v * 108.0 + 1.6 * warp;
		float split = smoothstep(0.72, 0.98, sin(grain) * sin(grain * 0.47));
		float wet = 1.0 - smoothstep(-0.4, 0.66, p.y + mottling * 0.16);
		base *= 1.02 + 0.17 * sin(v * 27.0 + warp) + fine * (0.16 * sin(grain) - 0.6 * split);
		base = mix(base, vec3(0.081, 0.1, 0.127), 0.19 + wet * 0.11);
		base *= 1.0 - 0.32 * wet;
		float frost = smoothstep(0.68, 1.12, mottling + snowfall * 0.24) * (1.0 - smoothstep(87.4, 87.6, p.x));
		base = mix(base, vec3(0.26, 0.38, 0.47), frost * 0.56);
		rough = 0.76 - 0.36 * wet - 0.12 * frost;
	} else if (part < 2.5) {
		base *= 0.89 + 0.19 * mottling + 0.17 * sin(v * 18.0 + u + mottling);
	} else if (part < 3.5) {
		base += vec3(0.059, 0.021, 0.007) * smoothstep(0.48, 0.9, mottling);
		rough = 0.43 + 0.13 * mottling;
	} else if (part < 4.5) {
		base = mix(base, vec3(0.24, 0.29, 0.37), snowfall * 0.51);
	} else {
		float vein = sin(u * 51.0 + v * 1.9 + mottling);
		base *= 0.96 + 0.14 * mottling + fine * 0.22 * vein;
		rough = 0.22;
	}
	return base;
}

void fragment() {
	float rough;
	ALBEDO = df_out(bridge_surface(COLOR.rgb, bridge_p, UV.x, fresh, rough));
	ROUGHNESS = rough;
	SPECULAR = 0.22;
}
