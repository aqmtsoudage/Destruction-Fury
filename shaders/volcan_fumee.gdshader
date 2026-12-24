// Le réveil du volcan : panache, écharpes de nuages, fumerolles et vapeurs (type 3 de tools/gen_volcan_decor.py, puffs()).
// Chaque bouffée est un carré face à la caméra ; volcan_puff.webp porte sa lumière reçue d'en haut (R), d'en bas (V), de
// la gauche (B) et sa densité. Tout le mouvement est calculé ici à partir de l'horloge. VERTEX : origine ; UV : coin ;
// UV2.x : taille ; CUSTOM0 : phase, hasard, durée, mode ; CUSTOM1 : valeurs du mode. Mêmes formules que le jeu web (SM, dans volcanDecor).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_mix, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/volcan.gdshaderinc"

uniform sampler2D puff : filter_linear_mipmap, repeat_disable;
uniform vec3 haze = vec3(0.4078, 0.3216, 0.3922);
global uniform vec4 df_sky;

varying vec2 v_uv;
varying vec4 v_top;      // couleur vue d'en haut, opacité
varying vec3 v_low;
varying vec3 v_side;

void vertex() {
	vec3 p = VERTEX;
	float hs = CUSTOM0.y, dur = CUSTOM0.z, sz = UV2.x, a = 0.0;
	int mode = int(CUSTOM0.w + 0.5);
	float u = fract(CUSTOM0.x + t / dur);
	vec2 st = vec2(1.0);
	float rot = (hs - 0.5) * 1.4 + (hs > 0.5 ? 1.0 : -1.0) * u * 0.7;
	vec3 top = vec3(0.40, 0.355, 0.47), low = vec3(0.0), side = vec3(0.34, 0.20, 0.20);
	if (mode == 0) {
		// Panache : monte, s'élargit et se couche dans le vent ; plus haut, plus dense et plus sombre avec le réveil.
		float up = 1.0 - exp(-u * 2.6);
		float H = mix(130.0, 400.0, ph.x);
		p.y += up * H * (0.86 + 0.28 * hs);
		float dr = pow(u, 1.45) * mix(280.0, 540.0, ph.x);
		p.xz += vec2(0.94, -0.34) * dr;
		sz *= mix(30.0, 132.0, pow(u, 0.75)) * (0.62 + 0.55 * ph.x);
		p.x += CUSTOM1.x * sz * 0.30 + sin(u * 9.0 + hs * 6.28) * sz * 0.06;
		p.z += CUSTOM1.y * sz * 0.4;
		a = smoothstep(0.0, 0.05, u) * (1.0 - smoothstep(0.52, 1.0, u)) * (0.30 + 0.62 * ph.x);
		top = mix(vec3(0.52, 0.46, 0.56), vec3(0.30, 0.255, 0.33), ph.x);
		float hot = exp(-up * H / mix(60.0, 150.0, ph.y));
		low = vec3(1.0, 0.36, 0.10) * hot * (0.55 * ph.w + 1.05 * ph.y * fl.w);
		vec3 zap = vec3(0.62, 0.66, 0.9);
		vec2 c = p.xy - crater.xy;
		top += zap * (fl.x * exp(-dot(c - vec2(24.0, 170.0), c - vec2(24.0, 170.0)) / 5200.0) + fl.y * exp(-dot(c - vec2(60.0, 225.0), c - vec2(60.0, 225.0)) / 5200.0)
			+ fl.z * exp(-dot(c - vec2(-6.0, 120.0), c - vec2(-6.0, 120.0)) / 5200.0));
	} else if (mode == 1) {
		// Écharpe de nuage accrochée au relief : dérive lente, aller et retour.
		p.x += CUSTOM1.z * sin(t * 0.021 + hs * 6.28);
		st = vec2(CUSTOM1.x, 0.52);
		rot = (hs - 0.5) * 0.25;
		a = CUSTOM1.y * (0.8 + 0.2 * sin(t * 0.05 + hs * 12.0));
		top = vec3(0.47, 0.40, 0.52);
		side = vec3(0.42, 0.24, 0.23);
		low = vec3(0.55, 0.20, 0.08) * ph.y * fl.w * 0.55;
	} else if (mode == 2) {
		// Fumerole : jet continu, renforcé par bouffées.
		float w = fract((t - u * dur) / CUSTOM1.z + CUSTOM1.w);
		float g = 0.35 + 0.65 * smoothstep(0.0, 0.08, w) * (1.0 - smoothstep(0.12, 0.34, w));
		p.y += CUSTOM1.x * (1.0 - exp(-u * 1.9)) * (0.6 + 0.6 * g);
		p.xz += vec2(0.94, -0.34) * u * u * 7.0;
		sz *= (0.55 + 2.6 * pow(u, 0.7)) * (0.7 + 0.5 * g);
		a = smoothstep(0.0, 0.06, u) * pow(1.0 - u, 1.4) * 0.5 * g;
		top = vec3(0.62, 0.57, 0.64);
		low = vec3(0.45, 0.17, 0.07) * 0.5;
	} else if (mode >= 20) {
		// Fumée légère au-dessus d'un effondrement : assez claire pour laisser voir les voitures.
		vec4 s = pit_s[mode - 20];
		p.y = s.z + 0.4 + u * CUSTOM1.x;
		p.xz += vec2(0.94, -0.34) * u * u * 3.0;
		sz *= 0.6 + 1.5 * u;
		a = CUSTOM1.y * sin(u * 3.1416) * smoothstep(1.0, 5.0, s.w);
		top = vec3(0.34, 0.28, 0.31);
		low = vec3(0.95, 0.36, 0.10) * (1.0 - 0.7 * u);
	} else if (mode >= 10) {
		// Poussière soulevée par la chute : un anneau bas qui s'étale, puis se dissipe.
		vec4 s = pit_s[mode - 10];
		u = clamp((s.w - CUSTOM0.x * 0.5) / dur, 0.0, 1.0);
		float e = 1.0 - exp(-u * 3.5);
		p.xz += CUSTOM1.xy * e * CUSTOM1.z;
		p.y += 0.5 + e * CUSTOM1.w;
		sz *= 0.5 + 1.3 * e;
		a = 0.42 * smoothstep(0.0, 0.06, u) * pow(1.0 - u, 1.5);
		sz *= step(0.001, a);
		top = vec3(0.50, 0.42, 0.42);
		low = vec3(0.70, 0.26, 0.08) * (1.0 - u);
	} else {
		// Vapeur au ras de la lave, éclairée par-dessous.
		p.x += CUSTOM1.z * (u - 0.5);
		p.y += u * 3.0;
		st = vec2(CUSTOM1.x, 0.6);
		rot = (hs - 0.5) * 0.4;
		a = CUSTOM1.y * sin(u * 3.1416);
		top = vec3(0.36, 0.28, 0.33);
		low = vec3(0.9, 0.34, 0.10) * 0.8;
	}
	vec4 vp = VIEW_MATRIX * vec4(p, 1.0);
	float d = -vp.z;
	a *= smoothstep(3.0, 12.0, d);
	float ha = clamp((d - 160.0) / 2900.0, 0.0, 0.75);
	v_top = vec4(mix(top, haze, ha), a);
	v_low = low * (1.0 - ha * 0.5);
	v_side = side * (1.0 - ha);
	float cs = cos(rot), sn = sin(rot);
	vec2 q = (UV * 2.0 - 1.0) * st * sz * 0.5;
	q = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs);
	vp.xy += q;
	POSITION = PROJECTION_MATRIX * vp;
	float cell = floor(hs * 7.99);
	v_uv = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + clamp(vec2(UV.x, 1.0 - UV.y), 0.01, 0.99)) * vec2(0.25, 0.5);
}

void fragment() {
	vec4 s = texture(puff, v_uv);
	vec3 c = v_top.rgb * (0.30 + 0.85 * s.r) + v_low * s.g + v_side * s.b * 0.55;
	ALBEDO = df_out(df_untonemap(min(c, vec3(0.97)), df_sky.w));
	ALPHA = s.a * v_top.a;
}
