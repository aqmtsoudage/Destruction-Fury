// Banque de roches (guides/roches.md ; scripts/arena/roches.gd) : même calcul que rocMat dans docs/index.html.
// Deux images par famille, lues sans conversion : couleur et rugosité ; normale dans le repère du modèle et occlusion fine.
// Couleur du sommet = données : rouge occlusion, vert dépôt sur les replats, bleu humidité et terre au pied.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D tex_c : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_n : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_g : filter_linear_mipmap, repeat_enable;      // grain de près (High et xHigh)
uniform bool grain = false;
uniform vec3 teinte = vec3(1.0);
uniform vec3 depot = vec3(0.5, 0.38, 0.24);    // linéaire : sable, neige ou mousse
uniform float dq = 0.0;                        // dépôt sur les replats, 0 à 1
uniform float pied = 0.0;                      // même dépôt au ras du sol, 0 à 1
uniform float hum = 0.0;                       // pied mouillé, 0 à 1

varying vec3 v_p;
varying mat3 v_m;

void vertex() {
	mat3 m = mat3(MODEL_MATRIX);
	float s = length(m[0]);
	v_m = mat3(m[0] / s, m[1] / length(m[1]), m[2] / length(m[2]));
	v_p = VERTEX * s;
}

void fragment() {
	vec4 c = texture(tex_c, UV), t = texture(tex_n, UV);
	vec3 n = normalize(t.xyz * 2.0 - 1.0), b = pow(c.rgb, vec3(2.2)) * teinte;
	float g = 0.0;
	if (grain) {
		float k = 1.0 - smoothstep(5.0, 18.0, length(VERTEX));
		vec3 w = pow(abs(n), vec3(4.0)), p = v_p / 1.3;
		w /= w.x + w.y + w.z;
		vec3 x = texture(tex_g, p.zy).rgb - 0.5, y = texture(tex_g, p.xz + 0.37).rgb - 0.5, z = texture(tex_g, p.xy + 0.71).rgb - 0.5;
		g = (x.b * w.x + y.b * w.y + z.b * w.z) * k;
		n = normalize(n - (vec3(0.0, x.g, x.r) * w.x + vec3(y.r, 0.0, y.g) * w.y + vec3(z.r, z.g, 0.0) * w.z) * 0.85 * k);
		b *= 1.0 + g * 0.8;
	}
	vec3 wn = normalize(v_m * n);
	float o = COLOR.r * t.a;
	b *= 1.0 - hum * 0.5 * smoothstep(0.15, 0.7, COLOR.b);
	float d = max(smoothstep(0.0, 0.3, wn.y * 0.75 + COLOR.g * 0.5 + g * 0.5 + (t.a - 0.6) * 0.12 - 1.42 + dq * 1.15) * step(0.001, dq),
			smoothstep(0.66, 1.0, COLOR.b + g * 0.8 + (1.0 - t.a) * 0.3 + wn.y * 0.3 + 0.09 * sin(v_p.x * 1.7 + v_p.z * 2.3) + 0.07 * sin(v_p.x * 4.1 - v_p.z * 3.3) - 0.06) * pied);
	b = mix(b, depot * (1.0 + g * 0.25), d);
	wn = normalize(mix(wn, normalize(wn + vec3(0.0, 1.2, 0.0)), d * 0.6));
	o = mix(o, max(o, 0.8 * COLOR.r + 0.2), d);
	ALBEDO = df_out(b);
	ROUGHNESS = mix(c.a, 0.95, d);
	SPECULAR = 0.3;
	AO = o;
	AO_LIGHT_AFFECT = 0.3;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
}
