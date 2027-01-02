// Lointain de l'arène Alaska (scripts/arena/alaska_decor.gd, données de tools/gen_alaska.py) : vallée, lac gelé,
// glacier, montagnes, sapins des alentours, chalets de la station. Tout est calculé en couleur affichée, sans les
// lumières du moteur : même image dans Godot et dans le jeu web (AKF dans docs/index.html), scan de roche sur ordinateur
// en High et xHigh. COLOR.a : ombre portée de la Lune (calculée) ; UV.x : dernier soleil du crépuscule sur les hauteurs
// (calculé), ou fondu de la croûte pour la matière 1 ; UV.y : matière. 0 terrain, 1 congère : neige ou roche selon la pente (COLOR.r : penchant
// pour la roche, g : teinte de la neige, b : ombre du sous-bois) ; 2 glace du lac ; 3 glacier ; 4 sapin ;
// 5 construction ; 6 fenêtre allumée (pour 2 à 6, COLOR.rgb est la couleur de la matière) ; 7 glace fragile du lac,
// derrière la rubalise (COLOR.r : distance à la rubalise, 16 m ; g : 1 au large, 0 où elle rejoint le lac ; b : rive).
// Matière 8 : cascade. 9, 10 et 11 : bois, moellon et neige des bâtiments.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/aurora.gdshaderinc"
#include "res://shaders/inc/alaska_ice.gdshaderinc"

uniform vec3 moon_dir = vec3(0.5, 0.47, 0.73);
uniform vec3 amb_sky = vec3(0.33, 0.40, 0.62);        // lumière du ciel sur une face tournée vers le haut
uniform vec3 amb_gnd = vec3(0.22, 0.25, 0.40);        // et vers le bas (rebond de la neige)
uniform vec3 moon_c = vec3(0.26, 0.30, 0.38);
uniform vec3 twi_c = vec3(0.62, 0.27, 0.25);          // alpenglow (nul en pleine nuit)
uniform vec3 aur_c = vec3(0.0);                       // lueur verte de l'aurore (nuit)
uniform vec3 haze = vec3(0.439, 0.455, 0.627);
uniform float haze_k = 0.0011;
uniform float aurora_k = 1.0;
uniform float fresh = 0.0;                            // neige fraîche (Weather.snow) : roche, glace et sapins blanchissent
uniform int q_lv = 3;
uniform sampler2D ice_tex : filter_linear_mipmap_anisotropic, repeat_enable;      // fissures de la glace fragile (alaska_glace.webp)
uniform bool scan_rock = false;
uniform sampler2D cliff_color : filter_linear_mipmap, repeat_enable;
#include "res://shaders/inc/alaska_bank.gdshaderinc"
varying float v_foot;
uniform float sway = 0.0;                             // sapins : branches que le vent fait à peine bouger (0 : immobile)
global uniform vec4 df_sky;

varying vec3 v_w;
varying vec3 v_n;
varying float v_tw;
varying float v_vm;
varying flat float v_mat;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	if (sway > 0.0) {
		// Même mouvement que shaders/alaska_tree.gdshader.
		vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float r = length(VERTEX.xz);
		float ph = o.x * 0.37 + o.z * 0.23 + VERTEX.y * 0.5;
		float k = sway * r * 0.014 * smoothstep(1.0, 6.0, VERTEX.y + 2.0);
		VERTEX.y += sin(TIME * 1.3 + ph + r * 1.7) * k;
		VERTEX.xz += vec2(sin(TIME * 0.8 + ph), cos(TIME * 0.67 + ph * 1.3)) * k * 0.6 + vec2(sin(TIME * 0.5 + o.x * 0.1), 0.0) * VERTEX.y * 0.0016 * sway;
	}
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_tw = UV.x;
	v_mat = UV.y;
	v_vm = COLOR.a;
	v_foot = 0.0;
	if (UV.y == 1.0) {
		float code = floor(COLOR.g * 255.0 + 0.5);
		v_foot = floor(code / 16.0) / 15.0;
		COLOR.g = mod(code, 16.0) / 15.0;
	}
}

void fragment() {
	vec3 alb = COLOR.rgb;
	vec3 n = normalize(v_n);
	vec3 md = normalize(moon_dir);
	float dcam = length(v_w - CAMERA_POSITION_WORLD);
	vec3 c;
	bool win = v_mat > 5.5 && v_mat < 6.5;
	bool lake = v_mat > 1.5 && v_mat < 2.5 || v_mat > 6.5 && v_mat < 7.5;
	if (win) {
		// Fenêtre allumée : sa propre lumière, un peu vivante (feu de cheminée).
		c = alb * (0.9 + 0.1 * sin(df_sky.y * 1.7 + v_w.x * 3.0 + v_w.z * 1.3));
	} else {
		float n1 = vn2(v_w.xz * 0.05 + v_w.y * 0.031);
		float n2 = vn2(v_w.xz * 0.21 + v_w.y * 0.11 + 3.0);
		float n3 = vn2(v_w.xz * 0.83 + v_w.y * 0.37 + 7.0);
		vec4 foot = vec4(0.0);
		float lit_k = 1.0;
		float fall_hoar = 0.0;
		vec3 ice_detail = vec3(0.0);
		if (v_mat < 1.5) {
			// Neige : croûte striée par le vent, plus sombre sous les arbres. Roche : où la pente est forte, strates
			// et coulures, neige retenue sur les vires.
			float steep = 1.0 - n.y;
			float rock = smoothstep(0.30, 0.44, steep + (n2 - 0.5) * 0.24 + (n1 - 0.5) * 0.14 + (n3 - 0.5) * 0.1 * smoothstep(420.0, 120.0, dcam) + (COLOR.r - 0.502) * 2.0);
			float wind = vn2(vec2(dot(v_w.xz, vec2(0.21, 0.05)), dot(v_w.xz, vec2(-0.015, 0.06))));
			vec3 snow = vec3(0.885, 0.912, 0.962) * (0.84 + 0.14 * COLOR.g + 0.08 * wind) * (1.0 - 0.3 * COLOR.b);
			if (v_mat > 0.5 && v_tw > 0.0) {
				float detail = 1.0 - smoothstep(25.0, 58.0, dcam);
				vec3 texel = vec3(0.5);
				if (detail > 0.0) {
					vec2 uv = bank_uv(v_w);
					texel = texture(bank_tex, uv).rgb;
					vec2 slope = 2.0 * texel.rg - 1.0;
					float crust = smoothstep(0.22, 0.72, n2 * 0.62 + n3 * 0.38 + 0.15 * steep);
					float coat = v_tw * detail * (1.0 - 0.43 * fresh) * (0.42 + 0.58 * crust);
					float tone = texel.b;
					if (scan_rock && dcam < 31.0) {
						// Seconde échelle tournée, décalée suivant les plaques de neige.
						mat2 turn = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
						vec3 fine = texture(bank_tex, turn * uv * 3.17 + vec2(n2, n3) * 0.65).rgb;
						float k = 1.0 - smoothstep(10.0, 31.0, dcam);
						slope += ((fine.rg * 2.0 - 1.0) * turn) * (0.39 * k);
						tone += (fine.b - 0.52) * (0.37 * k);
					}
					vec3 u = vec3(v_w.z, 0.0, -v_w.x);
					u = normalize(u - n * dot(u, n));
					vec3 v = cross(u, n);
					n = normalize(n - coat * (u * slope.x + v * slope.y) * 0.92);
					vec3 tint = mix(vec3(0.54, 0.65, 0.79), vec3(1.31, 1.22, 1.09),
						smoothstep(0.17, 0.82, tone));
					snow *= mix(vec3(1.0), tint, coat);
				}
				foot = bank_powder(texel, v_foot, smoothstep(0.2, 0.4, amb_sky.x), detail);
			}
			float st = vn2(vec2(v_w.y * 0.31 + n1 * 3.4, dot(v_w.xz, vec2(0.021, 0.013))));
			float run = vn2(vec2(dot(v_w.xz, vec2(0.61, 0.37)), v_w.y * 0.035));
			vec3 rk = mix(vec3(0.27, 0.255, 0.30), vec3(0.42, 0.385, 0.395), st) * (0.72 + 0.34 * run + 0.22 * n2);
			if (scan_rock) {
				vec2 face = vec2(dot(v_w.xz, vec2(0.78, 0.63)), -v_w.y) / 32.0;
				float tone = texture(cliff_color, face).g - 0.69;
				rk *= clamp(1.0 + tone * 1.65, 0.40, 1.42);
				rock = clamp(rock - tone * 0.64 * rock, 0.0, 1.0);
			}
			rk = mix(rk, snow * 0.92, smoothstep(0.55, 0.78, n3 * 0.6 + st * 0.4) * smoothstep(0.62, 0.36, steep) * 0.75);
			alb = mix(snow, rk, rock * (1.0 - fresh * 0.55 * smoothstep(0.85, 0.45, steep)));
		} else if (v_mat > 2.5 && v_mat < 3.5) {
			// Glacier : crevasses en lentilles courtes, en travers de l'écoulement, effilées aux deux bouts et
			// serrées dans la chute de séracs (aucune ligne continue : ce ne sont pas des courbes de niveau) ;
			// moraine médiane discrète ; front en falaise bleue striée.
			float xg = v_w.x - 4.0;
			float sgl = v_w.z - 0.0035 * xg * xg + 26.0 * n1 + 7.0 * n2;
			float fall = smoothstep(338.0, 362.0, v_w.z) * (1.0 - smoothstep(420.0, 446.0, v_w.z));
			float per = mix(27.0, 9.5, fall);
			float row = floor(sgl / per);
			float bnd = abs(fract(sgl / per) - 0.5);
			float open = smoothstep(mix(0.5, 0.38, fall), mix(0.72, 0.6, fall), vn2(vec2(row * 7.31, v_w.x * mix(0.05, 0.09, fall) + row * 3.7)));
			float wd = max(mix(0.045, 0.15, fall) * (0.5 + n2) * open, 0.0001);
			float cr = (1.0 - smoothstep(wd * 0.5, wd, bnd)) * step(0.01, open);
			alb = mix(alb, vec3(0.10, 0.27, 0.46), cr * 0.82);
			alb = mix(alb, vec3(0.95, 0.97, 1.0), (1.0 - smoothstep(wd, wd * 2.2, bnd)) * (1.0 - cr) * open * 0.3);
			alb = mix(alb, vec3(0.52, 0.72, 0.90), smoothstep(0.52, 0.8, n2) * 0.3);
			float mor = exp(-pow((xg - 20.0 - 9.0 * sin(v_w.z * 0.011)) / (2.5 + 2.0 * n2), 2.0)) * smoothstep(470.0, 380.0, v_w.z);
			alb = mix(alb, vec3(0.40, 0.39, 0.42) * (0.8 + 0.4 * n3), mor * 0.28 * (0.4 + 0.6 * n1));
			float wall = smoothstep(0.42, 0.66, 1.0 - n.y);
			float stri = vn2(vec2(dot(v_w.xz, vec2(0.9, 0.35)), v_w.y * 0.06));
			alb = mix(alb, mix(vec3(0.20, 0.47, 0.72), vec3(0.62, 0.84, 0.97), stri) * (0.8 + 0.3 * n2), wall * 0.85);
			if (scan_rock) { alb = blue_wall(v_w, n, alb); }
			lit_k = 1.0 + 0.25 * wall;      // la glace vive laisse passer un peu de lumière
		} else if (v_mat > 1.5 && v_mat < 2.5) {
			// Lac : plaques de neige soufflée étirées par le vent, fissures claires.
			float sn = smoothstep(0.5, 0.66, vn2(v_w.xz * vec2(0.05, 0.1) + vec2(9.1, 2.7)) * 0.62 + n2 * 0.38);
			float ck = smoothstep(0.035, 0.0, abs(vn2(v_w.xz * 0.045 + 31.0) - 0.5)) * smoothstep(260.0, 60.0, dcam);
			alb = mix(alb, vec3(0.74, 0.86, 0.92), ck * 0.5);
			sn = max(sn, fresh * 0.8);
			alb = mix(alb, vec3(0.84, 0.875, 0.93), sn);
			lit_k = sn;                     // dessous : part de neige (le reflet ne vaut que pour la glace vive)
		} else if (v_mat > 8.5) {
			// Grain réservé au rapproché High/xHigh. Aucune nouvelle texture.
			if (scan_rock && dcam < 74.0) {
				float poids = 1.0 - smoothstep(25.0, 74.0, dcam);
				float u = dot(v_w.xz, normalize(vec2(n.z + 0.0001, -n.x)));
				float fibre = vn2(vec2(u * 1.05, v_w.y * 30.0));
				float pierre = vn2(vec2(u * 14.0, v_w.y * 17.0));
				float neige = vn2(v_w.xz * 16.0);
				float grain = v_mat < 9.5 ? fibre : (v_mat < 10.5 ? pierre : neige);
				alb *= 1.0 + (grain - 0.5) * poids * (v_mat < 10.5 ? 0.32 : 0.13);
			}
		} else if (v_mat > 7.5) {
			// Cascade opaque. Des joints à l'intérieur des veines et un peu de
			// lumière au bord simulent l'épaisseur sans réfraction d'écran.
			float u = dot(v_w.xz, vec2(-0.692, 0.722));
			float lines = vn2(vec2(u * 5.2 + n1 * 1.7, v_w.y * 0.36));
			float groove = u * 1.62 + (n1 - 0.5) * 0.26 + (n2 - 0.5) * 0.13;
			float breakline = abs(fract(groove) - (0.25 + 0.45 * hs2(vec2(floor(groove), 8.3))));
			float crack = (1.0 - smoothstep(0.012, 0.083, breakline)) * smoothstep(0.31, 0.71, n2);
			float hoar = smoothstep(0.26, 0.77, alb.g + (lines - 0.5) * 0.29 + fresh * max(n.y, 0.0) * 0.24);
			fall_hoar = hoar * (0.50 + 0.50 * lines) * (1.0 - 0.55 * crack);
			float fissure = max(alb.b * 0.71, crack * 0.72) * (1.0 - hoar * 0.63);
			vec3 glaze = mix(vec3(0.55, 0.83, 0.93), vec3(0.12, 0.35, 0.60),
				clamp(alb.r * 0.40 + fissure * 0.88, 0.0, 1.0));
			vec3 view = normalize(CAMERA_POSITION_WORLD - v_w);
			float rim = 1.0 - max(dot(n, view), 0.0);
			alb = mix(glaze * (0.77 + 0.31 * lines), vec3(0.91, 0.95, 0.98), hoar);
			alb += vec3(0.12, 0.19, 0.22) * rim * rim * (1.0 - hoar) * (0.45 + 0.55 * lines);
			if (scan_rock && dcam < 66.0) {
				float detail = 1.0 - smoothstep(20.0, 66.0, dcam);
				vec3 trapped = texture(ice_tex, vec2(u * 0.39, v_w.y * 0.17)).rgb;
				float dust = smoothstep(0.31, 0.79, trapped.b * 0.66 + n3 * 0.34);
				alb *= mix(vec3(1.0), mix(vec3(0.63, 0.78, 0.94), vec3(1.09, 1.14, 1.16), dust),
					detail * (1.0 - 0.67 * hoar));
				// Double trait bref autour des cassures et bulles compactées au fond.
				alb += vec3(0.31, 0.45, 0.57) * detail * (1.0 - hoar * 0.70)
					* (trapped.g * 0.24 + trapped.r * crack * 0.38);
			}
		} else if (v_mat > 6.5) {
			// Glace fragile : mince, on voit l'eau noire dessous ; grandes fissures blanches, bulles prises dans la glace.
			// Un filet de neige marque sa limite, au pied de la rubalise. La neige fraîche n'y tient que par plaques.
			if (scan_rock) {
				alb = ice_layers(v_w.xz, normalize(CAMERA_POSITION_WORLD - v_w), 0.65 + 0.35 * COLOR.g, ice_detail);
			} else {
				vec3 t1 = texture(ice_tex, v_w.xz / 19.0).rgb;
				vec3 t2 = texture(ice_tex, vec2(v_w.x * 0.8 - v_w.z * 0.6, v_w.x * 0.6 + v_w.z * 0.8) / 47.0 + 0.37).rgb;
				float open = COLOR.g;
				alb = mix(vec3(0.115, 0.24, 0.35), vec3(0.03, 0.075, 0.115) * (0.6 + 0.8 * t1.b), open);
				alb = mix(alb, vec3(0.80, 0.90, 0.96), clamp(max(t1.r * (0.45 + 0.75 * t2.b), t2.r * 0.75) + t1.g * 0.5, 0.0, 1.0) * mix(0.3, 0.92, open));
			}
			float edge = 1.0 - smoothstep(0.0, 0.05, COLOR.r + (n3 - 0.5) * 0.05 - 0.012);
			float sn = max(edge, smoothstep(0.35, 0.8, COLOR.b + (n2 - 0.5) * 0.4));
			sn = max(sn, smoothstep(0.35, 0.75, n2 * 0.65 + n1 * 0.35 + fresh * 0.42 - 0.18) * fresh * 0.8);
			alb = mix(alb, vec3(0.84, 0.875, 0.93), sn);
			lit_k = sn;
		} else if (v_mat > 3.5 && v_mat < 4.5) {
			alb = mix(alb, vec3(0.885, 0.912, 0.962), fresh * 0.45) * (0.93 + 0.12 * n1);
		}
		float hem = n.y * 0.5 + 0.5;
		vec3 L = mix(amb_gnd, amb_sky, hem);
		L += moon_c * max(dot(n, md), 0.0) * v_vm * (v_mat > 2.5 && v_mat < 3.5 ? lit_k : 1.0);
		L += twi_c * (v_mat > 0.5 && v_mat < 1.5 ? 0.0 : v_tw);
		L += aur_c * (0.4 + 0.6 * max(n.z, 0.0)) * hem;
		// Le givre reçoit une lumière plus diffuse que la glace compacte.
		if (v_mat > 7.5 && v_mat < 8.5) {
			float sky_luma = dot(amb_sky, vec3(0.25, 0.55, 0.20));
			L = mix(L, mix(amb_sky, vec3(sky_luma), 0.68), 0.88 * fall_hoar);
		}
		c = alb * L;
		if (v_mat > 0.5 && v_mat < 1.5) {
			// Diffusion sous la surface, même sur les pentes tournées vers l'ombre.
			float fill = 0.32 * v_tw;
			c = mix(c, alb * vec3(0.84, 0.87, 0.95) * (0.42 + amb_sky.x), fill);
			c = mix(c, foot.rgb, foot.a);
		}
		if (lake) {
			// Glace du lac : reflet du ciel selon l'angle, chemin de Lune, reflet de l'aurore.
			vec3 vw = normalize(CAMERA_POSITION_WORLD - v_w);
			vec3 nn = normalize(vec3((n2 - 0.5) * 0.05, 1.0, (n3 - 0.5) * 0.05));
			nn = normalize(nn + vec3(ice_detail.x, 0.0, ice_detail.y));
			vec3 rw = reflect(-vw, nn);
			float fr = pow(1.0 - clamp(dot(nn, vw), 0.0, 1.0), 4.0);
			vec3 sk = mix(amb_sky * 0.9, amb_sky * 0.3, smoothstep(0.0, 0.6, rw.y));
			if (q_lv >= 1) {
				sk += ak_aurora(normalize(vec3(rw.x, abs(rw.y) + 0.02, rw.z)), df_sky.y) * aurora_k * 0.8;
			}
			if (scan_rock) { sk = ice_sky(sk, v_w, rw, ice_detail.z); }
			float lobe = pow(max(dot(rw, md), 0.0), 380.0) * 1.1 + pow(max(dot(rw, md), 0.0), 40.0) * 0.1;
			c += (sk * (0.05 + 0.75 * fr) + (moon_c * 2.6) * lobe) * (1.0 - lit_k);
		}
	}
	// Perspective atmosphérique : brume de la couleur de l'horizon, plus légère en altitude.
	float fg = 1.0 - exp(-dcam * haze_k * mix(1.0, 0.5, smoothstep(30.0, 260.0, v_w.y)));
	c = mix(c, haze, fg * (win ? 0.5 : 1.0));
	ALBEDO = df_out(df_untonemap(min(c, vec3(0.95)), df_sky.w));
}
