// Sable de Pacific Fury et du Dôme dès Standard, dès High sur téléphone : la surface du labo « Snow » de wobble-fx (dxu, licence MIT,
// docs/licences/wobble-fx.txt) avec des grains de quartz à la place des cristaux. Deux images calculées (tools/gen_sable.py),
// lues chacune à deux tailles : mottes (rouge et vert : pente changée de signe, bleu : hauteur) et grains (rouge et vert :
// pente de la face, bleu : ton). Low et téléphone en Standard gardent inc/sable.gdshaderinc. Même calcul dans docs/index.html (SATF).
// À inclure après sable.gdshaderinc (RL_R, rl_steps, rl_sh, macro_tex).
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform sampler2D mottes_tex : filter_linear_mipmap, repeat_enable;      // voir ground.gdshader : points noirs de l'anisotrope
uniform sampler2D grains_tex : filter_linear_mipmap, repeat_enable;
#else
uniform sampler2D mottes_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grains_tex : filter_linear_mipmap_anisotropic, repeat_enable;
#endif
uniform bool grains = false;                   // images ci-dessus chargées : le sol emploie sable_vif au lieu de sable

const float MOT = 0.52632;                     // 1 / 1,9 m : grand carreau des mottes
const float MOT_H = 0.44;                      // hauteur moyenne des mottes
const float GRA_T = 0.471;                     // ton moyen des grains

// Lecture au point u (mètres vers carreau : m) ; dérivées explicites seulement là où la parallaxe d'une ornière a déplacé le point.
vec3 sg_lu(sampler2D t, mat2 m, vec2 c, vec2 p, vec2 gx, vec2 gy, bool mv) {
	vec2 u = (m * p + c) * vec2(1.0, -1.0);
	vec3 r = texture(t, u).rgb;
	if (mv) {
		r = textureGrad(t, u, m * gx * vec2(1.0, -1.0), m * gy * vec2(1.0, -1.0)).rgb;
	}
	return r;
}
// Deux tirages par case, sans sinus.
vec2 sg_hs(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.103, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.xx + q.yz) * q.zy);
}
// Paroi d'ornière : jamais plus de 42° dans la lumière, son pied devenait noir. Dos du bourrelet (o = 1) : 16°, le soleil
// bas le laissait noir.
vec2 sg_pente(vec2 g, float o) {
	return g * min(1.0, mix(0.9, 0.28, o) / max(length(g), 0.001));
}
vec3 sg_mot(vec2 u, float l) { return textureLod(mottes_tex, vec2(u.x, -u.y), l).rgb; }

// Bord d'une ornière : jamais une ligne nette, les mottes le poussent et le creusent (décalage de lecture de la profondeur, m).
// lm : niveau de détail d'une lecture des mottes à un carreau par mètre.
vec2 sg_bord(vec2 p, float lm) {
	return (sg_mot(p * 0.52, lm - 0.94).xy - 0.5) * 0.3 + (sg_mot(p * 1.9, lm + 0.93).xy - 0.5) * 0.1;
}

// Vieilles empreintes : les mottes, dix fois plus grandes et adoucies par le vent. Rend la pente et la hauteur (écart à la moyenne).
vec3 sg_pas(vec2 p, float lm, float flou) {
	vec3 q = sg_mot(RL_R * p * 0.17 + 0.21, lm - 2.56 + flou);
	return vec3((q.xy - 0.5) * RL_R, q.z - MOT_H);
}

// v : regard vers le sol (m) ; k : force ; ro : sable cassé (0 lisse, 1 mottes) ; p suit le relief ; lm : voir sg_bord.
// deux : seconde couche de mottes (High et xHigh) ; en Standard la première, un peu plus forte, suffit.
// Rend la pente (x, z), la clarté (autour de 1) et l'ombre propre.
vec4 sable_vif(inout vec2 p, vec3 v, float k, float ro, vec2 gx, vec2 gy, bool mv, vec3 key, float lm, bool deux) {
	float dc = length(v), nr = 1.0 - smoothstep(9.0, 24.0, dc), fr = 1.0 - smoothstep(45.0, 130.0, dc), sh = 0.0;
	v /= dc;
	// Les mottes ont une épaisseur : deux pas vers l'œil.
	if (rl_steps > 0 && nr * ro > 0.02) {
		vec2 of = v.xz / max(-v.y, 0.24) * 0.045 * ro * nr * k;
		float h0 = sg_mot(p * MOT, lm - 0.93).b;
		h0 = sg_mot((p + of * (0.45 - h0)) * MOT, lm - 0.93).b;
		p += of * (0.45 - h0);
	}
	vec3 a = sg_lu(mottes_tex, mat2(MOT), vec2(0.0), p, gx, gy, mv);
	vec2 n = (a.xy - 0.5) * (0.25 + 1.4 * ro) * 2.0;
	float h = (a.b - MOT_H) * 0.75;
	if (deux) {
		vec3 b = sg_lu(mottes_tex, RL_R * 1.25, vec2(0.37), p, gx, gy, mv);
		n = ((a.xy - 0.5) * (0.2 + 1.15 * ro) + (b.xy - 0.5) * RL_R * (0.14 + 0.6 * ro)) * 2.0;
		h = (a.b - MOT_H) * 0.62 + (b.b - MOT_H) * 0.3;
	}
	n /= 1.0 + 1.5 * ro * length(n);
	// Ombre des mottes : une lecture vers la lumière.
	if (rl_sh > 0 && nr * ro > 0.05) {
		sh = smoothstep(0.06, 0.5, sg_mot((p + normalize(key.xz) * 0.05) * MOT, lm - 0.93).b - a.b) * ro * nr * k;
	}
	// Plus fins qu'un pixel, les grains se fondraient en nappe lisse ; le vrai sable reste grenu : chacun compte davantage.
	float lp = 0.5 * log2(length(gx) * length(gy)), kp = clamp(exp2(0.5 * lp + 5.5), 1.0, 2.6);
	vec3 g = vec3(0.5, 0.5, GRA_T), q = sg_lu(grains_tex, RL_R * 0.74, vec2(0.61), p, gx, gy, mv);
	q.xy = (q.xy - 0.5) * RL_R + 0.5;
	// Grain fin : au ras de la caméra seulement, plus loin son image est unie.
	if (lp < -6.0) {
		g = mix(textureLod(grains_tex, (p * 2.0 + 0.13) * vec2(1.0, -1.0), lm + 1.0).rgb, g, smoothstep(-7.0, -6.0, lp));
	}
	n += ((g.xy - 0.5) * 0.62 + (q.xy - 0.5) * (0.16 + 0.3 * ro)) * kp;
	float t = mix(g.b, q.b, 0.25 + 0.25 * ro) - GRA_T;
	return vec4(n * k * fr, 1.0 + (t * (0.8 + 0.35 * kp) + h * (0.12 + 0.6 * ro)) * k * fr, sh);
}

// Éclat de quartz (High et xHigh) : un grain brille quand une de ses faces renvoie le soleil vers l'œil. Un grain par case ; les
// cases grandissent avec le pixel, les éclats restent donc aussi serrés à l'écran de près et de loin. hv : demi-direction (monde).
// Rend la force de l'éclat (0 presque partout).
float sg_eclat(vec2 p, vec2 gx, vec2 gy, vec3 hv) {
	float fw = max(length(gx), length(gy)), sz = exp2(ceil(log2(max(fw * 6.0, 0.012)))), de = gx.x * gy.y - gx.y * gy.x;
	vec2 cl = floor(p / sz), q = p - (cl + 0.3 + 0.4 * sg_hs(cl)) * sz;
	float px = length(vec2(q.x * gy.y - q.y * gy.x, gx.x * q.y - gx.y * q.x)) / max(abs(de), 1e-9);
	if (px >= 1.6) {
		return 0.0;
	}
	float l = 0.0, lu = sg_hs(cl + 11.7).x;
	for (int i = 0; i < 4; i++) {
		vec2 r = sg_hs(cl + float(i) * 5.3 + 21.0);
		float an = 6.2832 * r.x, up = r.y * 2.0 - 1.0, si = sqrt(1.0 - up * up);
		l = max(l, dot(normalize(vec3(cos(an) * si, 1.35 + up, sin(an) * si)), hv));
	}
	return smoothstep(0.984, 1.0, l) * (0.1 + 0.45 * lu + 2.2 * pow(lu, 8.0)) * (1.0 - smoothstep(0.5, 1.6, px));
}

// Voile de sable soufflé au ras du sol (High et xHigh) : rubans qui serpentent sous le vent ; vu de biais, il s'épaissit.
// fin : seconde lecture (xHigh).
float sg_voile(vec2 w, vec2 vent, float vy, float t, bool fin) {
	vec2 q = vec2(dot(w, vent), dot(w, vec2(-vent.y, vent.x)));
	float bd = 0.4 * sin(q.x * 0.05 - t * 0.17 + 2.0 * sin(q.y * 0.021));
	vec2 m = texture(macro_tex, vec2((q.x - t * 4.0) * 0.0052, (q.y + bd * 7.0) * 0.047)).rg - 0.5;
	if (fin) {
		m.r = texture(macro_tex, vec2((q.x - t * 5.6) * 0.013, (q.y + bd * 6.0) * 0.13) + 0.4).r - 0.5;
	}
	float l = m.g + 0.6 * m.r;
	return smoothstep(0.05, 0.36, l) * min(1.0, 0.12 / (max(vy, 0.0) + 0.06)) * 0.42;
}

/*
wobble-fx (https://github.com/dxu/wobble-fx)

MIT License

Copyright (c) 2026 dxu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
