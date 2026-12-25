// La grande vague du tsunami de Pacific Fury (scripts/arena/cote_vague.gd) : un mur d'eau de 14 m, dessiné par un ruban
// qui avance avec le front. Cinq profils en travers (houle, face dressée, lèvre qui s'enroule, lèvre qui retombe,
// rouleau d'écume) sont fondus selon l'avancée ; chaque tronçon déferle à son heure. Eau sombre au pied, translucide
// sous la crête quand le soleil passe derrière, filets d'écume aspirés sur la face, bouillons éclairés dans le rouleau.
// Low (lq) : moins d'octaves de bruit. Même calcul que vague() (docs/index.html).
shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_disabled, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"

#include "res://shaders/inc/cote_vague.gdshaderinc"

varying vec3 v_w;
varying vec3 v_n;                      // normale du profil
varying vec3 v_t;                      // tangente, de l'arrière vers le pied
varying vec4 v_p;                      // rang dans le profil (0 à 1), hauteur relative, stade, hauteur de la crête (m)
varying float v_k;                     // efface les bouts du ruban
varying float v_arc;                   // longueur le long du profil (m)

// Bruit et sa pente (x : valeur, yz : pente), calculés ensemble : une lecture au lieu de trois.
vec3 vng(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), d = 30.0 * f * f * (f * (f - 2.0) + 1.0);
	float a = hs2(i), b = hs2(i + vec2(1.0, 0.0)) - a, c = hs2(i + vec2(0.0, 1.0)) - a, e = hs2(i + vec2(1.0, 1.0)) - a - b - c;
	return vec3(a + b * w.x + c * w.y + e * w.x * w.y, d * (vec2(b, c) + e * w.yx));
}
// Le même en octaves ; la pente des plus fines est adoucie.
vec3 fbg(vec2 p) {
	vec3 s = vng(p) * 0.54;
	mat2 m = TURN * 2.03;
	p = TURN * p * 2.03 + 17.3;
	vec3 n = vng(p);
	s += 0.27 * vec3(n.x, n.yz * m);
	if (lq) {
		return s * 1.235;
	}
	p = TURN * p * 2.01 + 5.1;
	m = TURN * m * 2.01;
	n = vng(p);
	s += 0.135 * vec3(n.x, n.yz * m * 0.6);
	p = TURN * p * 2.02 + 9.7;
	return s + vec3(vn2(p) * 0.055, 0.0, 0.0);
}

// Bouillon d'écume : bosses rondes qui se fondent les unes dans les autres. xy : pente, z : hauteur (0 à 1).
vec3 puff(vec2 p, float t) {
	vec2 i = floor(p - 0.5), f = p - i;
	vec2 r0 = vec2(0.0);
	float s = 0.0;
	for (int y = 0; y <= 1; y++) {
		for (int x = 0; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			float h = hs2(i + g);
			vec2 r = f - g - 0.5 - 0.36 * sin(t + 6.2831 * vec2(h, fract(h * 57.31)));
			float w = max(1.0 - 2.44 * dot(r, r), 0.0);      // nul à 0,64 m : quatre cases suffisent
			w *= w * w;
			s += w;
			r0 += r * w;
		}
	}
	s += 0.06;                                                 // creux arrondis
	return vec3(r0 / s, 1.0 + log(s) * 0.17);
}

void vertex() {
	float x = VERTEX.x;
	vec4 c = column(x);
	float zf = shore_z(x) + c.x;
	float sl = clamp((shore_z(x + 2.0) + column(x + 2.0).x - shore_z(x - 2.0) - column(x - 2.0).x) * 0.25, -1.5, 1.5);
	vec3 fw = normalize(vec3(-sl, 0.0, 1.0));
	float h = crest_h(x, c.y);
	float dh = (crest_h(x + 1.5, c.y) - crest_h(x - 1.5, c.y)) / 3.0;
	float st = stage_at(x);
	vec4 w = clamp(vec4(1.0 - st, 1.0 - abs(st - 1.0), 1.0 - abs(st - 2.0), 1.0 - abs(st - 3.0)), 0.0, 1.0);
	float w4 = clamp(st - 3.0, 0.0, 1.0);
	vec2 p = CUSTOM0.xy * w.x + CUSTOM0.zw * w.y + CUSTOM1.xy * w.z + CUSTOM1.zw * w.w + UV * w4;
	vec2 t = CUSTOM2.xy * w.x + CUSTOM2.zw * w.y + CUSTOM3.xy * w.z + CUSTOM3.zw * w.w + UV2 * w4;
	float u = VERTEX.y;
	v_arc = VERTEX.z * h;
	vec3 T = normalize(fw * t.x + vec3(0.0, t.y, 0.0));
	vec3 A = normalize(vec3(1.0, dh * p.y, sl));
	vec3 N = normalize(cross(T, A));
	float base = mix(c.w, c.z, smoothstep(-2.4, -0.3, p.x));
	vec3 q = vec3(x, base, zf) + fw * p.x * h + vec3(0.0, p.y * h, 0.0);
	// Rouleau : gros bouillons qui tombent de la crête.
	float roll = smoothstep(2.7, 3.7, st) * smoothstep(0.08, 0.3, u) * smoothstep(0.0, 0.25, p.y);
	float lump = vn2(vec2(x * 0.42, v_arc * 0.5 - TIME * 3.2)) + 0.5 * vn2(vec2(x * 0.95 + 3.0, v_arc * 1.1 - TIME * 4.6));
	q += N * (lump - 0.72) * roll * min(0.30 * h, 1.5);
	// Lèvre déchiquetée : des langues d'eau partent en avant.
	float lip = smoothstep(1.3, 2.2, st) * (1.0 - smoothstep(3.0, 3.6, st)) * smoothstep(0.42, 0.56, u) * (1.0 - smoothstep(0.58, 0.68, u));
	q += (fw * 0.9 - vec3(0.0, 0.5, 0.0)) * (vn2(vec2(x * 0.55, TIME * 0.9)) - 0.4) * lip * 0.16 * h;
	// Pied : la nappe avance par langues.
	q += fw * (vn2(vec2(x * 0.30, TIME * 1.1)) + 0.5 * vn2(vec2(x * 0.85, TIME * 1.7)) - 0.75) * 1.9 * smoothstep(0.84, 1.0, u) * min(h * 0.2, 1.0);
	q.y = mix(-6.0, q.y, step(0.02, c.y));
	v_k = smoothstep(0.04, 0.16, c.y);
	VERTEX = q;
	v_w = q;
	v_n = N;
	v_t = T;
	v_p = vec4(u, p.y, st, h);
}

void fragment() {
	vec3 v = normalize(v_w - CAMERA_POSITION_WORLD);
	float dc = length(v_w - CAMERA_POSITION_WORLD);
	float u = v_p.x, y = clamp(v_p.y, 0.0, 1.0), st = v_p.z, h = v_p.w;
	float t = TIME;
	float back = pow(clamp(dot(v, sun_dir) * 0.5 + 0.5, 0.0, 1.0), 2.0);       // soleil derrière la vague
	vec2 g = vec2(v_w.x, v_arc);
	float fp = max(length(dFdx(g)), length(dFdy(g)));                        // un pixel sur la vague (m)
	vec3 N = normalize(v_n);
	vec3 T = normalize(v_t);
	vec3 A = normalize(cross(N, T));
	float face = smoothstep(0.50, 0.66, u);                    // du sommet de la lèvre au pied
	float roll = smoothstep(2.5, 3.5, st);                     // rouleau d'écume
	if (!FRONT_FACING) {
		// Dans la vague et sous la lèvre : eau sombre, puis brassée et blanchie quand elle a déferlé.
		float s1 = vn2(vec2(g.x * 0.5 + vn2(g * 0.6) * 1.5, g.y * 0.25 + t * 0.75)) * 0.65 + vn2(vec2(g.x * 1.4 + 4.0, g.y * 0.7 + t * 1.4)) * 0.35;
		ALBEDO = df_out(mix(vec3(0.012, 0.115, 0.125), vec3(0.40, 0.56, 0.56), smoothstep(1.7, 2.9, st) * smoothstep(0.2, 0.75, s1) * 0.8) * light);
		ALPHA = 0.94 * smoothstep(0.0, 0.16, u) * vg.w * v_k;
	} else {
		// ---- eau : stries aspirées vers la crête, clapot fin
		vec2 gs = vec2(g.x * 0.62 + (vn2(g * vec2(0.21, 0.13)) - 0.5) * 2.2, g.y * 0.17 + t * 0.75);
		vec3 f0 = fbg(gs);
		float s0 = f0.x;
		vec2 sl = f0.yz * 0.22;
		float k1 = 1.0 - smoothstep(0.15, 0.5, fp * 1.9);
		if (!lq && k1 > 0.0) {
			vec3 f1 = fbg(vec2(g.x * 1.9 + s0 * 3.0, g.y * 0.55 + t * 1.5));
			sl += f1.yz * 0.15 * k1;
			s0 = mix(s0, f1.x, 0.28 * k1);
		}
		vec3 n = normalize(N - (A * sl.x * 2.1 + T * sl.y * 1.1) * (1.0 - 0.6 * smoothstep(60.0, 260.0, dc)));
		float thin = smoothstep(0.34, 1.0, y) * smoothstep(0.30, 0.50, u);
		vec3 body = mix(vec3(0.004, 0.050, 0.070), vec3(0.010, 0.155, 0.180), smoothstep(0.02, 0.6, y + (s0 - 0.5) * 0.6));
		const vec3 GLOW = vec3(0.075, 0.47, 0.37);
		body = mix(body, GLOW, thin * (0.22 + 0.50 * back) * clamp(0.35 + 1.5 * (s0 - 0.18), 0.0, 1.4));
		body += GLOW * sun_col * back * thin * thin * 0.45 * (0.6 + 0.8 * s0);
		// Sur la plage, le pied arrache le sable.
		float sand = vg.z * (1.0 - smoothstep(0.0, 0.62, y + (s0 - 0.5) * 0.7));
		body = mix(body, vec3(0.088, 0.088, 0.056), sand * 0.72);
		vec3 colr = body * light;
		vec3 rd = reflect(v, n);
		rd.y = max(rd.y, 0.02);
		rd = normalize(rd);
		float fres = min(0.025 + 0.975 * pow(1.0 - clamp(abs(dot(v, n)), 0.0, 1.0), 5.0), 0.55);
		// Sous la lèvre, la face ne voit plus le ciel.
		float tube = smoothstep(1.0, 1.9, st) * (1.0 - roll) * smoothstep(0.58, 0.68, u);
		colr = mix(colr, df_sky_linear(rd, df_sky.w), fres * (1.0 - 0.35 * face) * (1.0 - 0.85 * tube));
		colr += sun_col * pow(max(dot(rd, sun_dir), 0.0), 60.0) * 0.8 * (1.0 - face);
		// Creux du rouleau, sous la lèvre : dans l'ombre.
		colr *= 1.0 - 0.45 * tube * smoothstep(0.35, 0.8, y);
		// ---- écume : filets sur la face, frange de la crête, traîne derrière elle, pied qui bouillonne
		float dens = smoothstep(0.34, 0.72, vn2(vec2(g.x * 0.10, g.y * 0.09 + t * 0.25)) + 0.25 * (1.0 - y)) * face;
		float web = 0.0;
		if (dens > 0.0) {
			vec2 gw = g + (vec2(vn2(g * 0.8), vn2(g * 0.8 + 9.0)) - 0.5) * 0.9;
			float lw = 0.035 + fp * 0.5;
			web = 1.0 - smoothstep(0.0, lw + 0.05, abs(fbm(vec2(gw.x * 0.42 + 7.0, gw.y * 0.21 + t * 0.85)) - 0.5));
			web += 0.55 * (1.0 - smoothstep(0.0, lw + 0.03, abs(fbm(vec2(gw.x * 1.05 + 21.0, gw.y * 0.46 + t * 1.2)) - 0.5)));
		}
		float brk = smoothstep(0.7, 1.7, st);
		float rag = fbm(vec2(g.x * 0.85, g.y * 0.55 - t * 1.6));
		float lipf = smoothstep(0.36, 0.52, u + (rag - 0.5) * 0.20) * (1.0 - smoothstep(0.56, 0.72, u - (rag - 0.5) * 0.36));
		float trail = smoothstep(0.10, 0.44, u) * (1.0 - smoothstep(0.44, 0.52, u)) * smoothstep(0.72 - 0.38 * brk, 0.90, rag + 0.32 * u);
		float toe = smoothstep(0.90 - 0.07 * brk, 0.97, u + (rag - 0.5) * 0.30);
		float foam = clamp(web * dens * (0.13 + 0.42 * brk) + lipf * brk + trail * (0.25 + 0.75 * brk) + toe * (0.30 + 0.70 * brk), 0.0, 1.0);
		foam = max(foam, roll * smoothstep(0.02, 0.2, u) * smoothstep(0.18, 0.46, rag + 0.55 * smoothstep(0.1, 0.45, u)));
		// La frange de la lèvre se déchire.
		float tip = smoothstep(0.52, 0.575, u) * (1.0 - smoothstep(0.575, 0.63, u)) * smoothstep(1.4, 2.1, st) * (1.0 - smoothstep(2.4, 3.0, st));
		float bh = 1.0;
		if (foam + tip > 0.0) {
			// ---- bouillons d'écume : bosses rondes de trois tailles, creux ombrés, jamais un aplat blanc. Sur la lèvre qui
			// tombe, elles s'étirent en filets. Chaque taille s'efface avant de passer sous le pixel.
			float fall = smoothstep(1.2, 2.0, st) * (1.0 - roll) * smoothstep(0.28, 0.42, u) * (1.0 - smoothstep(0.60, 0.74, u));
			vec2 gb = vec2(g.x, g.y * mix(1.0, 0.42, fall) - t * mix(3.4, 2.2, fall)) + (vec2(vn2(g * 0.45 + 3.0), vn2(g * 0.45 + 11.0)) - 0.5) * 1.5;
			vec3 b1 = puff(gb * 0.55, t * 0.9);
			float w2 = 1.0 - smoothstep(0.25, 0.7, fp * 1.6);
			vec2 bn = b1.xy * 1.5;
			bh = b1.z;
			if (w2 > 0.0) {
				vec3 b2 = puff(gb * 1.6 + 5.0 + b1.xy * 0.6, t * 1.4);
				bn += b2.xy * 1.35 * w2;
				bh += (b2.z - 0.62) * 0.75 * w2;
				float w3 = lq ? 0.0 : 1.0 - smoothstep(0.25, 0.7, fp * 4.6);
				if (w3 > 0.0) {
					vec3 b3 = puff(gb * 4.6 + 9.0 + b2.xy * 0.8, t * 2.0);
					bn += b3.xy * 1.1 * w3;
					bh += (b3.z - 0.62) * 0.55 * w3;
					float w4 = 1.0 - smoothstep(0.25, 0.7, fp * 17.0);
					bh += (vn2(gb * 17.0) - 0.5) * 0.30 * w4;
				}
			}
			vec3 nf = normalize(N + (A * bn.x + T * bn.y) * 0.75);
			float ao = smoothstep(0.30, 1.05, bh) * mix(0.62, 1.0, smoothstep(0.0, 0.55, y));
			float dif = clamp(dot(nf, sun_dir) * 0.70 + 0.30, 0.0, 1.0);
			vec3 fc = mix(vec3(0.16, 0.33, 0.37), vec3(0.96, 0.99, 0.99), ao) * (light * (0.50 + 0.36 * clamp(nf.y, 0.0, 1.0)) + sun_col * dif * 0.46);
			// Lumière qui traverse l'écume de la crête à contre-jour.
			fc += sun_col * back * smoothstep(0.55, 1.0, y) * ao * 0.18;
			fc = mix(fc, fc * vec3(0.84, 0.76, 0.62), sand * 0.8);
			// L'écume se déchire bosse par bosse ; mince, elle laisse voir l'eau.
			foam = smoothstep(0.0, 0.85, foam * 1.58 - (1.0 - clamp(bh * 0.84, 0.0, 1.0)) * 0.75);
			colr = mix(colr, fc, foam);
		}
		ALBEDO = df_out(colr);
		// L'arrière se fond dans la nappe.
		float al = smoothstep(0.0, 0.16, u) * vg.w * v_k;
		if (al < 0.01 || (tip > 0.0 && bh * 0.5 + rag * 0.5 < tip * 0.60)) {
			discard;
		}
		ALPHA = al;
	}
}
