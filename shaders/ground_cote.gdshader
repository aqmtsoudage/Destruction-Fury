// Sol de Pacific Fury : sable de la côte et pelouse de la dune verte. Le shader commun (ground.gdshader) reste celui des autres
// arènes ; le jeu web porte les mêmes formules (docs/index.html, coteGround).
// - macro : teintes de la peinture du sol (tools/gen_ground.py, paint_cote) : plage ferme, sable sec, laisses,
//   traces, gazon et chemins de la dune verte ; les traces du match s'y ajoutent (GroundMarks) ;
// - méso : rides de vent là où le sable est meuble (canal B de ground_rt), fondues avant de passer sous le pixel ;
// - micro : sable en relief (inc/sable.gdshaderinc) ; tapis d'herbe du Stade et de la Clairière sur la dune verte ; grain procédural en Low ; reflets de quartz en High et xHigh ;
// - dès Standard, dès High sur téléphone (grains) : inc/sable_grain.gdshaderinc remplace le scan ; bords d'ornière cassés, vieilles traces
//   peintes en creux, ombre bleue du ciel dans les creux, éclats de quartz et voile de sable soufflé (High et xHigh) ;
// - rivage : sable humide plus sombre et lisse (il reflète le soleil bas), nappe d'eau qui monte et redescend avec
//   le niveau de la mer (inc/cote_mer.gdshaderinc, la même que l'océan).
// Traces de roues : rut_tex est la carte de profondeur que lit aussi la physique (GroundMarks.rut_at, 1 octet =
// 1 mm, 8 px/m) : le creux dessiné est celui où les roues s'enfoncent. Mêmes principes que le Dôme
// (ground_dome.gdshader), seuils adaptés à des traces de 1 à 10 cm :
// - Low (rut_steps = 0) : pente du creux dans les normales, fond tassé plus sombre, bourrelets clairs ;
// - Standard et au-delà : parallaxe courte (coupée entre 18 et 26 m) et ombre propre du creux vers le soleil bas ;
// - le creux se fond quand il devient plus fin qu'un pixel : au loin, seule la trace peinte reste ;
// - rides de vent, grain et ondulations de la peinture s'effacent dès le bord d'une trace (sable remué).
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#ifdef CREUX
stencil_mode write, 1;                        // l'ombre de contact des voitures ne se pose que sur ce sol, jamais sur un pneu
#endif
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/cote_mer.gdshaderinc"

uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap, repeat_disable;
uniform sampler2D ground_rt : filter_linear_mipmap, repeat_disable;   // R rugosité, V gazon, B sable meuble
uniform sampler2D rut_tex : filter_linear, repeat_disable;            // profondeur d'ornière (1 = 255 mm)
uniform sampler2D rut_lo : filter_nearest, repeat_disable;            // cases de 16 pixels : > 0 là où une trace existe ou passe à côté
uniform int rut_steps = 0;                    // couches de parallaxe (0 : Low)
uniform int sh_steps = 0;                     // pas de l'ombre propre
uniform float rut_gain = 1.0;                 // Low : normales du creux renforcées
uniform vec3 key_dir = vec3(-0.879, 0.242, -0.410);   // vers le soleil (CoteData.SUN)
uniform vec2 g_origin = vec2(112.0, 74.0);
uniform vec2 g_size = vec2(224.0, 148.0);
uniform bool hq = true;
uniform bool leger = false;      // téléphone : une seule couche de mottes, relief des vieilles traces coupé plus près
uniform bool xq = false;
uniform bool pbr = false;                     // image de sable chargée (réglage Textures)
uniform bool pel_on = false;                  // Standard et au-delà : tapis d'herbe de la dune verte
uniform sampler2D pel_tex : source_color, filter_linear_mipmap, repeat_enable;       // pelouse.webp, comme au Stade et à la Clairière
uniform vec3 pale = vec3(0.57, 0.68, 0.95);   // rendu Compatibilité seul : voir la fin de fragment (tools/gen_cenv.gd le remet à 1)
uniform vec3 tint = vec3(0.70, 0.67, 0.62);   // albédo du sable (la peinture est celle du sable en plein jour)

const vec2 WIND = vec2(0.45, 0.893);          // vent du large (gen_cote_decor.WIND)
const float RIP = 39.27;                      // 2 pi / 16 cm
const float RE = 0.125;                       // écart des lectures de pente (m) : un pixel de rut_tex
const float DMAX = 0.16;                      // creux le plus profond (m)

varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = NORMAL;
}

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
vec3 srgb_lin(vec3 c) {
	return mix(pow(c * 0.9478672986 + 0.0521327014, vec3(2.4)), c * 0.0773993808, vec3(lessThanEqual(c, vec3(0.04045))));
}
float rut(vec2 p) { return texture(rut_tex, (p + g_origin) / g_size).r * 0.255; }

#include "res://shaders/inc/sable.gdshaderinc"
#include "res://shaders/inc/sable_grain.gdshaderinc"

void fragment() {
	vec2 p0 = wp.xz;
	vec2 p = p0;
	vec3 cv = wp - CAMERA_POSITION_WORLD;
	float dc = length(cv);
	vec2 ddx = dFdx(p0), ddy = dFdy(p0);
	float fp = max(length(ddx), length(ddy));

	// ---- traces de roues : sable intact (carte grossière à 0) ou creux plus fin qu'un pixel, aucune lecture
	float d = 0.0, dE = 0.0, dW = 0.0, dS = 0.0, dN = 0.0, sh = 0.0, casse = 0.0;
	float cr = 0.0;                                                   // chemin du rayon sous la surface (m)
	vec2 wq = vec2(0.0);                                              // bord d'ornière poussé par les mottes
	bool mv = false;                                                  // point déplacé par la parallaxe
	float lm = grains ? 0.5 * log2(length(ddx) * length(ddy)) + log2(float(textureSize(mottes_tex, 0).x)) : 0.0;
	float rk = 1.0 - smoothstep(0.2, 0.55, fp);
	if (rk > 0.0 && texture(rut_lo, (p0 + g_origin) / g_size).r > 0.0) {
		if (grains) {
			wq = sg_bord(p0, lm);
		}
		d = rut(p + wq);
		// Parallaxe courte : le rayon descend dans le creux jusqu'à toucher son fond ou sa paroi.
		if (rut_steps > 0 && d > 0.002 && dc < 26.0) {
			vec3 v = cv / dc;
			vec2 off = v.xz / max(-v.y, 0.07) * (1.0 - smoothstep(18.0, 26.0, dc)) * smoothstep(0.8, 0.96, wn.y);
			float dl = DMAX / float(rut_steps);
			float l = 0.0, pl = 0.0, pd = d, dd = d;
			for (int i = 0; i < 24; i++) {
				if (i >= rut_steps) break;
				l += dl;
				dd = rut(p0 + wq + off * l);
				if (l >= dd) break;
				pl = l;
				pd = dd;
			}
			float a = pd - pl, b = l - dd;
			l = mix(pl, l, clamp(a / max(a + b, 0.00001), 0.0, 1.0));
			p = p0 + off * l;
			cr = l * length(off) / max(length(v.xz), 0.001);
			d = rut(p + wq);
			mv = true;
		}
		// Pente (4 lectures à un pixel) et ombre propre du creux vers le soleil.
		dE = rut(p + wq + vec2(RE, 0.0));
		dW = rut(p + wq - vec2(RE, 0.0));
		dS = rut(p + wq + vec2(0.0, RE));
		dN = rut(p + wq - vec2(0.0, RE));
		if (sh_steps > 0 && d > 0.004) {
			float te = key_dir.y / max(length(key_dir.xz), 0.001);
			vec2 ld = normalize(key_dir.xz) * min(d / te, 0.5) / float(sh_steps);
			for (int i = 1; i <= 8; i++) {
				if (i > sh_steps) break;
				float ry = d * (1.0 - float(i) / float(sh_steps));
				sh = max(sh, smoothstep(0.0, 0.012, ry - rut(p + wq + ld * float(i))));
			}
		}
		if (grains) {
			// Sable cassé : sur le bourrelet et les parois, un peu au fond, par plaques.
			float a2 = max((dE + dW + dS + dN) * 0.25, (rut(p + wq + vec2(0.24, 0.13)) + rut(p + wq + vec2(-0.13, 0.24)) + rut(p + wq - vec2(0.24, 0.13)) + rut(p + wq - vec2(-0.13, 0.24))) * 0.25);
			casse = smoothstep(0.0005, 0.008, a2) * (1.0 - 0.6 * smoothstep(0.05, 0.1, d)) * (0.4 + 0.6 * smoothstep(0.3, 0.62, vn2(p0 * 2.7 + 3.0))) * rk;
		}
		d *= rk; dE *= rk; dW *= rk; dS *= rk; dN *= rk; sh *= rk;
	}
	#ifdef CREUX
	// Le creux est un vrai creux : sa profondeur est écrite, le pneu y descend au lieu d'être coupé net par le plan du sol.
	DEPTH = cr > 0.0 ? FRAGCOORD.z / (1.0 + cr / dc) : FRAGCOORD.z;
	#endif
	// Profil du creux : pente, fond tassé, bourrelet de sable repoussé au bord.
	vec2 gd = vec2(dE - dW, dS - dN) / (2.0 * RE);
	float da = (dE + dW + dS + dN) * 0.25;
	float dm = (d + da) * 0.5;                                        // profondeur lissée (teintes)
	float out_k = 1.0 - smoothstep(0.0, 0.008, d);                    // hors du creux
	float berm = smoothstep(0.0, 0.008, da - d) * out_k;
	float pack = 1.0 - exp(-dm / 0.018);                              // fond : sable tassé, plus humide
	// Sable intact : la roue efface rides, grain et ondulations dès le bord de sa trace (sur la paroi à contre-jour,
	// sous le soleil rasant, ce petit relief dessinait un chapelet de points sombres).
	float intact = 1.0 - smoothstep(0.0, 0.0015, da);

	vec2 uvg = (p + g_origin) / g_size;
	vec2 gdx = ddx / g_size, gdy = ddy / g_size;
	vec3 c = srgb_lin(textureGrad(ground_col, uvg, gdx, gdy).rgb), c0 = c;
	vec4 rt = textureGrad(ground_rt, uvg, gdx, gdy);
	float rock = rt.g, loose = rt.b * (1.0 - rock);

	// ---- sable en relief ; la pelouse a son propre grain
	vec2 gn = vec2(0.0), gv = vec2(0.0);                              // pente du grain ; pente des mottes et des vieilles traces (grains)
	float ks = 0.0, lw = 0.0, ombre = 0.0, vif = 0.0;                 // sable, vieille trace peinte, ombre des mottes, sable sec à grains
	vec2 mx = vec2(0.0);
	if (pbr) {
		ks = 1.0 - smoothstep(0.15, 0.55, rock);
		float kw = ks * intact * smoothstep(0.03, 0.3, wp.y);
		if (macro_on > 0.5) {
			// Sable soufflé par endroits, tassé ailleurs.
			vec2 mq = sab_mac(p);
			mx = mq;
			c *= 1.0 + 0.26 * mq.x * ks;
			kw *= 1.0 - 0.65 * smoothstep(-0.02, 0.24, mq.y);
		}
		if (grains) {
			float kr = ks * smoothstep(0.03, 0.3, wp.y);
			// Vieilles traces : la peinture perd presque tout son brun, sa clarté devient un creux.
			vec2 cp = g_size / vec2(textureSize(ground_col, 0));      // mètres par pixel
			float lc = 0.5 * log2(length(ddx) * length(ddy) / (cp.x * cp.y));
			vec2 uv0 = (p0 + g_origin) / g_size;
			vec3 lo = srgb_lin(textureLod(ground_col, uv0, max(lc, 0.0) + 5.0).rgb), pe = c0;
			lw = clamp((lo.g - pe.g) / max(lo.g, 0.01) * 7.0 - 0.15, 0.0, 1.0) * ks;
			// Coquillages gris de la peinture : des taches floues au milieu de vrais grains, effacées aussi.
			float gris = ks * smoothstep(0.12, 0.4, pe.b * lo.r / max(lo.b * pe.r, 0.001) - 1.0);
			c = mix(c, lo * c / max(pe, vec3(0.01)) * vec3(1.1, 1.09, 1.07), max(lw * 0.92, gris));
			if (lw > 0.02 && dc < (leger ? 14.0 : 32.0)) {
				vec2 e = 1.5 / vec2(textureSize(ground_col, 0));
				gv = vec2(textureLod(ground_col, uv0 + vec2(e.x, 0.0), lc).g - textureLod(ground_col, uv0 - vec2(e.x, 0.0), lc).g,
					textureLod(ground_col, uv0 + vec2(0.0, e.y), lc).g - textureLod(ground_col, uv0 - vec2(0.0, e.y), lc).g) * -1.6 * intact * (1.0 - smoothstep(leger ? 8.0 : 18.0, leger ? 14.0 : 32.0, dc));
			}
			// Sable piétiné par plaques, ferme ailleurs ; cassé le long des traces.
			float ro = max(max(0.42 * smoothstep(-0.1, 0.16, mx.x) * smoothstep(0.25, 0.6, loose), 0.5 * lw) * intact, 0.9 * casse);
			vec4 sv = sable_vif(p, cv, kr, ro, ddx, ddy, mv, key_dir, lm, hq && !leger);
			gv += sv.xy;
			c *= sv.z;
			ombre = sv.w;
			vif = ks * smoothstep(0.03, 0.34, wp.y) * (1.0 - casse * 0.5);
			float tm = smoothstep(-0.12, 0.1, mx.x) * smoothstep(0.2, 0.55, loose) * intact * (1.0 - smoothstep(leger ? 12.0 : 35.0, leger ? 22.0 : 70.0, dc));
			if (tm > 0.01) {
				vec3 q = sg_pas(p, lm, 1.5);
				gv += q.xy * 0.62 * tm;
				c *= 1.0 + q.z * 0.2 * tm;
			}
		} else if (kw > 0.01) {
			vec4 sb = sable(p, cv, kw, ddx, ddy, key_dir);
			c *= (1.0 + 0.6 * sb.z) * (1.0 - 0.45 * sb.w);
			gn = sb.xy * 1.15;
		}
	}
	// ---- grain : chaque octave fondue avant de passer sous le pixel
	if (rock > 0.01) {
		// Dune verte : brins lus à deux tailles, puis plaques sèches et grasses ; couchés sous une roue.
		float gk = rock * (1.0 - 0.6 * pack), fa = 1.0 - smoothstep(0.12, 0.5, fp);
		vec3 g3 = c;
		if (pel_on) {
			// Même tapis qu'au Stade et à la Clairière, l'un des deux carreaux tournés à chaque point.
			const mat2 rp = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));
			bool kp = vn2(p * 0.6 + 5.0) > 0.5;
			vec3 tp = textureGrad(pel_tex, kp ? rp * p / 2.5 + 0.37 : p / 1.7, kp ? rp * ddx / 2.5 : ddx / 1.7, kp ? rp * ddy / 2.5 : ddy / 1.7).rgb;
			float dr = clamp((vn2(p * 0.09 + 31.0) - 0.42) * 2.6, 0.0, 1.0);
			g3 = tp * vec3(1.2 + 0.6 * dr, 1.02 + 0.12 * dr, 0.86 - 0.16 * dr) * mix(1.02, 1.35, smoothstep(7.0, 34.0, dc)) * mix(1.0, clamp(dot(c, vec3(0.3, 0.6, 0.1)) * 6.0, 0.6, 1.5), 0.4);
		} else {
			g3 *= 1.0 + ((vn2(p * 5.0) - 0.5) * 0.3 + (vn2(p * 17.0) - 0.5) * 0.4 * (1.0 - smoothstep(0.04, 0.12, fp))) * fa;
			g3 *= mix(vec3(1.0), mix(vec3(0.84, 0.94, 0.8), vec3(1.16, 1.06, 0.92), vn2(p * 0.31 + 3.0) * 0.6 + vn2(p * 0.08 + 1.0) * 0.4), 0.8);
		}
		c = mix(c, g3, gk);
	}
	if (ks < 0.99) {
		float f1 = 1.0 - smoothstep(0.35, 0.9, fp * 38.0), f2 = 1.0 - smoothstep(0.35, 0.9, fp * 9.0);
		float g = (vn2(p * 2.1 + 4.0) - 0.5) * 0.06;
		if (f2 > 0.0) {
			float g2 = vn2(p * 9.0);
			g += (g2 - 0.5) * 0.07 * f2;
			gn += vec2(g2 - vn2(p * 9.0 + vec2(0.3, 0.0)), g2 - vn2(p * 9.0 + vec2(0.0, 0.3))) * 0.3 * f2 * (1.0 - ks) * (1.0 - rock);
			if (f1 > 0.0) {
				g += (vn2(p * 38.0) - 0.5) * 0.18 * f1;
			}
		}
		c *= 1.0 + g * (1.0 - ks) * (1.0 - rock);
	}

	// ---- rides de vent sur le sable meuble
	float fw = max(abs(dot(ddx, WIND)), abs(dot(ddy, WIND)));
	// Avec le scan (téléphones, ancien sable) : aucune, il porte son propre relief (les deux ensemble dessinaient une grille).
	// Sable à grains : partout sauf sur les vieilles traces peintes.
	float rm = smoothstep(0.3, 0.7, loose) * intact * (1.0 - smoothstep(0.07, 0.2, fw * RIP * 0.159)) * (grains ? 1.0 - lw : 1.0 - ks);
	float rsl = 0.0;
	if (rm > 0.0) {
		rm *= grains ? 1.0 - smoothstep(-0.1, 0.02, mx.x) : 0.35 + 0.65 * smoothstep(0.3, 0.7, vn2(p * 0.07 + 11.0));      // par plaques, hors du sable piétiné
		float rs = dot(p, WIND) + (vn2(p * 0.23 + 5.0) - 0.5) * 1.6 + (vn2(p * 0.9 + 2.0) - 0.5) * 0.25;
		float ph = rs * RIP;
		rsl = cos(ph + 0.6 * sin(ph)) * (1.0 + 0.6 * cos(ph)) * 0.10 * rm;
		c *= 1.0 + 0.03 * rm * sin(ph + 0.6 * sin(ph));
	}

	// ---- rivage : sable humide, film d'eau, fond sous la mer
	float lvl = sea_level(p0.x, TIME) + tsu_at(shore_z(p0.x) - p0.y).x;       // tsunami : le film d'eau suit la vague
	float up = wp.y - d - lvl;                               // hauteur au-dessus de l'eau (le fond d'une trace se noie d'abord)
	float damp = (1.0 - smoothstep(0.03, 0.34, wp.y)) * (1.0 - rock * 0.5);
	float film = 1.0 - smoothstep(0.0, 0.085, up);          // nappe qui vient de se retirer
	c *= mix(vec3(1.0), vec3(0.80, 0.78, 0.75), damp);
	c *= mix(vec3(1.0), vec3(0.86, 0.89, 0.91), film);

	// ---- traces : fond tassé plus sombre, parois de sable frais et bourrelet plus clairs, creux dans l'ombre
	float renvoi = 0.0;
	if (grains) {
		// Le creux ne noircit presque pas : son ombre prend le bleu du ciel, la lumière revient chaude d'une paroi à l'autre.
		c = mix(c, c * vec3(0.88, 0.86, 0.83), pack * 0.7);
		float oc = 1.0 - 0.6 * smoothstep(0.0, 0.06, dm);
		c *= vec3(oc) / (1.0 - vec3(0.6, 0.52, 0.42) * (1.0 - oc));
		// Une paroi qui tourne le dos au soleil est déjà sombre ; celle d'en face, éclairée, lui renvoie sa lumière : sans elle, le creux
		// d'une roue partie faisait un trou noir à contre-jour. La normale penche vers le soleil : à l'ombre, rien n'est renvoyé.
		renvoi = smoothstep(0.0, 0.05, dm) * (1.0 - out_k) * max(0.0, key_dir.y - dot(normalize(vec3(gd.x * rut_gain, 1.0, gd.y * rut_gain)), key_dir));
		float nl = clamp(dot(normalize(vec3(gd.x, 1.0, gd.y)), key_dir) / key_dir.y * 1.6, 0.0, 1.0);
		c *= mix(vec3(1.0), vec3(0.3, 0.37, 0.52), max(sh * smoothstep(0.0, 0.05, d), ombre * 0.75) * nl);
	} else {
		c = mix(c, c * vec3(0.76, 0.74, 0.71), pack * 0.85);
		c *= 1.0 + 0.1 * clamp(length(gd) * 2.0, 0.0, 1.0) * (1.0 - pack) + 0.12 * berm;
		c *= 1.0 - (rut_steps > 0 ? 0.14 : 0.3) * smoothstep(0.0, 0.08, dm);
		c *= 1.0 - 0.65 * sh;
	}
	if (tsu_h > 0.0) {
		// Ombre de la grande vague, couchée sur le sable devant elle (soleil bas, derrière l'eau).
		float q = tsu.z - shore_z(p0.x) + p0.y;
		c *= mix(vec3(1.0), vec3(0.46, 0.53, 0.62), smoothstep(-6.0, 0.0, q) * (1.0 - smoothstep(0.55 * tsu_h, 1.7 * tsu_h, q)) * (1.0 - smoothstep(40.0, 76.0, p0.x)));
	}

	c *= grains ? mix(tint, vec3(0.95, 0.93, 0.90), max(ks, rock) * (1.0 - damp)) : tint;
	float rf = mix(rt.r, 0.7, damp * 0.75);
	rf = mix(rf, 0.72, pack * 0.5 * (1.0 - damp));
	rf = mix(rf, 0.45, film);
	if (hq) {
		float sp = step(0.99, hs2(floor(p * 140.0))) * (1.0 - smoothstep(5.0, 13.0, dc)) * (1.0 - smoothstep(0.3, 0.7, fp * 140.0)) * (1.0 - damp) * (1.0 - rock) * (1.0 - pack);
		rf = mix(rf, 0.22, sp);
	}
	ROUGHNESS = rf;
	METALLIC = 0.0;
	SPECULAR = mix(0.08, 0.2, max(damp * 0.6, film));

	// ---- relief : ondulations de la peinture, rides, grain ; le sable mouillé se lisse.
	// Pente de la peinture mesurée sur deux pixels de la carte : continue d'un pixel à l'autre (mesurée à
	// l'écran, elle dessinait le quadrillage de la carte sous le soleil rasant).
	vec2 px = 1.0 / vec2(textureSize(ground_bump, 0));
	vec2 sl = vec2(textureGrad(ground_bump, uvg + vec2(px.x, 0.0), gdx, gdy).r - textureGrad(ground_bump, uvg - vec2(px.x, 0.0), gdx, gdy).r,
		textureGrad(ground_bump, uvg + vec2(0.0, px.y), gdx, gdy).r - textureGrad(ground_bump, uvg - vec2(0.0, px.y), gdx, gdy).r) * (grains ? mix(0.2, 0.025, rock) : 0.025) / (g_size * px);      // grains : buttes douces de la peinture, plus marquées
	vec2 tn = (-sl * mix(1.0, 2.2, rock) * (1.0 - film) + (-WIND * rsl + gn) * (1.0 - max(damp * 0.7, film))) * intact;
	// Creux (pente vers le fond), bourrelet (pente inverse hors du creux).
	tn += gv * (1.0 - max(damp * 0.55, film)) + (grains ? sg_pente(gd * rut_gain * mix(1.0, -0.8, out_k), out_k) : gd * rut_gain * mix(1.0, -0.6, out_k));
	vec3 n0 = normalize(NORMAL);
	NORMAL = normalize(n0 + (VIEW_MATRIX * vec4(vec3(tn.x, 0.0, tn.y) + key_dir * renvoi, 0.0)).xyz);
	if (grains && hq && vif > 0.01) {
		vec3 vv = -cv / dc;
		if (dc < 32.0) {
			// Éclat : le grain prend l'orientation qui renvoie le soleil ; la lumière et les ombres du moteur font le reste.
			vec3 hv = normalize(key_dir + vv);
			float ec = min(sg_eclat(p0, ddx, ddy, hv) * vif * (1.0 - sh) * (1.0 - smoothstep(16.0, 32.0, dc)), 1.0);
			NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(hv, 0.0)).xyz, ec));
			ROUGHNESS = mix(ROUGHNESS, 0.3, ec);
			SPECULAR = mix(SPECULAR, 0.6, ec);
		}
		// Voile de sable soufflé : il couvre le relief et prend la lumière à contre-jour.
		float ve = sg_voile(wp.xz, WIND, vv.y, TIME, xq) * vif * (1.0 - smoothstep(80.0, 170.0, dc));
		c = mix(c, c * (1.35 + 0.7 * pow(max(dot(-vv, key_dir), 0.0), 5.0)), ve);
		NORMAL = normalize(mix(NORMAL, n0, ve));
		SPECULAR *= 1.0 - ve;
	}
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// Compatibilité : le soleil s'ajoute à l'image déjà convertie en sRGB (Weather.COMPAT_SHADOW_SUN) ; un sable aussi pâle y brûlait.
	c *= grains ? mix(vec3(1.0), pale, ks * (1.0 - damp)) : vec3(1.0);
#endif
	ALBEDO = df_out(c);
}
