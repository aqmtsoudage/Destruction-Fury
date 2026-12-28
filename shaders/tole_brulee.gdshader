// Carcasses brûlées du Parking (ParkingZone._build_wrecks), au-delà de Low et hors téléphones : suie, rouille cloquée et
// coulures calculées au pixel, sur les larges teintes des sommets. Mêmes calculs que brul() dans docs/index.html.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert;
#include "res://shaders/inc/rendu.gdshaderinc"

varying vec3 pz;
varying vec3 pn;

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
	pz = VERTEX;
	pn = NORMAL;
}

void fragment() {
	vec2 u = abs(pn.y) > 0.6 ? pz.xz : vec2(pz.z + pz.x, pz.y);
	float a = vn2(u * 2.6), b = vn2(u * 8.3 + a * 2.0), g = vn2(mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * u * 37.0), d = vn2(vec2(u.x * 13.0, u.y * 1.4));
	float q = a * 0.5 + b * 0.5, r = smoothstep(0.46, 0.56, q);
	vec3 c = COLOR.rgb;
	float w = smoothstep(1.3, 2.4, c.r / max(c.b, 0.001));      // là où le sommet est roux, la rouille gagne
	c = mix(c * (0.45 + 1.1 * g), mix(vec3(0.05, 0.02, 0.011), vec3(0.155, 0.06, 0.023), g * 0.55 + b * 0.45), r * mix(0.3, 0.95, w));
	c *= 0.7 + 0.6 * d;
	c = mix(c, vec3(0.12, 0.11, 0.1), 0.6 * (1.0 - smoothstep(0.0, 0.018, abs(q - 0.47))) * g);      // peinture qui s'écaille au bord
	float h = b * 0.009 * r + g * 0.0014;
	vec3 n = normalize(NORMAL), sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float det = dot(sx, r1), fd = 1.0 - smoothstep(5.0, 24.0, length(VERTEX));
	NORMAL = normalize(abs(det) * n - sign(det) * (dFdx(h) * r1 + dFdy(h) * r2) * fd);
	ALBEDO = df_out(c);
	ROUGHNESS = 0.95;
}
