// Banque de roches (guides/roches.md ; scripts/arena/roches.gd) : même calcul que rocMat dans docs/index.html.
// Deux images par famille, lues sans conversion : couleur et rugosité ; normale dans le repère du modèle et occlusion fine.
// Couleur du sommet = données : rouge occlusion, vert dépôt sur les replats, bleu humidité et terre au pied.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D tex_c : filter_linear_mipmap, repeat_disable;
uniform sampler2D tex_n : filter_linear_mipmap, repeat_disable;
uniform sampler2D tex_g : filter_linear_mipmap, repeat_enable;      // grain de près (High et xHigh)
uniform bool grain = false;
uniform vec3 teinte = vec3(1.0);
uniform vec3 depot = vec3(0.5, 0.38, 0.24);    // linéaire : sable, neige ou mousse
uniform float dq = 0.0;                        // dépôt sur les replats, 0 à 1
uniform float pied = 0.0;                      // même dépôt au ras du sol, 0 à 1
uniform float hum = 0.0;                       // pied mouillé, 0 à 1

varying float v_o;                             // ondulation du dépôt au pied
varying vec2 v_g;                              // place dans le grain : COLOR.a * 32 répétitions par atlas
varying mat3 v_m;

void vertex() {
	mat3 m = mat3(MODEL_MATRIX);
	float s = length(m[0]);
	v_m = mat3(m[0] / s, m[1] / length(m[1]), m[2] / length(m[2]));
	vec3 p = VERTEX * s;
	v_o = 0.09 * sin(p.x * 1.7 + p.z * 2.3) + 0.07 * sin(p.x * 4.1 - p.z * 3.3) - 0.06;
	v_g = UV * COLOR.a * 32.0 * s;
}

void fragment() {
	vec4 c = texture(tex_c, UV), t = texture(tex_n, UV);
	vec3 n = normalize(t.xyz * 2.0 - 1.0), b = c.rgb * (c.rgb * (c.rgb * 0.3053 + 0.6822) + 0.0125) * teinte;
	float g = 0.0;
	if (grain) {
		float k = 1.0 - smoothstep(5.0, 18.0, length(VERTEX));
		vec3 a = (texture(tex_g, v_g).rgb - 0.5) * k, q = cross(n, vec3(0.36, 0.48, 0.8));
		g = a.b;
		n = normalize(n + (q * a.r + cross(n, q) * a.g) * 0.85);
		b *= 1.0 + g * 0.8;
	}
	vec3 wn = normalize(v_m * n);
	float o = COLOR.r * t.a;
	b *= 1.0 - hum * 0.5 * smoothstep(0.15, 0.7, COLOR.b);
	float d = max(smoothstep(0.0, 0.3, wn.y * 0.75 + COLOR.g * 0.5 + g * 0.5 + (t.a - 0.6) * 0.12 - 1.42 + dq * 1.15) * step(0.001, dq),
			smoothstep(0.66, 1.0, COLOR.b + g * 0.8 + (1.0 - t.a) * 0.3 + wn.y * 0.3 + v_o) * pied);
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
