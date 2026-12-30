// Sol du Dôme, « Pleins feux » : sable blond et ornières en creux. Le shader commun (ground.gdshader)
// reste celui des autres arènes, Casse auto comprise ; le jeu web porte les mêmes formules
// (docs/index.html, DOMEF). Trois échelles de sable :
// - macro : teinte et grandes ondulations de la peinture du sol (tools/gen_ground.py, paint_dome) ;
// - méso : rides de vent (période 14 cm, 7 mm, un seul vent pour toute l'arène) là où le sable est meuble
//   (canal B de ground_rt), effacées dans les traces de roues et fondues avant de devenir plus fines
//   qu'un pixel ;
// - micro : sable en relief (inc/sable.gdshaderinc, carreau de 2 m, tools/blender/post_tex.py), ou grain
//   procédural quand le réglage Textures vaut « Simples ».
// - dès Standard, dès High sur téléphone (grains) : inc/sable_grain.gdshaderinc remplace le scan (terre hersée en mottes par plaques,
//   bords d'ornière cassés). Salle close : ni ciel, ni voile de sable, ni éclats du soleil.
// Ornières : rut_tex est la carte de profondeur que lit aussi la physique (GroundMarks.rut_at, 1 octet =
// 1 mm, 12 px/m) : le creux dessiné est celui où les roues s'enfoncent.
// - Low (rut_steps = 0) : normales du creux renforcées, fond assombri, bourrelets éclaircis ;
// - Standard et au-delà : parallaxe courte (rut_steps couches, coupée entre 18 et 26 m), ombre propre du
//   creux vers les projecteurs (sh_steps pas vers key_dir), reflets de grains en High et xHigh.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#ifdef CREUX
stencil_mode write, 1;                        // l'ombre de contact des voitures ne se pose que sur ce sol, jamais sur un pneu
#endif
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap, repeat_disable;   // carte lisse (4 px/m) : pas de filtrage anisotrope
uniform sampler2D ground_rt : filter_linear_mipmap, repeat_disable;   // R rugosité, B sable meuble
uniform sampler2D rut_tex : filter_linear, repeat_disable;            // profondeur d'ornière (1 = 255 mm)
uniform sampler2D rut_lo : filter_nearest, repeat_disable;            // cases de 16 pixels : > 0 là où une ornière existe ou passe à côté
uniform vec2 g_origin = vec2(68.0, 46.0);
uniform vec2 g_size = vec2(136.0, 92.0);
uniform bool hq = true;
uniform bool leger = false;      // téléphone : une seule couche de mottes
uniform bool pbr = true;
uniform int rut_steps = 0;                    // couches de parallaxe (0 : Low)
uniform int sh_steps = 0;                     // pas de l'ombre propre
uniform float rut_gain = 1.0;                 // Low : normales du creux renforcées
uniform vec3 key_dir = vec3(-0.47, 0.64, -0.61);   // vers la rampe de projecteurs (Arena.DOME_KEY)

const float RPX = 12.0;                       // pixels par mètre de rut_tex
const float DMAX = 0.16;                      // creux le plus profond (m)
const vec2 WIND = vec2(0.866, 0.5);           // le vent des rides
const float RIP = 44.88;                      // 2 pi / 14 cm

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
	float flt = smoothstep(0.8, 0.96, wn.y);
	// Empreinte d'un pixel au sol (m) : sert à fondre ce qui deviendrait plus fin qu'un pixel.
	vec2 ddx = dFdx(p0), ddy = dFdy(p0);
	float fp = max(length(ddx), length(ddy));

	// ---- sable intact (carte grossière à 0, GroundMarks.dlo) : aucune lecture de profondeur
	float d = 0.0, dE = 0.0, dW = 0.0, dS = 0.0, dN = 0.0, sh = 0.0, casse = 0.0;
	float cr = 0.0;                                                   // chemin du rayon sous la surface (m)
	vec2 wq = vec2(0.0);                                              // bord d'ornière poussé par les mottes
	bool mv = false;                                                  // point déplacé par la parallaxe
	float lm = grains ? 0.5 * log2(length(ddx) * length(ddy)) + log2(float(textureSize(mottes_tex, 0).x)) : 0.0;
	float e = 1.5 / RPX;
	if (texture(rut_lo, (p0 + g_origin) / g_size).r > 0.0) {
		// ---- parallaxe courte : le rayon descend dans le creux jusqu'à toucher son fond ou sa paroi
		if (grains) {
			wq = sg_bord(p0, lm) * 0.8;
		}
		d = rut(p + wq);
		if (rut_steps > 0 && d > 0.002 && dc < 26.0) {
			vec3 v = cv / dc;
			vec2 off = v.xz / max(-v.y, 0.07) * (1.0 - smoothstep(18.0, 26.0, dc)) * flt;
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
		// ---- pente (4 lectures à ±1,5 pixel) et ombre propre du creux vers les projecteurs
		dE = rut(p + wq + vec2(e, 0.0));
		dW = rut(p + wq - vec2(e, 0.0));
		dS = rut(p + wq + vec2(0.0, e));
		dN = rut(p + wq - vec2(0.0, e));
		if (grains) {
			// Sable cassé : sur le bourrelet et les parois, un peu au fond, par plaques.
			float a2 = max((dE + dW + dS + dN) * 0.25, (rut(p + wq + vec2(0.24, 0.13)) + rut(p + wq + vec2(-0.13, 0.24)) + rut(p + wq - vec2(0.24, 0.13)) + rut(p + wq - vec2(-0.13, 0.24))) * 0.25);
			casse = smoothstep(0.001, 0.012, a2) * (1.0 - 0.6 * smoothstep(0.05, 0.1, d)) * (0.4 + 0.6 * smoothstep(0.3, 0.62, vn2(p0 * 2.7 + 3.0)));
		}
		if (sh_steps > 0 && d > 0.004) {
			float te = key_dir.y / max(length(key_dir.xz), 0.001);
			vec2 ld = normalize(key_dir.xz) * (d / te) / float(sh_steps);
			for (int i = 1; i <= 8; i++) {
				if (i > sh_steps) break;
				float ry = d * (1.0 - float(i) / float(sh_steps));
				sh = max(sh, smoothstep(0.0, 0.012, ry - rut(p + wq + ld * float(i))));
			}
		}
	}
	#ifdef CREUX
	// Le creux est un vrai creux : sa profondeur est écrite, le pneu y descend au lieu d'être coupé net par le plan du sol.
	DEPTH = cr > 0.0 ? FRAGCOORD.z / (1.0 + cr / dc) : FRAGCOORD.z;
	#endif
	vec2 uvg = (p + g_origin) / g_size;
	vec2 gdx = ddx / g_size, gdy = ddy / g_size;
	float gb = hq ? 1.0 : 1.5;

	// ---- profil du creux et bourrelet de déblais au bord
	vec2 gd = vec2(dE - dW, dS - dN) / (2.0 * e);
	float da = (dE + dW + dS + dN) * 0.25;
	float dm = (d + da) * 0.5;                                        // profondeur lissée (teintes)
	float out_k = 1.0 - smoothstep(0.0, 0.03, d);                     // hors du creux, ou creux à peine marqué
	float berm = smoothstep(0.0, 0.02, da - d) * out_k;
	float wet = smoothstep(0.012, 0.07, dm);                          // fond : sable humide, tassé

	// ---- sable
	vec3 c = srgb_lin(textureGrad(ground_col, uvg, gdx * gb, gdy * gb).rgb);
	vec4 rt = textureGrad(ground_rt, uvg, gdx, gdy);
	float loose = rt.b;
	float dist = length(VERTEX);
	vec2 g_pn = vec2(0.0);
	float g_pr = 0.8, g_pf = 0.0, ombre = 0.0;
	if (pbr) {
		float dh = 0.0;
		if (macro_on > 0.5) {
			// Sable arrosé : sombre et ferme par endroits, sec et meuble ailleurs.
			vec2 mq = sab_mac(p);
			dh = smoothstep(-0.12, 0.3, mq.y + 0.5 * (0.5 - loose));
			c *= (1.0 + 0.5 * mq.x) * mix(vec3(1.0), vec3(0.66, 0.6, 0.54), dh);
		}
		if (grains) {
			// Terre hersée : mottes par plaques, cassées le long des traces ; vieilles empreintes par-dessous.
			float tm = (1.0 - smoothstep(0.1, 0.55, dh)) * flt;
			vec4 sv = sable_vif(p, cv, flt, max(0.16 + 0.6 * tm, 0.9 * casse * flt), ddx, ddy, mv, key_dir, lm, hq && !leger);
			vec3 q = sg_pas(p, lm, 1.0);
			float tq = (0.3 + 0.7 * tm) * flt * (1.0 - wet);
			g_pn = (sv.xy * (2.1 - 0.8 * dh) + q.xy * 2.2 * tq) * 0.5;      // doublée plus bas, comme le scan
			c *= (1.0 + (sv.z - 1.0) * 1.25) * (1.0 + q.z * 0.42 * tq);
			ombre = sv.w;
		} else {
			vec4 sb = sable(p, cv, flt * (1.0 - 0.75 * wet), ddx, ddy, key_dir);
			g_pn = sb.xy * (1.0 - 0.3 * dh);
			c *= (1.0 + 0.85 * sb.z) * (1.0 - 0.6 * sb.w);
		}
		g_pr = 0.92 - 0.2 * dh;
		g_pf = 1.0 - smoothstep(28.0, 80.0, dist);
	} else {
		// Textures « Simples » : grain procédural, chaque octave fondue avant de passer sous le pixel.
		float f1 = 1.0 - smoothstep(0.35, 0.9, fp * 38.0), f2 = 1.0 - smoothstep(0.35, 0.9, fp * 9.0);
		// Une octave n'est calculée que là où elle n'est pas fondue (même image).
		float g = (vn2(p * 2.1 + 4.0) - 0.5) * 0.06;
		if (f2 > 0.0) {
			float g2 = vn2(p * 9.0);
			g += (g2 - 0.5) * 0.07 * f2;
			g_pn = vec2(g2 - vn2(p * 9.0 + vec2(0.3, 0.0)), g2 - vn2(p * 9.0 + vec2(0.0, 0.3))) * 0.35 * f2;
			if (f1 > 0.0) {
				g += (vn2(p * 38.0) - 0.5) * 0.2 * f1;
			}
		}
		c *= 1.0 + g;
	}
	// Rides de vent : sable meuble seulement (carte de boue), jamais dans une trace.
	// Fondu : empreinte du pixel mesurée en travers des rides (le long du vent), pas le long des crêtes.
	float fw = max(abs(dot(ddx, WIND)), abs(dot(ddy, WIND)));
	float rm = smoothstep(0.35, 0.75, loose) * (1.0 - smoothstep(0.0, 0.006, da)) * (1.0 - smoothstep(0.2, 0.45, fw * RIP * 0.159)) * flt * (pbr ? 0.0 : 1.0);      // le scan porte son propre relief
	float rsl = 0.0;
	if (rm > 0.0) {
		float rs = dot(p, WIND) + (vn2(p * 0.23 + 5.0) - 0.5) * 1.6 + (vn2(p * 0.9 + 2.0) - 0.5) * 0.25;
		float ph = rs * RIP;
		rsl = cos(ph + 0.6 * sin(ph)) * (1.0 + 0.6 * cos(ph)) * 0.16 * rm;        // pente de la ride (7 mm)
		c *= 1.0 + 0.05 * rm * sin(ph + 0.6 * sin(ph));
	}
	// Creux : fond humide plus sombre, parois de sable frais, bourrelet poudreux plus clair, ombre.
	if (grains) {
		c = mix(c, c * vec3(0.72, 0.69, 0.65), wet * 0.8);
		float oc = 1.0 - 0.6 * smoothstep(0.0, 0.09, dm);
		c *= vec3(oc) / (1.0 - vec3(0.55, 0.43, 0.3) * (1.0 - oc));      // la lumière revient d'une paroi à l'autre
		c *= 1.0 - 0.72 * max(sh * smoothstep(0.0, 0.05, d), ombre * 0.7) * clamp(dot(normalize(vec3(gd.x, 1.0, gd.y)), key_dir) / key_dir.y * 1.6, 0.0, 1.0);
	} else {
		c = mix(c, c * vec3(0.6, 0.58, 0.55), wet * 0.8);
		c *= 1.0 + 0.1 * clamp(length(gd) * 2.0, 0.0, 1.0) * (1.0 - wet) + 0.12 * berm;
		c *= 1.0 - (rut_steps > 0 ? 0.18 : 0.34) * smoothstep(0.0, 0.1, dm);
		c *= 1.0 - 0.7 * sh;
	}
	c *= pbr && hq ? vec3(0.3, 0.243, 0.17) : vec3(0.37, 0.31, 0.226);      // blond du sable (presque blanc avant : le relief ne se voyait pas), même teinte que domeGround dans docs/index.html
	ALBEDO = df_out(c);

	float rf = rt.r;
	rf = mix(rf, max(g_pr, 0.5), g_pf * 0.6);
	rf = mix(rf, 0.62, wet * 0.6);
	if (hq) {
		// Grains de quartz : quelques reflets près de la caméra, sous les projecteurs.
		float sp = step(0.99, hs2(floor(p * 140.0))) * (1.0 - smoothstep(5.0, 13.0, dc)) * (1.0 - smoothstep(0.3, 0.7, fp * 140.0)) * (1.0 - wet);
		rf = mix(rf, 0.22, sp);
	}
	ROUGHNESS = rf;
	METALLIC = 0.0;

	// Relief : grandes ondulations de la peinture (bumpScale 0,05, comme ground.gdshader).
	float hll = 0.05 * textureGrad(ground_bump, uvg, gdx * gb, gdy * gb).r;
	float dbx = 0.05 * textureGrad(ground_bump, uvg + gdx, gdx * gb, gdy * gb).r - hll;
	float dby = 0.05 * textureGrad(ground_bump, uvg + gdy, gdx * gb, gdy * gb).r - hll;
	vec3 n = normalize(NORMAL);
	vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float fdet = dot(sx, r1);
	n = normalize(abs(fdet) * n - sign(fdet) * (dbx * r1 + dby * r2));
	// Creux (pente vers le fond), bourrelet (pente inverse hors du creux), rides et grain.
	vec2 tn = (grains ? sg_pente(gd * rut_gain * mix(1.0, -0.8, out_k), out_k) : gd * rut_gain * mix(1.0, -0.6, out_k)) - WIND * rsl + g_pn * (pbr ? 2.0 : 1.0);
	NORMAL = normalize(n + (VIEW_MATRIX * vec4(tn.x, 0.0, tn.y, 0.0)).xyz);
}
