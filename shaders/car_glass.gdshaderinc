// Vitres des modèles (liveryMat du jeu web avec gWin = 1, reference/web/index.html l. 1134-1209) :
// teinte g (rgb + rugosité) qui grisaille avec les dégâts, salissures, tôle enfoncée comme la
// carrosserie (car_dent.gdshaderinc : les vitres suivent les bosses, le toit et la caisse).
// brk = état des vitres (avant, arrière, gauche, droite) de 0 à 1 ; le pare-brise et la lunette
// sont reconnus à leur position (zwf, zwr), les vitres latérales au côté (x).
// gi[vitre] = point d'impact (xy dans le plan de la vitre : x, y pour le pare-brise et la lunette,
// z, y pour les vitres latérales), z = graine. Fissures :
// - pare-brise (verre feuilleté) : toile d'araignée autour de l'impact (fissures rayonnantes et
//   cercles brisés, cœur écrasé blanchi) qui s'étend avec brk ; les éclats reflètent chacun de
//   travers ; au-delà de 0,85, trou aux bords déchiquetés qui suivent les fissures ;
// - vitres trempées (côtés, lunette) : petite étoile, quelques longues fissures, puis la vitre
//   éclate d'un coup : il ne reste qu'un liseré d'éclats le long du cadre.
// COLOR.g = distance au cadre de la vitre (× 4 m, préparée par car_damage.gd).
// Les trous sont sombres (vitres opaques), ou transparents en xHigh (on voit l'habitacle).
// Inclus par car_glass.gdshader (opaque) et car_glass_xq.gdshader (xHigh : transparente).

#define DENT_WRINKLES   // mêmes plis que la peinture : la vitre suit la tôle sans se décoller
#include "res://shaders/car_dent.gdshaderinc"
#include "res://shaders/car_env.gdshaderinc"

uniform vec4 brk = vec4(0.0);
uniform vec4 gi[4];
uniform vec4 g = vec4(0.015, 0.02, 0.028, 0.24);
uniform vec3 win = vec3(0.6, -99.0, 0.0);     // zWF, zWR, lunette arrière (1) ou non (0)
uniform vec2 l2 = vec2(0.2, 0.84);            // bas et haut de la caisse
uniform float dirt = 0.0;
uniform float burn = 0.0;
uniform bool hq = false;

varying vec3 lpos;

float hs3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float h1(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float vn3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hs3(i), hs3(i + vec3(1, 0, 0)), f.x), mix(hs3(i + vec3(0, 1, 0)), hs3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hs3(i + vec3(0, 0, 1)), hs3(i + vec3(1, 0, 1)), f.x), mix(hs3(i + vec3(0, 1, 1)), hs3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// Bords des cellules de Voronoï (vorE du jeu web) : 1 sur une fissure. Sert au verre écrasé.
float vor_e(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float d2 = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 gg = vec2(float(x), float(y));
			vec2 o = vec2(hs3(vec3(i + gg, 1.3)), hs3(vec3(i + gg, 7.1)));
			float d = length(gg + o - f);
			if (d < d1) {
				d2 = d1;
				d1 = d;
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return 1.0 - smoothstep(0.0, 0.07, d2 - d1);
}

// Toile d'araignée autour de l'impact : q = point - impact (m), R = étendue (m), nr = nombre de
// fissures rayonnantes, sd = graine. Renvoie l'intensité de la fissure ; cell = éclat (secteur,
// anneau) pour les reflets et les trous.
float web(vec2 q, float R, float nr, float sd, out vec2 cell) {
	float r = length(q);
	float a = atan(q.y, q.x) + 3.14159265;
	float sec = a / 6.2831853 * nr;
	float i0 = floor(sec);
	float aw = fwidth(r) * 1.2 + 1e-4;
	float cr = 0.0;
	float lo = -1.0;          // angle du rayon juste avant (pour l'identifiant de l'éclat)
	float ia = i0;
	for (int k = -1; k <= 1; k++) {
		float ii = i0 + float(k);
		float im = mod(ii, nr);
		float th = (ii + 0.15 + 0.7 * h1(im + sd)) / nr * 6.2831853;
		th += sin(r * 23.0 + im * 1.7 + sd) * 0.025;
		float len = R * (0.4 + 0.6 * h1(im * 3.1 + sd * 1.3));
		float da = a - th;
		float dp = r * abs(sin(da));
		float wl = mix(0.0035, 0.0012, clamp(r / max(len, 1e-3), 0.0, 1.0));
		if (cos(da) > 0.0 && r < len) {
			cr = max(cr, 1.0 - smoothstep(wl, wl + aw, dp));
		}
		if (da >= 0.0) {
			ia = im;
		}
	}
	// Cercles brisés : rayon tremblé par secteur, certains morceaux manquent.
	float ring = 0.0;
	float rk = 0.0;
	for (int k = 1; k <= 5; k++) {
		float fk = float(k);
		float rr = R * pow(fk / 5.5, 1.45) * (0.85 + 0.3 * h1(ia * 7.3 + fk * 3.1 + sd));
		if (r > rr) {
			rk = fk;
		}
		if (h1(ia * 5.1 + fk * 1.9 + sd) < 0.72) {
			ring = max(ring, 1.0 - smoothstep(0.0012, 0.0012 + aw, abs(r - rr)));
		}
	}
	cell = vec2(ia, rk);
	cr = max(cr, ring * step(r, R));
	// Cœur écrasé : verre blanchi par une multitude d'éclats.
	float core = 1.0 - smoothstep(R * 0.05, R * 0.14 + 0.01, r);
	return max(cr, core * (0.55 + 0.45 * vor_e(q * 180.0)));
}

void vertex() {
	lpos = VERTEX;
	vec2 dmc = dent_vertex(VERTEX, NORMAL, lpos);
	v_dmg = dmc.x;
	v_crs = dmc.y;
}

void fragment() {
	float dmg = clamp(v_dmg, 0.0, 1.0);
	float occ = clamp((1.0 - COLOR.r) / 0.6, 0.0, 1.0);
	float edge = COLOR.g * 0.25;                      // distance au cadre (m)
	vec3 c = g.rgb;
	float b;
	vec2 p;
	vec4 im;
	float lam = 0.0;
	if (lpos.z > win.x - 0.02) {
		b = brk.x;
		p = lpos.xy;
		im = gi[0];
		lam = 1.0;
	} else if (win.z > 0.5 && lpos.z < win.y + 0.02) {
		b = brk.y;
		p = lpos.xy;
		im = gi[1];
	} else {
		bool lf = lpos.x > 0.0;
		b = lf ? brk.z : brk.w;
		p = lpos.zy;
		im = lf ? gi[2] : gi[3];
	}
	float brkk = 0.0;
	float hol = 0.0;
	vec2 tilt = vec2(0.0);
	if (b > 0.01) {
		vec2 q = p - im.xy;
		vec2 cell;
		float cr;
		float shat = smoothstep(0.84, 0.9, b);
		if (lam > 0.5) {
			// Pare-brise feuilleté : la toile s'étend, puis un trou s'ouvre autour de l'impact.
			float R = mix(0.06, 1.3, smoothstep(0.0, 0.8, b));
			cr = web(q, R, 15.0, im.z, cell);
			// Éclats qui reflètent chacun de travers.
			float fr = step(length(q), R) * smoothstep(0.1, 0.5, b);
			tilt = (vec2(h1(cell.x * 3.7 + cell.y * 11.3 + im.z), h1(cell.x * 5.9 + cell.y * 2.1 + im.z * 1.3)) - 0.5) * 0.16 * fr;
			float hp = shat * (1.0 - cell.y / mix(2.0, 6.0, smoothstep(0.85, 1.0, b)));
			hol = step(h1(cell.x * 1.3 + cell.y * 9.7 + im.z * 0.7) + 0.15, hp) * step(0.04, edge);
		} else {
			// Verre trempé : petite étoile, puis la vitre éclate (liseré d'éclats le long du cadre).
			float R = mix(0.04, 0.3, smoothstep(0.0, 0.8, b));
			cr = web(q, R, 9.0, im.z, cell) * (1.0 - shat);
			float rim = 0.015 + 0.05 * vn3(vec3(p * 9.0, im.z));
			hol = shat * step(rim, edge);
			// Restes : verre émietté en petits cubes, blanchi.
			cr = max(cr, shat * (1.0 - hol) * (0.5 + 0.5 * vor_e(p * 70.0)));
		}
		vec3 gc = mix(c, vec3(0.78, 0.8, 0.82), cr * 0.85);
		gc = mix(gc, vec3(0.6, 0.62, 0.64), b * 0.18);
		c = mix(gc, vec3(0.012, 0.012, 0.014), hol);
		brkk = max(cr * 0.8, hol);
	}
	float yl = l2.x;
	float yh = l2.y;
	float dn = vn3(lpos * vec3(3.0, 7.0, 3.0)) * 0.6 + vn3(lpos * 13.0) * 0.4;
	float low = 1.0 - smoothstep(yl, yl + (yh - yl) * 1.35, lpos.y);
	float gd = clamp(dirt * (low * 1.5 + 0.22) * (0.5 + 0.9 * dn) - 0.12, 0.0, 1.0) * 0.4;
	if (hq && dirt > 0.05) {
		float lv = 1.0 - smoothstep(yl, yl + (yh - yl) * (0.45 + dirt * 2.0), lpos.y);
		float sp = smoothstep(0.56, 0.63, vn3(lpos * vec3(11.0, 17.0, 11.0)) * 0.7 + vn3(lpos * 37.0) * 0.45);
		float dr = smoothstep(0.62, 0.7, vn3(lpos * vec3(28.0, 2.2, 28.0))) * step(lpos.y, yl + (yh - yl) * 1.1);
		gd = max(gd, clamp(dirt * 1.9 - 0.1, 0.0, 1.0) * max(sp, dr * 0.8) * lv * 0.65);
	}
	gd *= 1.0 - hol;
	c = mix(c, vec3(0.3, 0.23, 0.15), gd * 0.9);
	c = mix(c, vec3(0.3, 0.28, 0.26), dmg * 0.3 * (1.0 - hol));
	if (dot(tilt, tilt) > 0.0) {
		NORMAL = normalize(NORMAL + vec3(tilt, 0.0));
	}
	float dl = 1.0 - occ * 0.3;
	ALBEDO = c * mix(vec3(1.0), vec3(0.0232, 0.0185, 0.016), burn) * dl;
	AO = clamp((1.0 - occ * 0.85) / dl, 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.0;
	METALLIC = mix(0.25, 0.0, max(gd, hol));
	ROUGHNESS = mix(mix(g.w, 0.85, brkk), 0.95, gd);
	SPECULAR = 0.5 * (1.0 - hol);
	if (env_k > 0.0) {
		// Faux reflets (rendu sans sonde) : la vitre sombre reflète le ciel, de plus en plus en rasant ;
		// moins quand elle est brisée, sale ou brûlée.
		float gl = (1.0 - hol) * (1.0 - gd * 1.5) * (1.0 - brkk * 0.6) * (1.0 - burn);
		vec3 rc = car_env(NORMAL, VIEW, INV_VIEW_MATRIX, mix(g.w, 0.85, brkk) * 3.0);
		EMISSION = rc * car_fresnel(NORMAL, VIEW, 0.07) * ENV_GAIN * 1.5 * clamp(gl, 0.0, 1.0) * env_k;
	}
#ifdef GLASS_XQ
	float fr = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	ALPHA = clamp(mix(0.46, 0.95, fr) + brkk * 0.5 + gd * 0.4, 0.0, 1.0) * (1.0 - hol);
#endif
}
