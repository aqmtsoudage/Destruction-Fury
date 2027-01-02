// Sol de l'arène Alaska : neige et glace. Remplace shaders/ground.gdshader pour cette seule arène, avec les mêmes
// textures (peinture de tools/gen_ground.py paint_alaska, traces du match de scripts/arena/ground_marks.gd).
// - ground_rt : R rugosité, G glace vive (0 neige, 1 glace), B ombre de contact (pied des rochers, des sapins, de la
//   barrière, creux du ravin) ;
// - neige : croûte et grain d'un scan (inc/sable.gdshaderinc, image neige ; Low et Textures « Simples » : grain calculé),
//   plaques tassées et neige meuble (macro.webp), croûte de vent en relief (High et plus), ombres bleutées
//   dans les creux, éclats cristallins qui
//   s'allument et s'éteignent avec le déplacement de la caméra (Standard et plus) ;
// - glace : sombre et lisse, reflet du ciel selon l'angle (Fresnel), chemin de Lune étiré par le petit relief,
//   reflet de l'aurore (Standard et plus) ;
// - nappes des projecteurs peintes (pools) quand les vraies lampes n'existent pas (Low et Standard) ;
// - traces : rut_tex est la carte de profondeur que lit aussi la physique (GroundMarks.rut_at, 1 octet = 1 mm,
//   8 px/m) : le creux dessiné est celui où les roues s'enfoncent. Low : fond tassé bleuté, parois ombrées par la
//   pente ; Standard et au-delà : parallaxe courte en plus (rut_steps couches, coupée entre 18 et 26 m).
// Mêmes formules que le bloc « neige » du sol dans docs/index.html.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/aurora.gdshaderinc"
#include "res://shaders/inc/alaska_ice.gdshaderinc"

uniform sampler2D cliff_color : filter_linear_mipmap, repeat_enable;
uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_rt : filter_linear_mipmap, repeat_disable;
uniform sampler2D rut_tex : filter_linear, repeat_disable;            // profondeur des traces (1 = 255 mm)
uniform sampler2D rut_lo : filter_nearest, repeat_disable;            // cases de 16 pixels : > 0 là où une trace existe ou passe à côté
uniform int rut_steps = 0;                    // couches de parallaxe (0 : Low)
uniform vec2 g_origin = vec2(102.0, 80.0);
uniform vec2 g_size = vec2(204.0, 160.0);
uniform bool hq = true;
uniform int q_lv = 3;                         // niveau graphique (0 Low à 3 xHigh)
uniform vec3 moon_dir = vec3(0.5, 0.47, 0.73);
uniform vec3 moon_col = vec3(0.80, 0.87, 1.0);        // couleurs affichées
uniform vec3 sky_lo = vec3(0.30, 0.34, 0.52);         // ciel reflété par la glace : près de l'horizon
uniform vec3 sky_hi = vec3(0.06, 0.10, 0.26);         // et vers le zénith
uniform vec3 shade_tint = vec3(0.50, 0.62, 0.90);     // teinte des ombres de contact
uniform float aurora_k = 1.0;
// Les lumières du jeu sont réglées pour que les voitures restent lisibles la nuit ; à leur échelle, une neige d'albédo
// réel sortirait brûlée. snow_k ramène la neige et la glace à leur valeur de nuit (même facteur sur les objets du
// décor : SNOW_LIT de tools/gen_alaska.py, snow_k de shaders/alaska_tree.gdshader).
uniform float snow_k = 0.32;
uniform bool depth_enabled = false;
uniform float fresh = 0.0;                    // neige fraîche des chutes de neige (Weather.snow) : elle recouvre la glace et les traces
uniform float pool_k = 0.0;                   // nappes peintes des projecteurs (0 quand les vraies lampes éclairent)
uniform vec4 pools[6];                        // x, z, rayon, force
uniform bool pbr = false;                     // image de neige chargée (réglage Textures, Standard et plus)
global uniform vec4 df_sky;                   // y : temps · w : exposition

const float RPX = 8.0;                        // pixels par mètre de rut_tex
const float DMAX = 0.16;                      // creux le plus profond (m)

#include "res://shaders/inc/alaska_bank.gdshaderinc"

varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
// Aux grandes coordonnées de la grille des cristaux, le sinus rend le tirage dépendant du pilote.
float crystal_hash(vec2 cell) {
	vec3 q = fract(cell.xyx * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
// Bruit de valeur et ses deux dérivées (x : valeur ; yz : pente).
vec3 vn2d(vec2 p) {
	vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f), du = 6.0 * f * (1.0 - f);
	float a = hs2(i), b = hs2(i + vec2(1.0, 0.0)), c = hs2(i + vec2(0.0, 1.0)), d = hs2(i + vec2(1.0, 1.0)), k = a - b - c + d;
	return vec3(a + (b - a) * u.x + (c - a) * u.y + k * u.x * u.y, du * vec2(b - a + k * u.y, c - a + k * u.x));
}
#include "res://shaders/inc/sable.gdshaderinc"
float rut(vec2 q) { return texture(rut_tex, (q + g_origin) / g_size).r * 0.255; }
// Neige projetée sur les côtés. Estimation du volume déplacé dans un voisinage
// de 64 cm. Le bourrelet s'efface en même temps que le sillon dont il provient.
vec4 snow_banks(vec2 p) {
	vec2 e = vec2(0.32, 0.0);
	return vec4(rut(p + e), rut(p - e), rut(p + e.yx), rut(p - e.yx));
}
// Recherche du premier relief au-dessus du sol. Sous le plan, la parallaxe
// habituelle continue de lire le profil en U, largeur de pneu comprise.
vec2 snow_edge(vec2 p, vec2 ray, float detail, out float rim) {
	rim = 0.0;
	vec4 banks = snow_banks(p);
	if (dot(banks, vec4(1.0)) < 0.001) return p;
	float lump = vn2(p * 4.6 + 37.0);
	float crumb = vn2(p * 13.0 + 51.0);
	float clump = max(0.0, 0.14 + 0.74 * lump + 0.37 * (crumb - 0.5)) * detail;
	vec2 inward = vec2(banks.x - banks.y, banks.z - banks.w);
	float amount = length(inward);
	float taper = smoothstep(0.0, 0.095 + 0.035 * (1.0 - lump), amount);
	inward /= max(0.009, amount);
	vec2 base = p + inward * ((lump - 0.5) * 0.11 + (crumb - 0.5) * 0.055) * detail * taper;
	// Un seul voisin par couche dans la direction du sillon.
	vec2 toward = inward * (0.22 + 0.17 * lump);
	float top = 0.125;
	float gap = top;
	for (int i = 1; i <= 5; i++) {
		float h = 0.025 * float(5 - i);
		vec2 q = base - ray * h;
		float d = rut(q);
		float supply = max(0.0, rut(q + toward) - d);
		float delta = h - min(0.12, supply * clump * taper) * (1.0 - smoothstep(0.0, 0.058, d));
		if (delta <= 0.0) {
			rim = mix(top, h, gap / max(gap - delta, 0.00001));
			break;
		}
		top = h;
		gap = delta;
	}
	return base - ray * rim;
}
// Pente du bourrelet en coordonnées du sol, bornée à la silhouette.
vec2 snow_slope(vec2 dx, vec2 dy, float h) {
	float det = dx.x * dy.y - dx.y * dy.x;
	vec2 g = (vec2(dy.y, -dy.x) * dFdx(h) + vec2(-dx.y, dx.x) * dFdy(h)) * sign(det);
	return g / max(max(abs(det), 0.0000001), length(g) * 0.85);
}
// Diffusion approchée. Les parois cachent le bas du ciel. La lumière
// traversant une lèvre de poudre ressort plus froide du côté opposé.
vec3 snow_light(vec3 up, vec3 eye, vec3 moon, float dusk, float depth, float rim, float wall, float shade) {
	vec3 key = mix(moon, normalize(vec3(-0.8, 0.22, -0.6)), dusk);
	float hollow = smoothstep(0.0, 0.14, depth);
	float visibility = clamp(1.0 - 0.46 * hollow - 0.19 * wall - 0.36 * shade, 0.09, 1.0);
	vec3 sky = vec3(visibility) / (vec3(1.0) - vec3(0.49, 0.67, 0.86) * (1.0 - visibility));
	float light = dot(up, key);
	float wrap = smoothstep(-0.45, 0.68, light);
	float forward = pow(max(0.0, dot(-eye, key)), 4.0);
	float thin = smoothstep(0.0, 0.064, rim);
	vec3 cold = vec3(0.62, 0.76, 1.04);
	vec3 warm = mix(vec3(1.1, 1.16, 1.28), vec3(1.66, 1.32, 1.01), dusk);
	vec3 direct = mix(cold, warm, wrap * visibility);
	return sky * (direct * (0.94 + 0.28 * forward) + thin * (0.11 + 0.52 * wrap + 0.36 * forward) * warm);
}
// Microfacettes immobiles. Le reflet change avec le demi-vecteur lumière/œil.
// La taille projetée limite les scintillements au loin.
float snow_flash(vec2 p, vec3 eye, vec3 key, float px) {
	vec2 g = p * 17.0;
	vec2 cell = floor(g);
	float h = crystal_hash(cell);
	if (h < 0.25) return 0.0;
	vec2 rnd = vec2(crystal_hash(cell + 3.1), crystal_hash(cell + 8.7)) - 0.5;
	vec2 f = fract(g) - 0.5 - rnd * 0.5;
	float width = clamp(px * 15.0, 0.085, 0.25);
	float dot_k = max(0.0, 1.0 - dot(f, f) / (width * width));
	vec3 facet = normalize(vec3(rnd.x, 0.54, rnd.y));
	float angle = max(0.0, dot(facet, normalize(eye + key)));
	return dot_k * smoothstep(0.921, 0.997, angle) * (1.0 - smoothstep(0.017, 0.045, px));
}
// Neige vierge ondulée à deux échelles. Les mottes sont plus franches
// au contact des roues et disparaissent sous le pixel.
vec3 snow_powder(vec2 p, float px, float wall, float rim, float depth) {
	float k = 1.0 - smoothstep(0.0, 0.075, depth);
	vec3 m = vn2d(p * vec2(0.71, 1.13) + 60.0);
	vec3 b = vn2d(p * vec2(2.4, 3.8) + m.x * 0.55);
	vec2 slope = m.yz * vec2(0.094, 0.15) + b.yz * vec2(0.048, 0.076);
	float fine = 1.0 - smoothstep(0.017, 0.05, px);
	if (fine > 0.0) {
		float rough = clamp(0.64 * wall + 10.0 * rim, 0.0, 1.0);
		slope += vn2d(p * 14.0 + 2.0).yz * (0.051 + rough * 0.48) * fine;
	}
	float dust = 0.0;
	if (px < 0.023) {
		dust = (crystal_hash(floor(p * 68.0)) - 0.5) * (1.0 - smoothstep(0.008, 0.023, px));
	}
	return vec3(slope * k * (1.0 - smoothstep(0.08, 0.28, px)), dust);
}
vec3 lin_srgb(vec3 c) {
	c = max(c, vec3(0.0));
	return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}
vec3 srgb_lin(vec3 c) {
	return mix(pow(c * 0.9478672986 + 0.0521327014, vec3(2.4)), c * 0.0773993808, vec3(lessThanEqual(c, vec3(0.04045))));
}

float deck_surface(vec3 p, float px, float cover, float track, float rock, float ice, bool detail, inout vec3 c, inout vec2 slope) {
	// Strates et suintements gelés des parois. Le torrent garde la matière de glace du lac.
	if (detail && rock > 0.02 && p.z < -19.0 && p.x > 54.0) {
		float u = p.z + p.x * 0.64;
		vec2 uv = vec2(u, -p.y + 0.49 * sin(u * 0.73)) / 9.7;
		float face = texture(cliff_color, uv).g - 0.69;
		float seam = p.y * 1.8 + vn2(p.xz * 0.45) + u * 0.25 + 1.5 * face;
		float bed = vn2(vec2(u * 0.36, seam * 3.2));
		float glaze = smoothstep(0.58, 0.94, vn2(vec2(u * 1.84 + face, p.y * 0.1)) + face);
		vec3 cliff = c * clamp(0.76 + 0.35 * bed + 2.45 * face, 0.29, 1.6);
		c = mix(c, mix(cliff, vec3(0.17, 0.36, 0.54) * (0.6 + bed), glaze * 0.64), rock);
	}
vec2 d = abs(p.xz - vec2(94.2, 6.0));
	if (d.x >= 6.4 || d.y >= 9.5) {
		return 0.0;
	}
	// Même pas que gen_ground. Filtre des joints au loin, poudrerie conservée aux rives.
	float board = p.z / 0.3;
	float joint = fract(board) - 0.5;
	float wear = fract(sin(floor(board) * 13.78) * 347.67);
	float wood = (1.0 - smoothstep(5.85, 6.4, d.x)) * (1.0 - smoothstep(9.0, 9.5, d.y));
	float dust = vn2(p.xz * vec2(0.86, 0.41)) + 0.31 * smoothstep(4.5, 6.4, d.x);
	wood *= (1.0 - 0.92 * cover) * (1.0 - ice) * (1.0 - 0.9 * smoothstep(0.53, 0.91, dust));
	float near_k = 1.0 - smoothstep(0.065, 0.24, px);
	float gap = smoothstep(0.425 - px, 0.5 + px, abs(joint)) * near_k;
	float line = 0.73 + 0.41 * mix(0.5, wear, near_k) - 0.7 * gap;
	if (detail && px < 0.12) {
		float fibre = p.z * 96.0 + wear * 5.0 + sin(p.x * 2.5 + p.z * 7.0);
		float nail = length(vec2((fract((p.x - 88.36) / 2.3 + 0.5) - 0.5) * 2.3, joint * 0.3));
		line += (1.0 - smoothstep(0.012, 0.05, px)) * (0.13 * sin(fibre) - 0.57 * (1.0 - smoothstep(0.014, 0.029, nail)));
		slope.y -= sign(joint) * gap * wood * 0.23;
	}
	vec3 oak = vec3(0.52, 0.34, 0.222) * line * (1.0 - 0.34 * track);
	c = mix(c, oak, wood * 0.91);
	return wood;
}

void fragment() {
	float gb = hq ? 0.0 : 0.585;
	// Traces creusées : neige intacte (carte grossière à 0) sans aucune lecture de profondeur ; sinon parallaxe
	// courte (le rayon descend dans le creux jusqu'à toucher son fond ou sa paroi), puis pente du creux.
	vec2 p0 = wp.xz;
	vec2 p = p0;
	vec2 ddx = dFdx(p0), ddy = dFdy(p0);
	vec3 cv = wp - CAMERA_POSITION_WORLD;
	float dcam = length(cv);
	float rd = 0.0, rim = 0.0;
	float px = max(length(ddx), length(ddy));
	bool powder = q_lv >= 2 && !sab_leger;
	float detail = powder ? 1.0 - smoothstep(10.0, 19.0, dcam) : 0.0;
	vec2 rg = vec2(0.0);
	if (texture(rut_lo, (p0 + g_origin) / g_size).r > 0.0) {
		if (detail > 0.0 && rut_steps > 0) {
			vec2 ray = cv.xz / max(-cv.y, 0.34 * dcam) * smoothstep(0.80, 0.96, wn.y);
			p = snow_edge(p, ray, detail, rim);
		}
		vec2 start = p;
		rd = rut(p);
		if (rim <= 0.0 && rut_steps > 0 && rd > 0.002 && dcam < 26.0) {
			vec3 v = cv / dcam;
			vec2 off = v.xz / max(-v.y, 0.07) * (1.0 - smoothstep(18.0, 26.0, dcam)) * smoothstep(0.8, 0.96, wn.y);
			float dl = DMAX / float(rut_steps);
			float l = 0.0, pl = 0.0, pd = rd, dd = rd;
			for (int i = 0; i < 20; i++) {
				if (i >= rut_steps) break;
				l += dl;
				dd = rut(start + off * l);
				if (l >= dd) break;
				pl = l;
				pd = dd;
			}
			float a = pd - pl, b = l - dd;
			p = start + off * mix(pl, l, clamp(a / max(a + b, 0.00001), 0.0, 1.0));
			rd = rut(p);
		}
		float e = 1.5 / RPX;
		rg = vec2(rut(p + vec2(e, 0.0)) - rut(p - vec2(e, 0.0)), rut(p + vec2(0.0, e)) - rut(p - vec2(0.0, e))) / (2.0 * e);
	}
	vec2 rim_slope = snow_slope(ddx, ddy, rim);
	vec2 uvg = (p + g_origin) / g_size;
	vec2 gdx = ddx / g_size, gdy = ddy / g_size;
	vec3 c = srgb_lin(textureGrad(ground_col, uvg, gdx * exp2(gb), gdy * exp2(gb)).rgb);
	vec4 rt = textureGrad(ground_rt, uvg, gdx, gdy);
	// Neige fraîche : en plaques d'abord, puis partout ; la glace vive ne garde que des fenêtres.
	float fr_k = 0.0;
	if (fresh > 0.0) {
		fr_k = smoothstep(0.0, 1.0, fresh * 1.6 - 0.6 * vn2(wp.xz * 0.07 + 5.0));
	}
	float ice = rt.g * (1.0 - 0.72 * fr_k);
	// Parois du gouffre : roche en strates, glace bleue vers le fond, neige retenue sur les replats.
	float steep = 1.0 - normalize(wn).y;
	float rock = smoothstep(0.42, 0.62, steep + (vn2(wp.xz * 0.9 + wp.y * 0.7) - 0.5) * 0.22);
	ice *= 1.0 - rock;
	float dist = length(VERTEX);
	float near = 1.0 - smoothstep(14.0, 56.0, dist);
	vec2 pg = p0;                             // coordonnées monde fixes, indépendantes de la parallaxe des traces
	float g2 = 0.5, grain = 0.5;
	vec2 sn_n = vec2(0.0);
	if (pbr) {
		// Neige en relief (scan) : la roue la tasse, la glace et la roche n'en ont pas ; creux à l'ombre bleue, jamais grise.
		float ks = (1.0 - ice) * (1.0 - rock) * (1.0 - 0.45 * fr_k) * (1.0 - 0.85 * smoothstep(0.0, 0.03, rd));
		float sab_bl = 0.0;
		if (macro_on > 0.5) {
			// Plaques tassées par le vent et neige meuble.
			vec2 mq = sab_mac(p);
			sab_bl = smoothstep(-0.1, 0.1, mq.x - mq.y);
			c *= 1.0 + 0.14 * mq.x * (1.0 - ice);
			ks *= 1.0 - 0.5 * smoothstep(-0.05, 0.25, mq.y);
		}
		if (ks > 0.01) {
			vec4 sb = sab_leger ? sable_leger(p, dcam, ks, ddx, ddy, sab_bl) : sable(p, cv, ks, ddx, ddy, moon_dir);
			sn_n = sb.xy * 0.85;
			grain = clamp(0.5 + sb.z * 1.1, 0.0, 1.0);
			g2 = grain;
			c *= (1.0 + 0.36 * sb.z) * mix(vec3(1.0), vec3(0.6, 0.7, 0.9), sb.w * 0.35);
		}
	} else {
		// Grain calculé : fin (cristaux) et moyen (croûte soufflée), seulement près de la caméra.
		g2 = vn2(p * 21.0 + 5.0);
		grain = vn2(p * 6.3) * 0.55 + g2 * 0.45;
		c *= mix(1.0, 0.88 + 0.24 * grain, near * (1.0 - ice) * 0.8);
	}
	if (!(pbr && sab_leger)) {                // téléphones : macro.webp donne déjà cette variation
		c *= mix(1.0, 0.93 + 0.14 * vn2(p * 1.1 + 9.0), 1.0 - ice);
	}
	// Croûte de vent (High et au-delà) : longues congères et crêtes vives couchées dans le vent d'ouest. La pente va à
	// la normale : la Lune et le crépuscule éclairent chacun leur versant. Chaque octave s'efface avant de passer sous
	// le pixel ; la neige fraîche et les traces la lissent.
	float crk = 0.0;
	vec2 cg = vec2(0.0);
	if (q_lv >= 2) {
		float ck = (1.0 - detail) * (1.0 - ice) * (1.0 - rock) * (1.0 - 0.7 * fr_k) * (1.0 - smoothstep(0.0, 0.015, rd));
		if (ck > 0.01) {
			// Par plaques, et les crêtes serpentent.
			ck *= 0.35 + 0.65 * smoothstep(0.3, 0.7, vn2(p * 0.045 + 21.0));
			vec3 wv = vn2d(p * 0.05 + 13.0);
			vec2 q = vec2(p.x + 0.17 * p.y, p.y - 0.17 * p.x + (wv.x - 0.5) * 3.0);
			float fz = max(abs(ddx.y - 0.17 * ddx.x), abs(ddy.y - 0.17 * ddy.x));
			float ka = ck * (1.0 - smoothstep(0.1, 0.28, fz * 0.8)), kn = 1.0 - smoothstep(0.1, 0.28, fz * 2.7), kb = ck * kn;
			if (ka > 0.004) {
				vec3 a = vn2d(q * vec2(0.19, 0.8) + 3.0);
				float ra = 1.0 - abs(2.0 * a.x - 1.0);
				float h = ra * ra * ka;
				vec2 g = a.yz * vec2(0.19, 0.8) * (a.x > 0.5 ? -2.0 : 2.0) * 2.0 * ra * ka * 0.15;
				if (kb > 0.004) {
					vec3 b = vn2d(q * vec2(0.47, 2.7) + 7.0);
					h = h * mix(1.0, 0.65, kn) + (1.0 - abs(2.0 * b.x - 1.0)) * 0.35 * kb;
					g += b.yz * vec2(0.47, 2.7) * (b.x > 0.5 ? -2.0 : 2.0) * kb * 0.04;
				}
				cg = vec2(g.x - 0.17 * g.y, 0.17 * g.x + g.y) + g.y * wv.yz * 0.15;
				crk = h;
				c *= 1.0 + (h - 0.3 * ka) * 0.12;
			}
		}
	}
	// Ombres de contact : bleutées, jamais grises.
	c *= mix(vec3(1.0), shade_tint, rt.b * 0.85 * (1.0 - 0.55 * fr_k));
	c = mix(c, vec3(0.77, 0.81, 0.89), fr_k * 0.62);
	// Légère teinte froide de la neige, sans modifier la glace ni la roche.
	c *= mix(vec3(1.0), vec3(0.97, 1.0, 1.06), (1.0 - ice) * (1.0 - rock) * 0.55);
	// Les pentes larges portent la lumière, indépendamment du détail du scan.
	float snow_mask = (1.0 - ice) * (1.0 - rock);
	float wall = smoothstep(0.04, 0.4, length(rg));
	if (powder && snow_mask > 0.01) {
		vec3 slopes = snow_powder(pg, px, wall, rim, rd);
		cg = cg * 0.32 + (slopes.xy + rim_slope) * snow_mask;
		float dusk = smoothstep(0.12, 0.26, sky_lo.x);
		vec2 tilt = rg * 1.6 - cg;
		vec3 up = normalize(wn + vec3(tilt.x, 0.0, tilt.y));
		vec3 flux = snow_light(up, -normalize(cv), normalize(moon_dir), dusk, rd, rim, wall, rt.b);
		c = mix(c, vec3(0.94, 0.96, 1.0), 0.42 * dusk * snow_mask * (1.0 - rt.b));
		c *= mix(vec3(1.0), flux * (1.0 + 0.21 * slopes.z), snow_mask);
	}
	// La teinte tassée et les bords s'effacent avec le creux que recouvre la neige fraîche.
	float track_snow = (1.0 - ice) * (1.0 - rock);
	float tk = smoothstep(0.002, 0.13, rd);
	float wall_k = smoothstep(0.04, 0.4, length(rg));
	c *= mix(vec3(1.0), vec3(0.64, 0.76, 0.93), tk * track_snow);
	c *= 1.0 - 0.34 * wall_k * track_snow;
	c = mix(c, vec3(0.8, 0.86, 0.96), 0.16 * wall_k * (1.0 - smoothstep(0.004, 0.045, rd)) * track_snow);
	if (rock > 0.001) {
		float st = vn2(vec2(wp.y * 1.3 + vn2(wp.xz * 0.11) * 3.0, dot(wp.xz, vec2(0.06, 0.035))));
		// mêmes tons que les rochers du décor (ROCK_C de tools/gen_alaska.py), divisés par snow_k comme toute la matière
		vec3 rk = mix(vec3(0.29, 0.275, 0.314), vec3(0.408, 0.376, 0.392), st) * (0.82 + 0.26 * vn2(wp.xz * 0.8 + wp.y * 0.6));
		rk = mix(rk, vec3(0.30, 0.47, 0.62), smoothstep(-4.0, -15.0, wp.y) * (0.35 + 0.5 * vn2(vec2(dot(wp.xz, vec2(0.7, 0.4)), wp.y * 0.12))));
		c = mix(c, srgb_lin(rk) / snow_k, rock);
	}
	vec3 ice_detail = vec3(0.0);
	if (depth_enabled && ice > 0.02) {
		vec3 sheet = ice_layers(wp.xz, normalize(CAMERA_POSITION_WORLD - wp), 0.0, ice_detail);
		c = mix(c, sheet * sheet, 0.72 * ice);
		cg -= ice_detail.xy * ice;
	}
	float wood_k = deck_surface(wp, px, fr_k, tk, rock, ice, depth_enabled, c, cg);
	vec3 cd = lin_srgb(c);                  // couleur affichée de la matière, pour les lumières ajoutées
	c *= snow_k;
	ALBEDO = df_out(c);
	float rf = rt.r;
	rf = mix(rf, clamp(rf - 0.16 + 0.3 * g2, 0.3, 1.0), near * (1.0 - ice)) - 0.14 * smoothstep(0.35, 0.8, crk);
	if (depth_enabled) {
		rf = mix(rf, 0.14 + 0.38 * ice_detail.z, ice);
	}
	ROUGHNESS = mix(rf, 0.59, wood_k);
	METALLIC = 0.0;
	SPECULAR = mix(0.35, 0.6, ice);

	// Relief : carte de bosses (5 cm pour toute l'échelle), comme shaders/ground.gdshader, plus le grain et la
	// pente des traces (renforcée en Low, où la parallaxe manque).
	vec2 dstx = gdx, dsty = gdy;
	float gh = pbr ? 0.0 : grain * near * (1.0 - ice);
	float rgk = rut_steps > 0 ? 1.5 : 2.2;
	float hll = 0.05 * textureGrad(ground_bump, uvg, gdx, gdy).r;
	float dbx = 0.05 * textureGrad(ground_bump, uvg + dstx, gdx, gdy).r - hll + dFdx(gh) * (hq ? 0.02 : 0.012) - dot(rg, ddx) * rgk + dot(cg, ddx);
	float dby = 0.05 * textureGrad(ground_bump, uvg + dsty, gdx, gdy).r - hll + dFdy(gh) * (hq ? 0.02 : 0.012) - dot(rg, ddy) * rgk + dot(cg, ddy);
	vec3 n = normalize(NORMAL);
	vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float fdet = dot(sx, r1);
	vec3 grad = sign(fdet) * (dbx * r1 + dby * r2);
	n = normalize(normalize(abs(fdet) * n - grad) + (VIEW_MATRIX * vec4(sn_n.x, 0.0, sn_n.y, 0.0)).xyz);
	NORMAL = n;

	// Lumières affichées (ajoutées telles quelles : df_untonemap).
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - wp);
	vec3 md = normalize(moon_dir);
	vec3 rw = reflect(-vw, nw);
	vec3 em = vec3(0.0);
	float ndv = clamp(dot(nw, vw), 0.0, 1.0);
	float fr = pow(1.0 - ndv, 4.0);
	// Glace : reflet du ciel et de l'aurore, chemin de Lune.
	if (ice > 0.02) {
		vec3 sk = mix(sky_lo, sky_hi, smoothstep(0.0, 0.6, rw.y));
		if (q_lv >= 1 && aurora_k > 0.0) {
			sk += ak_aurora(normalize(vec3(rw.x, abs(rw.y) + 0.02, rw.z)), df_sky.y) * aurora_k * 0.8;
		}
		if (depth_enabled) { sk = ice_sky(sk, wp, rw, ice_detail.z); }
		float lobe = pow(max(dot(rw, md), 0.0), 380.0) * 1.1 + pow(max(dot(rw, md), 0.0), 40.0) * 0.1;
		em += (sk * (0.05 + 0.75 * fr) + moon_col * lobe) * ice;
	}
	// Neige : lueur rasante de la Lune sur la croûte, éclats cristallins près de la caméra.
	float sn = (1.0 - ice) * (1.0 - rock);
	em += moon_col * pow(max(dot(rw, md), 0.0), 14.0) * 0.08 * sn * (0.5 + grain);
	float footprint = px * 58.0;
	if (powder && sn > 0.05 && px < 0.045) {
		float dusk = smoothstep(0.12, 0.26, sky_lo.x);
		vec3 key = mix(md, normalize(vec3(-0.8, 0.22, -0.6)), dusk);
		float flash = snow_flash(pg, vw, key, px);
		em += mix(moon_col, vec3(1.0, 0.92, 0.79), dusk) * flash * 2.4 * sn * (1.0 - 0.85 * smoothstep(0.0, 0.09, rd)) * (1.0 - rt.b);
	}
	if (q_lv >= 1 && sn > 0.05 && dist < 34.0 && footprint < 1.5) {
		vec2 cell = floor(pg * 58.0);
		float h = crystal_hash(cell);
		if (h > 0.93) {
			vec3 fn = normalize(vec3(crystal_hash(cell + 3.1) - 0.5, 0.45, crystal_hash(cell + 8.7) - 0.5));
			float s = pow(max(dot(reflect(-vw, fn), md), 0.0), 64.0);
			s *= 1.0 - smoothstep(0.75, 1.5, footprint);
			em += moon_col * s * 2.4 * sn * (1.0 - smoothstep(16.0, 34.0, dist)) * step(0.5, max(dot(nw, md), 0.0) + 0.5);
		}
	}
	// Nappes des projecteurs (Low et Standard) : blanches, plus fortes au centre.
	if (pool_k > 0.0) {
		float pl = 0.0;
		for (int i = 0; i < 6; i++) {
			float t = 1.0 - smoothstep(0.0, pools[i].z, length(p - pools[i].xy));
			pl += t * t * pools[i].w;
		}
		em += cd * vec3(0.97, 0.98, 1.0) * min(pl, 1.25) * 0.3 * pool_k;
	}
	// À la lisière, le pied reçoit la même lumière diffuse que le talus.
	// Conserver la profondeur, les lèvres et les ombres des ornières.
	if (UV2.x > 0.0 && sn > 0.0) {
		float detail = 1.0 - smoothstep(25.0, 58.0, dist);
		vec3 texel = detail > 0.0 ? texture(bank_tex, bank_uv(wp)).rgb : vec3(0.5);
		vec4 foot = bank_powder(texel, UV2.x, smoothstep(0.12, 0.26, sky_lo.x), detail);
		float k = foot.a * sn * (1.0 - smoothstep(0.0, 0.035, rd)) * (1.0 - wall);
		ALBEDO *= 1.0 - k;
		SPECULAR *= 1.0 - k;
		em = mix(em, foot.rgb, k);
	}
	EMISSION = df_out(df_untonemap(min(em, vec3(0.95)), df_sky.w));
}
