// Le réveil du volcan : lumières ajoutées à l'image (type 3, lights() de tools/gen_volcan_decor.py) : halos des lampes et
// de la lave, gerbes du cratère, braises, éclairs du panache, gyrophares. VERTEX : origine ; UV : coin ; UV2.x : taille ;
// CUSTOM0 : phase, hasard, durée, mode ; CUSTOM1 : couleur affichée, force. Mêmes formules que le jeu web (ADDM, dans volcanDecor).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"
#include "res://shaders/inc/volcan.gdshaderinc"

global uniform vec4 df_sky;

varying vec2 v_uv;
varying vec4 v_c;        // couleur x force, netteté du bord

void vertex() {
	vec3 p = VERTEX;
	float hs = CUSTOM0.y, dur = CUSTOM0.z, sz = UV2.x, k = CUSTOM1.w;
	int mode = int(CUSTOM0.w + 0.5);
	v_uv = UV * 2.0 - 1.0;
	vec2 ax = vec2(1.0, 0.0), st = vec2(1.0);
	float u = fract(CUSTOM0.x + t / dur);
	vec3 c = CUSTOM1.rgb;
	float soft = 5.0;
	if (mode == 1) {
		k *= ph.w * (0.72 + 0.28 * fl.w) * (0.85 + 0.15 * sin(t * 1.3 + CUSTOM0.x * 9.0));
		sz *= 0.75 + 0.5 * ph.w;
	} else if (mode == 2) {
		// Gerbe : tir balistique, étiré le long de sa vitesse, qui rougit en retombant.
		float s = u * dur, v0 = 4.9 * dur * 0.92, an = hs * 6.2832;
		float sp = (0.10 + 0.34 * fract(hs * 7.7)) * v0 * 0.62;
		vec3 v = vec3(cos(an) * sp, v0, sin(an) * sp);
		float big = max(0.0, fl.w - 1.0);                   // éruption en cours : gerbe plus haute, plus vive et plus grosse
		p += (v * s - vec3(0.0, 4.9 * s * s, 0.0)) * (1.0 + 3.0 * big);
		v.y -= 9.8 * s;
		vec3 vv = (VIEW_MATRIX * vec4(v, 0.0)).xyz;
		ax = normalize(vv.xy + vec2(0.0001));
		st = vec2(1.0 + length(vv.xy) * 0.07, 1.0);
		float burst = 0.45 + 0.55 * smoothstep(-0.2, 0.7, sin((t - s) * 0.83) + 0.6 * sin((t - s) * 2.1 + 1.0));
		k *= ph.y * (burst + 2.2 * big) * smoothstep(0.0, 0.05, u) * (1.0 - smoothstep(0.75, 1.0, u));
		c = mix(c + vec3(0.0, 0.25, 0.12), c * vec3(0.9, 0.55, 0.4), u);
		sz *= 1.5 + 1.6 * big;
		soft = 3.0;
	} else if (mode == 3) {
		p += vec3(0.94, 0.0, -0.34) * u * 3.0 + vec3(sin(u * 7.0 + hs * 6.28) * 0.7, u * (5.0 + 5.0 * hs), cos(u * 6.0 + hs * 9.0) * 0.7);
		k *= sin(u * 3.1416) * (0.35 + 0.65 * ph.x) * (0.6 + 0.4 * sin(t * 13.0 + hs * 40.0));
	} else if (mode == 4) {
		// Segment d'éclair, dans le plan de l'image ; dur porte sa longueur, hs son angle.
		k *= CUSTOM0.x < 0.5 ? fl.x : CUSTOM0.x < 1.5 ? fl.y : fl.z;
		ax = vec2(-cos(hs), sin(hs));                       // le volcan est vu du sud : l'est est à gauche
		st = vec2(dur / sz * 0.55, 1.0);
		soft = 2.4;
	} else if (mode >= 20) {
		// Halo au-dessus d'un effondrement : monte avec la lave.
		vec4 s = pit_s[mode - 20];
		p.y = s.z + 0.8;
		k *= s.x * (0.45 + 0.55 * smoothstep(0.5, 4.0, s.w)) * (0.86 + 0.14 * sin(t * 1.7 + hs * 9.0));
		sz *= s.x;
		soft = 3.2;
	} else if (mode >= 10) {
		// Lave projetée par un effondrement : grande gerbe à la chute, puis des jets espacés.
		vec4 s = pit_s[mode - 10];
		float q = s.w - 0.35 - CUSTOM0.x * 1.7, n = floor(q / dur), a = q - n * dur;
		float tf = (0.8 + 1.0 * fract(hs * 5.3 + n * 0.37)) * (n < 0.5 ? 1.0 : 0.62), an = (hs + n * 0.61) * 6.2832;
		vec3 v = vec3(cos(an) * (0.5 + 1.6 * fract(hs * 7.7)), 4.9 * tf, sin(an) * (0.5 + 1.6 * fract(hs * 7.7)));
		float on = step(0.0, q) * step(a, tf);
		p.y = s.z;
		p += v * a - vec3(0.0, 4.9 * a * a, 0.0);
		v.y -= 9.8 * a;
		vec3 vv = (VIEW_MATRIX * vec4(v, 0.0)).xyz;
		ax = normalize(vv.xy + vec2(0.0001));
		st = vec2(1.0 + length(vv.xy) * 0.10, 1.0);
		k *= on * (1.0 - 0.6 * smoothstep(0.6, 1.0, a / tf));
		c = mix(c + vec3(0.0, 0.25, 0.12), c * vec3(0.95, 0.7, 0.5), a / tf);
		sz *= on;
		soft = 3.0;
	} else if (mode == 5) {
		k *= 0.2 + 0.8 * pow(max(0.0, sin(t * 0.5 * 6.2832)), 3.0);
	}
	vec4 vp = VIEW_MATRIX * vec4(p, 1.0);
	float d = -vp.z;
	if (mode >= 10) {
		k *= smoothstep(0.6, 3.0, d);
	} else if (mode == 0 || mode == 5) {
		sz = max(sz, d * 0.004);
		k *= smoothstep(0.6, 3.0, d);
	} else if (mode != 1) {
		sz = max(sz, d * 0.0011);
	}
	vec2 q = v_uv * st * sz;
	vp.xy += ax * q.x + vec2(-ax.y, ax.x) * q.y;
	POSITION = PROJECTION_MATRIX * vp;
	v_c = vec4(c * k, soft);
}

void fragment() {
	float d = dot(v_uv, v_uv);
	float a = exp(-d * v_c.w) * (1.0 - smoothstep(0.7, 1.0, d));
	ALBEDO = df_out(ak_ajout(min(v_c.rgb * a, vec3(0.95)), df_sky.w));
}
