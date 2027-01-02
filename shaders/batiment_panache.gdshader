// Panaches de la banque d'usine : vapeur d'une tour de refroidissement, fumée d'une cheminée (guides/industrie.md, Batiments.Copies._panache).
// Un seul maillage instancié : chaque bouffée est un carré face à la caméra, éclairé comme une boule ; tout le mouvement est calculé ici.
// INSTANCE_CUSTOM : rang par âge (la plus vieille dessinée d'abord : elle ne passe jamais devant les neuves), hasard et échelle de la copie ; MODEL_MATRIX : centre de la bouche.
// Mêmes formules que batFum dans docs/index.html ; images de bouffées : volcan_puff.webp (tools/gen_volcan_decor.py).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D bouffees : filter_linear_mipmap, repeat_disable;
uniform vec3 couleur = vec3(0.9);
uniform vec4 forme;         // rayon au départ, rayon en haut, montée, dérive (m)
uniform vec4 allure;        // durée (s), opacité, vent x, vent z
uniform float nombre = 30.0; // bouffées par copie
uniform float temps = -1.0; // essais : horloge arrêtée
varying vec2 v_uv;
varying vec2 v_q;
varying float v_a;

void vertex() {
	float rang = floor(INSTANCE_CUSTOM.x + 0.5), t = (temps < 0.0 ? TIME : temps) / allure.x * nombre + INSTANCE_CUSTOM.y * 7.0;
	float hs = fract(sin((mod(rang - floor(t), 64.0) + INSTANCE_CUSTOM.y * 91.0) * 12.9898) * 43758.5453), k = INSTANCE_CUSTOM.z, an = hs * 43.98;
	float u = (rang + fract(t)) / nombre;
	vec3 p = MODEL_MATRIX[3].xyz;
	float r = mix(forme.x, forme.y, pow(u, 0.8)) * (0.8 + 0.4 * hs);
	p.y += k * forme.z * (1.0 - exp(-u * 0.9)) / 0.5934 * (0.92 + 0.16 * hs);
	p.xz += k * (allure.zw * forme.w * pow(u, 1.25) + vec2(cos(an), sin(an)) * sqrt(fract(hs * 57.31)) * r * 0.9);
	r *= k;
	vec4 vp = VIEW_MATRIX * vec4(p, 1.0);
	v_a = allure.y * smoothstep(0.0, 0.07, u) * (1.0 - smoothstep(0.2, 1.0, u)) * smoothstep(0.4 * r, 1.6 * r, -vp.z);
	v_q = UV * 2.0 - 1.0;
	float rot = (hs - 0.5) * 5.0 + (hs > 0.5 ? 0.8 : -0.8) * u, cs = cos(rot), sn = sin(rot), cell = floor(fract(hs * 7.31) * 7.99);
	vec2 e = vec2(v_q.x * cs - v_q.y * sn, v_q.x * sn + v_q.y * cs) * 0.69;
	v_uv = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + clamp(vec2(0.5 + 0.5 * e.x, 0.5 - 0.5 * e.y), 0.01, 0.99)) * vec2(0.25, 0.5);
	vp.xy += v_q * r * 1.35;
	VERTEX = (inverse(VIEW_MATRIX * MODEL_MATRIX) * vp).xyz;
}

void fragment() {
	vec4 s = texture(bouffees, v_uv);
	float d = dot(v_q, v_q);
	NORMAL = normalize(vec3(v_q * 1.1 + (s.r - 0.5) * 0.9, 0.15 + sqrt(max(1.0 - d, 0.05))) + (VIEW_MATRIX * vec4(0.0, 0.5, 0.0, 0.0)).xyz);
	ALBEDO = df_out(couleur * (0.6 + 0.6 * s.r));
	ROUGHNESS = 1.0;
	ALPHA = s.a * v_a * (1.0 - smoothstep(0.6, 1.0, d));
}
