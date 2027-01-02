// Banque d'arbres et d'arbustes (scripts/arena/boisement.gd, guides/boisement.md) : même calcul que BSYL dans docs/index.html.
// Maillage proche et carte de loin se partagent les points de l'écran pendant le passage. Atlas lu sans conversion :
// alpha = découpe du feuillage, ou hauteur du relief dans la case d'écorce.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/boisement.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D atlas : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 ecorce;               // case de l'écorce dans l'atlas
uniform bool loin = false;         // carte de loin
uniform bool net = false;          // forêt des lointains : une seule carte à la fois, moitié moins de points à remplir
uniform bool fin = false;          // High et xHigh : relief de l'écorce, feuilles effacées par la tranche
uniform vec2 portee = vec2(44.0, 56.0);      // début et fin du passage (m)
uniform vec3 teinte = vec3(1.0);
uniform vec3 depot = vec3(0.4, 0.3, 0.18);   // linéaire : sable ou neige
uniform vec3 quantite = vec3(0.0);           // dépôt sur les étages, au pied, mousse sur l'écorce
uniform float revers = 0.0;
uniform float creux = 0.01;
uniform float gras = 0.2;
uniform float trans = 0.3;
uniform float luit = 0.12;
uniform vec4 clarte_img = vec4(0.25, 16.0, 0.25, 28.0);      // rameaux, puis carte de loin : clarté moyenne, inverse de l'écart
uniform vec2 clarte = vec2(1.0);             // carte de loin : soleil dans le dos, puis en face

varying vec4 v_b;                  // données du sommet
varying vec4 v_q;                  // passage, poids de la carte, axe de la carte, hasard de l'arbre
varying vec3 v_p;                  // hauteur au-dessus du pied, teinte de l'arbre, distance
varying vec3 v_n;
varying float v_o;
varying float v_f;

float bruit(vec2 p) {
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

vec3 lin(vec3 c) {
	return c * (c * (c * 0.305306 + 0.682171) + 0.012523);
}

void vertex() {
	vec3 ip = MODEL_MATRIX[3].xyz;
	mat3 m = mat3(MODEL_MATRIX);
	float s = length(m[0]), h = fract(sin(dot(floor(ip.xz * 8.0), vec2(12.9898, 78.233))) * 43758.5453);
	vec3 c = CAMERA_POSITION_WORLD - ip;
	float f = smoothstep(portee.x, portee.y, length(c) * (1.0 + 0.12 * (h - 0.5)));
	vec3 p = VERTEX, n = NORMAL, w;
	v_q = vec4(f, 1.0, 0.0, h);
	if (loin) {
		vec2 l = normalize(vec2(dot(vec3(c.x, 0.0, c.z), m[0]), dot(vec3(c.x, 0.0, c.z), m[2])));      // caméra dans le repère de l'arbre
		float k = step(0.5, COLOR.b), sg = k < 0.5 ? (l.y < 0.0 ? -1.0 : 1.0) : (l.x < 0.0 ? -1.0 : 1.0);
		float pw = net ? step(abs(l.x), abs(l.y)) : smoothstep(-0.14, 0.14, abs(l.y) - abs(l.x));
		pw = k < 0.5 ? pw : 1.0 - pw;
		vec3 r = vec3(l.y, 0.0, -l.x), v = vec3(l.x, 0.0, l.y);
		p = pw * f > 0.004 ? r * p.x * sg + v * p.z * sg + vec3(0.0, p.y, 0.0) : vec3(0.0);
		n = r * n.x + vec3(0.0, n.y, 0.0) + v * n.z;
		v_q.yz = vec2(pw, k);
		w = bs_vent(ip, vec3(0.0), 0.35 * clamp(p.y / haut, 0.0, 1.0), h, p.y * s, haut * s);
	} else {
		p = f < 0.996 ? p : vec3(0.0);
		w = bs_vent(ip, p, COLOR.g, COLOR.b, p.y * s, haut * s);
	}
	w += bs_pli(INSTANCE_CUSTOM.yz, p.y, s);
	VERTEX = p + (w * m) / (s * s);
	NORMAL = n;
	v_n = normalize((VIEW_MATRIX * vec4(m * n, 0.0)).xyz);
	v_b = COLOR;
	v_p = vec3(p.y * s, INSTANCE_CUSTOM.x, -(VIEW_MATRIX * vec4(ip + m * VERTEX, 1.0)).z);
}

void fragment() {
	float bn = bruit(FRAGCOORD.xy);
	if (loin) {
		float n2 = bruit(FRAGCOORD.yx + 37.0);
		if (bn >= v_q.x || (v_q.z < 0.5 ? n2 >= v_q.y : n2 < 1.0 - v_q.y)) {
			discard;
		}
	} else if (bn < v_q.x) {
		discard;
	}
	bool fe = v_b.a > 0.25;
	vec2 bu = UV * 16.0, bx = dFdx(UV), by = dFdy(UV);
	vec2 gx = fe ? bx : clamp(bx * 16.0, -0.016, 0.016) * ecorce.zw, gy = fe ? by : clamp(by * 16.0, -0.016, 0.016) * ecorce.zw;
	vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX), no = normalize(v_n), vue = normalize(-VERTEX);
	vec4 t = textureGrad(atlas, fe ? UV : ecorce.xy + fract(bu) * ecorce.zw, gx, gy);
	vec3 a = lin(t.rgb), fn = normalize(cross(sx, sy));
	float o = loin ? 1.0 : v_b.r, g = dot(t.rgb, vec3(0.34, 0.5, 0.16));
	if (!loin && fe) {
		a *= (0.34 + 0.66 * v_b.r) * (vec3(0.86, 0.90, 0.96) + v_b.b * vec3(0.30, 0.22, 0.0) + smoothstep(0.93, 0.97, v_b.b) * vec3(0.55, 0.22, -0.1));
		if (!FRONT_FACING) {
			a = mix(a, vec3(dot(a, vec3(0.3, 0.5, 0.2))) * vec3(1.5, 1.75, 1.75), revers);
		}
		if (v_p.z < 3.0 && bn > smoothstep(0.7, 3.0, v_p.z)) {
			discard;      // le feuillage s'efface devant la caméra
		}
		if (fin) {
			t.a *= smoothstep(0.03, 0.24, abs(dot(fn, vue)));      // carte vue par la tranche
		}
	} else if (!loin) {
		float k = fin ? 1.0 - smoothstep(5.0, 18.0, v_p.z) : 0.0;
		if (k > 0.01) {
			vec3 r1 = cross(sy, no), r2 = cross(no, sx);
			float dt = dot(sx, r1), sg = sign(dt);
			vec2 b2 = bu;
			if (creux > 0.02 && v_p.z < 8.0) {      // fentes profondes : le regard descend dans le relief de l'écorce
				vec3 gu = (r1 * bx.x + r2 * by.x) * 16.0 / (dt + sg * 1e-9), gv = (r1 * bx.y + r2 * by.y) * 16.0 / (dt + sg * 1e-9);
				vec2 pa = -vec2(dot(vue, gu), dot(vue, gv)) * creux * 1.25 * (1.0 - smoothstep(5.0, 8.0, v_p.z)) / max(dot(no, vue), 0.35) * 0.2;
				float z = 1.0;
				for (int i = 0; i < 5; i++) {
					if (z <= textureGrad(atlas, ecorce.xy + fract(b2) * ecorce.zw, gx, gy).a) {
						break;
					}
					b2 += pa;
					z -= 0.2;
				}
				t = textureGrad(atlas, ecorce.xy + fract(b2) * ecorce.zw, gx, gy);
				a = lin(t.rgb);
			}
			vec2 d = vec2(textureGrad(atlas, ecorce.xy + fract(b2 + bx * 16.0) * ecorce.zw, gx, gy).a, textureGrad(atlas, ecorce.xy + fract(b2 + by * 16.0) * ecorce.zw, gx, gy).a) - t.a;
			d *= max(creux, 0.006) * 0.62 * k;
			no = normalize(abs(dt) * no - sg * (d.x * r1 + d.y * r2));
			o *= mix(1.0, 0.4 + 0.8 * t.a, k);
		}
		a *= (0.22 + 0.78 * v_b.r) * (0.72 + 0.42 * t.a);
	}
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(no, 0.0)).xyz);
	if (!loin && !fe) {
		float mo = quantite.z * smoothstep(0.35, 0.75, t.a * 0.35 + 0.35 * wn.z + 0.42 * (1.0 - clamp(v_p.x / 4.0, 0.0, 1.0)) + 0.06);
		a = mix(a, vec3(0.055, 0.085, 0.018) * (0.6 + g * 1.6), mo);
		t.a = 1.0;
	}
	vec2 e = max(abs(bx), abs(by)) * vec2(textureSize(atlas, 0));
	if (fe) {
		t.a *= 1.0 + gras * clamp(log2(max(max(e.x, e.y), 1.0)), 0.0, 5.0);
	}
	a *= teinte * (0.88 + 0.24 * v_q.w) * v_p.y;
	float y = wn.y * 0.75 + o * 0.25;
	if (loin) {
		g = 0.187 + (g - clarte_img.z) * clarte_img.w * 0.036;      // clarté relative au modèle : autant de neige sur un bouleau clair que sur un sapin sombre
		y = mix(-0.3, 0.46 + 0.12 * wn.y + (g - 0.18) * 3.5, smoothstep(0.0, 0.035, t.g - t.r));
	} else if (fe) {      // la neige tient sur le dessus des rameaux, étage par étage
		g = 0.2 + (g - clarte_img.x) * clarte_img.y * 0.06;
		y = !fin ? 0.4 + 0.16 * wn.y + (g - 0.17) * 3.5
			: FRONT_FACING ? 0.3 + 0.75 * (INV_VIEW_MATRIX * vec4(fn * sign(dot(fn, vue)), 0.0)).y + 0.15 * o : 0.0;
	}
	float de = quantite.x > 0.0 ? smoothstep(0.30, 0.72, y + g * 0.9 - 0.95 + quantite.x * 0.95) * min(1.0, quantite.x * 1.4) : 0.0;
	de = max(de, quantite.y * (1.0 - smoothstep(0.06, 0.42, v_p.x + g * 0.35 - 0.1)));
	a = mix(a, depot * (0.8 + 0.5 * g), de);
	v_o = o;
	v_f = loin ? smoothstep(0.34, 0.5, v_p.x / haut + (arbre ? 0.0 : 0.6)) : fe ? 1.0 : 0.0;
	ALBEDO = df_out(a);
	ALPHA = min(t.a, 1.0);
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.28;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	NORMAL = no;
	ROUGHNESS = luit > 0.2 ? 0.5 : 0.85;
	SPECULAR = 0.5 * 0.4 * o;
	METALLIC = 0.0;
	AO = mix(1.0, 0.45 + 0.55 * o, 1.0 - v_f * 0.5);
	AO_LIGHT_AFFECT = 0.0;
}

void light() {
	float nl = dot(NORMAL, LIGHT), cl = 1.0, om = loin && LIGHT_IS_DIRECTIONAL ? 1.0 : ATTENUATION, t = max(dot(-VIEW, LIGHT), 0.0);
	if (loin && LIGHT_IS_DIRECTIONAL) {
		cl = mix(clarte.x, clarte.y, smoothstep(-0.5, 0.75, dot(-VIEW, LIGHT)));
	}
	vec3 c = LIGHT_COLOR / PI * cl;
	DIFFUSE_LIGHT += c * max(nl, 0.0) * om;      // la carte de loin ne reçoit pas l'ombre de son propre arbre
	if (LIGHT_IS_DIRECTIONAL) {      // lumière à travers la feuille : à contre-jour, et un reste du côté à l'ombre
		DIFFUSE_LIGHT += c * v_f * (0.25 + 0.75 * v_o) * (vec3(0.95, 1.0, 0.42) * t * t * t * trans * 1.1 + (0.08 + trans * 0.4) * smoothstep(0.9, -0.5, nl));
	}
	vec3 h = normalize(LIGHT + VIEW);
	float r = ROUGHNESS * ROUGHNESS, r2 = r * r, nh = max(dot(NORMAL, h), 0.0), d = nh * nh * (r2 - 1.0) + 1.0;
	float fr = 0.04 + 0.96 * pow(1.0 - max(dot(VIEW, h), 0.0), 5.0), nv = max(dot(NORMAL, VIEW), 0.0), l = max(nl, 0.0);
	float vis = 0.5 / max(l * sqrt(nv * nv * (1.0 - r2) + r2) + nv * sqrt(l * l * (1.0 - r2) + r2), 1e-4);
	SPECULAR_LIGHT += c * om * l * fr * vis * r2 / (d * d) * (v_f > 0.5 ? luit * v_o : 0.5);
}
