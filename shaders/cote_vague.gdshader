// La grande vague du tsunami de Pacific Fury (scripts/arena/cote_vague.gd) : un mur d'eau de 14 m, dessiné par un ruban
// qui avance avec le front. Son profil vient d'une table lue à l'heure de chaque colonne : la face se dresse, la lèvre
// part de la crête, tombe en nappe qui se déchire en filets, rejaillit, puis le bourrelet d'écume court sur la plage. Eau
// sombre au pied, translucide sous la crête quand le soleil passe derrière, bouillons éclairés dans l'écume.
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
varying vec4 v_p;                      // rang du profil, hauteur relative, heure (s), hauteur de la crête (m)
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

// Point de la vague à l'abscisse x, au rang r ; fw : sens de l'avancée.
vec3 place(float x, float r, vec3 fw) {
	vec4 c = column(x);
	vec2 p = prof_at(r, wave_t(x)).xy;
	float h = crest_h(x, c.y);
	return vec3(x, mix(c.w, c.z, smoothstep(-2.4, -0.3, p.x)) + p.y * h, shore_z(x) + c.x) + fw * p.x * h;
}

void vertex() {
	float x = VERTEX.x, r = VERTEX.y;
	vec4 c = column(x);
	float sl = clamp((shore_z(x + 2.0) + column(x + 2.0).x - shore_z(x - 2.0) - column(x - 2.0).x) * 0.25, -1.5, 1.5);
	vec3 fw = normalize(vec3(-sl, 0.0, 1.0));
	float h = crest_h(x, c.y);
	float k = wave_t(x);
	vec4 p = prof_at(r, k);
	v_arc = VERTEX.z * max(vg.x, 1.0) * 0.92;      // sans la hauteur locale : les dessins ne se couchent pas là où la crête descend
	vec3 q = place(x, r, fw);
	vec3 T = normalize(fw * p.z + vec3(0.0, p.w, 0.0));
	vec3 A = normalize(place(x + 1.5, r, fw) - place(x - 1.5, r, fw));
	vec3 N = normalize(cross(T, A));
	float w = smoothstep(13.0, 18.0, r) * (1.0 - smoothstep(28.0, 32.0, r));      // la lèvre et ce qu'elle devient
	float fall = smoothstep(0.2, 1.2, k) * (1.0 - smoothstep(2.3, 2.8, k));
	float roll = smoothstep(2.3, 3.4, k);
	// Nappe qui tombe : plis étirés dans le sens de la chute, bout déchiqueté en langues.
	vec2 d = prof_at(26.0, k).zw;
	float n1 = vn2(vec2(x * 0.30 + 3.0, v_arc * 0.10 + 7.0)), n2 = vn2(vec2(x * 0.30 + 9.0, 5.0)) + vn2(vec2(x * 0.13, TIME * 0.4 + 9.0)) - 1.0;
	q += (N * (n1 - 0.5) * 0.045 * (1.0 - smoothstep(25.0, 28.0, r)) * w
		+ (fw * d.x + vec3(0.0, d.y, 0.0)) * n2 * 0.14 * smoothstep(20.0, 28.0, r) * (1.0 - smoothstep(28.0, 34.0, r))) * fall * h;
	// Bourrelet : gros bouillons qui roulent vers l'avant.
	float lump = vn2(vec2(x * 0.13 + 5.0, v_arc * 0.16 - TIME * 0.9)) + 0.42 * vn2(vec2(x * 0.38, v_arc * 0.42 - TIME * 2.2)) - 0.71;
	q += N * lump * roll * smoothstep(8.0, 16.0, r) * (1.0 - smoothstep(27.0, 28.0, r)) * min(0.24 * h, 2.4);
	// Pied : la nappe avance par langues.
	float toe = max(smoothstep(43.0, 48.0, r), roll * w * smoothstep(23.0, 28.0, r));
	q += fw * (vn2(vec2(x * 0.30, TIME * 1.1)) + 0.5 * vn2(vec2(x * 0.85, TIME * 1.7)) - 0.75) * 1.9 * toe * min(h * 0.2, 1.0);
	q.y = mix(-6.0, q.y, step(0.02, c.y));
	v_k = smoothstep(0.04, 0.16, c.y);
	VERTEX = q;
	v_w = q;
	v_n = N;
	v_t = T;
	v_p = vec4(r, p.y, k, h);
}

void fragment() {
	vec3 v = normalize(v_w - CAMERA_POSITION_WORLD);
	float dc = length(v_w - CAMERA_POSITION_WORLD);
	float r = v_p.x, y = clamp(v_p.y, 0.0, 1.0), k = v_p.z, h = v_p.w;
	float t = TIME;
	float back = pow(clamp(dot(v, sun_dir) * 0.5 + 0.5, 0.0, 1.0), 2.0);       // soleil derrière la vague
	vec2 g = vec2(v_w.x, v_arc);
	float fp = max(length(dFdx(g)), length(dFdy(g)));                        // un pixel sur la vague (m)
	vec3 N = normalize(v_n);
	vec3 T = normalize(v_t);
	vec3 A = normalize(cross(N, T));
	float roll = smoothstep(2.3, 3.2, k);                      // l'écume prend tout
	float fall = smoothstep(0.1, 0.9, k) * (1.0 - roll);       // la lèvre tombe
	float lip = smoothstep(12.5, 19.0, r) * (1.0 - smoothstep(33.0, 36.0, r));      // la lèvre, dessus et dessous
	float under = smoothstep(27.8, 29.0, r);                   // dessous de la lèvre, puis face
	float face = smoothstep(31.0, 36.0, r);
	if (!FRONT_FACING) {
		// Dans la vague : eau sombre, puis brassée et blanchie quand elle a déferlé.
		float s1 = vn2(vec2(g.x * 0.5 + vn2(g * 0.6) * 1.5, g.y * 0.25 + t * 0.75)) * 0.65 + vn2(vec2(g.x * 1.4 + 4.0, g.y * 0.7 + t * 1.4)) * 0.35;
		ALBEDO = df_out(mix(vec3(0.012, 0.115, 0.125), vec3(0.34, 0.50, 0.50), max(roll, 0.5 * fall * lip) * mix(0.35, smoothstep(0.1, 0.95, s1) * 0.7, smoothstep(5.0, 28.0, dc))) * light);
		ALPHA = 0.94 * smoothstep(0.0, 3.0, r) * vg.w * v_k;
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
		vec3 n = normalize(N - (A * sl.x * 2.1 + T * sl.y * 1.1) * mix(0.5, 1.0, face) * (1.0 - 0.9 * smoothstep(0.25, 1.4, fp)));
		// Mince sous la crête et dans la lèvre : la lumière passe.
		float thin = max(smoothstep(0.34, 1.0, y) * smoothstep(7.0, 13.0, r), 0.85 * fall * lip);
		vec3 body = mix(vec3(0.004, 0.050, 0.070), vec3(0.010, 0.155, 0.180), smoothstep(0.02, 0.6, y + (s0 - 0.5) * 0.6));
		const vec3 GLOW = vec3(0.075, 0.47, 0.37);
		body = mix(body, GLOW, thin * (0.22 + 0.50 * back) * clamp(0.35 + 1.5 * (s0 - 0.18), 0.0, 1.4));
		body += GLOW * sun_col * back * thin * thin * 0.45 * (0.6 + 0.8 * s0);
		// Sur la plage, le pied arrache le sable.
		float sand = vg.z * (1.0 - smoothstep(0.0, 0.62, y + (s0 - 0.5) * 0.7)) * mix(1.0, 0.6, fall * lip);
		body = mix(body, vec3(0.088, 0.088, 0.056), sand * 0.72);
		vec3 colr = body * light;
		vec3 rd = reflect(v, n);
		rd.y = max(rd.y, 0.02);
		rd = normalize(rd);
		float fres = min(0.025 + 0.975 * pow(1.0 - clamp(abs(dot(v, n)), 0.0, 1.0), 5.0), 0.55);
		// Sous la lèvre, la face ne voit plus le ciel : le creux est dans l'ombre.
		float tube = fall * under;
		colr = mix(colr, df_sky_linear(rd, df_sky.w), fres * (1.0 - 0.35 * face) * (1.0 - 0.85 * tube));
		colr += sun_col * pow(max(dot(rd, sun_dir), 0.0), 60.0) * 0.8 * (1.0 - under);
		colr *= 1.0 - 0.45 * tube * face * smoothstep(0.35, 0.8, y);
		// ---- écume : filets sur la face, frange de la crête, traîne derrière elle, pied qui bouillonne
		float dens = smoothstep(0.34, 0.72, vn2(vec2(g.x * 0.10, g.y * 0.09 + t * 0.25)) + 0.25 * (1.0 - y)) * face * (1.0 - roll);
		float web = 0.0;
		if (dens > 0.0) {
			vec2 gw = g + (vec2(vn2(g * 0.8), vn2(g * 0.8 + 9.0)) - 0.5) * 0.9;
			float lw = 0.035 + fp * 0.5;
			web = 1.0 - smoothstep(0.0, lw + 0.05, abs(fbm(vec2(gw.x * 0.42 + 7.0, gw.y * 0.21 + t * 0.85)) - 0.5));
			web += 0.55 * (1.0 - smoothstep(0.0, lw + 0.03, abs(fbm(vec2(gw.x * 1.05 + 21.0, gw.y * 0.46 + t * 1.2)) - 0.5)));
		}
		float brk = smoothstep(-1.2, 0.8, k);
		float rag = fbm(vec2(g.x * 0.85, g.y * 0.55 - t * 1.6));
		// La nappe se déchire en filets blancs qui pendent de la crête, de plus en plus serrés vers le bout ; vers le choc,
		// ils se rejoignent.
		float fil = 0.0;
		if (fall * lip > 0.0) {
			float q = clamp((r < 28.0 ? r - 12.0 : 28.0 + (28.0 - r) * 2.6 - 12.0) / 16.0, 0.0, 1.0);
			fil = vn2(vec2(g.x * 1.25 + vn2(g * 0.4) * 1.6, g.y * 0.13 + 3.0)) * 0.6 + vn2(vec2(g.x * 3.6, g.y * 0.24 + 8.0)) * 0.4;
			fil = smoothstep(0.0, 0.30, fil - 0.86 + (0.50 + 0.22 * smoothstep(0.8, 2.3, k)) * smoothstep(0.05, 0.95, q)) * lip;
			fil = max(fil, smoothstep(0.80, 0.97, q + (rag - 0.5) * 0.30)) * (1.0 - 0.45 * under);
		}
		float crest = smoothstep(10.0, 12.5, r + (rag - 0.5) * 4.0) * (1.0 - smoothstep(14.0, 18.0, r - (rag - 0.5) * 6.0)) * (1.0 - 0.5 * fall);
		float trail = smoothstep(3.0, 11.0, r) * (1.0 - smoothstep(11.0, 13.0, r)) * smoothstep(0.72 - 0.38 * brk, 0.90, rag + 0.024 * r);
		float toe = smoothstep(44.0 - 2.0 * brk, 47.0, r + (rag - 0.5) * 9.0);
		float foam = clamp(web * dens * (0.13 + 0.36 * brk) + fil * fall + crest * brk * 0.9 + trail * (0.25 + 0.75 * brk) + toe * (0.30 + 0.70 * brk), 0.0, 1.0);
		// Après le choc, l'écume gagne du pied vers la crête, puis se troue derrière elle.
		float climb = smoothstep(-2.0, 2.0, r - 27.0 + 20.0 * smoothstep(2.2, 3.7, k) + (rag - 0.5) * 9.0);
		foam = max(foam, roll * climb * smoothstep(0.16, 0.44, rag + 0.55 * smoothstep(5.0, 15.0, r)));
		// Le bout de la lèvre s'effiloche.
		float tip = smoothstep(24.5, 28.0, r) * (1.0 - smoothstep(28.0, 31.0, r)) * smoothstep(0.3, 1.2, k) * (1.0 - smoothstep(2.2, 2.6, k));
		float bh = 1.0;
		if (foam + tip > 0.0) {
			// ---- bouillons d'écume : bosses rondes de trois tailles, creux ombrés, jamais un aplat blanc. Sur la lèvre qui
			// tombe, elles s'étirent en filets. Chaque taille s'efface avant de passer sous le pixel.
			float st = fall * lip;
			vec2 gb = vec2(g.x, g.y * mix(1.0, 0.36, st) - t * mix(3.0, 0.5, st)) + (vec2(vn2(g * 0.45 + 3.0), vn2(g * 0.45 + 11.0)) - 0.5) * mix(1.5, 0.7, roll);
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
			fc *= 1.0 - 0.35 * tube;
			// L'écume se déchire bosse par bosse ; mince, elle laisse voir l'eau.
			foam = smoothstep(0.0, 0.85, foam * 1.58 - (1.0 - clamp(bh * 0.84, 0.0, 1.0)) * 0.75);
			colr = mix(colr, fc, foam);
		}
		ALBEDO = df_out(colr);
		// L'arrière se fond dans la nappe.
		float al = smoothstep(0.0, 3.0, r) * vg.w * v_k;
		if (al < 0.01 || (tip > 0.0 && bh * 0.5 + rag * 0.5 < tip * 0.66)) {
			discard;
		}
		ALPHA = al;
	}
}
