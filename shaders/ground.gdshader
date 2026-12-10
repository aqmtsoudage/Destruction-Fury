// Sol des arènes : portage du MeshStandardMaterial du jeu web et de son onBeforeCompile
// (reference/web/index.html, « ground mesh follows the bumps »).
// - couleur, relief et rugosité viennent de la peinture du sol (canvas gTex / bTex / rTex du
//   jeu web, précalculés par tools/gen_ground.py) ; couleur et relief reçoivent les traces de
//   pneus pendant le match (scripts/arena/ground_marks.gd) ;
// - détail de l'atlas PBR (réglage Textures 1K à 4K) multiplié à la couleur, normalisé par la
//   couleur moyenne de chaque case (uPM), répété tous les mètres (1,5 m pour la boue) avec un
//   second échantillon tourné, fondu entre 28 et 80 m ; le canal bleu de l'atlas normal est la
//   rugosité ;
// - réglage Textures « Simples » : détail procédural (textures GDET et ADET du jeu web) ;
// - pluie : sol assombri et lisse, flaques, ronds de gouttes (×2,6).
// Les textures chargées par three.js sont retournées (flipY) : fy() remet leurs coordonnées
// à l'endroit pour lire les mêmes pixels que le jeu web.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;

uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_rt : filter_linear_mipmap, repeat_disable;   // R rugosité, G goudron
uniform vec2 g_origin = vec2(77.0, 52.0);    // le sol va de -g_origin à g_size - g_origin
uniform vec2 g_size = vec2(154.0, 104.0);
uniform bool hq = true;                       // matériaux High et xHigh (GHQ du jeu web)
uniform bool pbr = true;                      // atlas chargé (Textures 1K, 2K ou 4K)
uniform float sand = 0.0;                     // Dôme : la boue prend la case « sable »
uniform sampler2D atlas_albedo : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_normal : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D det_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D asp_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float wet = 0.0;
uniform float rain = 0.0;
uniform float rain_t = 0.0;
uniform sampler2D ripples : filter_linear, repeat_disable;

const vec3 PM0 = vec3(0.09883856773376465, 0.1572263389825821, 0.03726542368531227);
const vec3 PM1 = vec3(0.07777319103479385, 0.07600006461143494, 0.07652860134840012);
const vec3 PM2 = vec3(0.18118281662464142, 0.12738390266895294, 0.07515972852706909);
const vec3 PM3 = vec3(0.60889732837677, 0.4934120178222656, 0.3372800648212433);

varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
vec2 fy(vec2 uv) { return vec2(uv.x, 1.0 - uv.y); }
vec3 srgb_lin(vec3 c) {
	return mix(pow(c * 0.9478672986 + 0.0521327014, vec3(2.4)), c * 0.0773993808, vec3(lessThanEqual(c, vec3(0.04045))));
}
vec2 rip_n(vec2 p, float f) {
	f = mod(f, 16.0);
	vec2 u = (vec2(mod(f, 4.0), 3.0 - floor(f * 0.25)) + clamp(fract(p), vec2(0.004), vec2(0.996))) * 0.25;
	return texture(ripples, fy(u)).rg * 2.0 - 1.0;
}
// Coordonnées dans une case de l'atlas (aUV du jeu web). Loin, le filtre lit aussi les texels
// autour du point (h : empreinte du pixel dans l'atlas) ; quand elle dépasse la marge de la
// case (1/128 de sa largeur), on garde le point assez loin du bord pour ne pas lire la case
// voisine, sinon ses couleurs dessinent le quadrillage des répétitions (lignes claires).
vec2 a_uv(vec2 p, vec2 o, float h) {
	vec2 u = (fract(p) * 0.984375 + 0.0078125) * 0.5;
	return fy(clamp(u, vec2(h), vec2(0.5 - h)) + o);
}

// Une case de l'atlas (macro PS du jeu web).
void ps(float w, vec2 o, float t, vec3 pm, vec2 q1, vec2 q2, vec2 dx1, vec2 dy1, vec2 dx2, vec2 dy2, float bl,
		inout vec3 al_s, inout vec3 nr_s, inout float ws) {
	if (w > 0.01) {
		vec2 k = vec2(1.0, -1.0) * (0.4921875 / t);
		float h1 = min(max(length(dx1 * k), length(dy1 * k)), 0.24);
		float h2 = min(max(length(dx2 * k), length(dy2 * k)), 0.24);
		vec2 a1 = a_uv(q1 / t, o, h1), a2 = a_uv(q2 / t, o, h2);
		vec3 al = mix(textureGrad(atlas_albedo, a1, dx1 * k, dy1 * k).rgb, textureGrad(atlas_albedo, a2, dx2 * k, dy2 * k).rgb, bl);
		vec3 nr = mix(textureGrad(atlas_normal, a1, dx1 * k, dy1 * k).rgb, textureGrad(atlas_normal, a2, dx2 * k, dy2 * k).rgb, bl);
		al_s += w * pow(al, vec3(2.2)) / pm;
		nr_s += w * nr;
		ws += w;
	}
}

// Fissures du goudron (cellules de Voronoï, HQ).
float cracks(vec2 p) {
	vec2 cp = p * 0.55, ci = floor(cp), cf = fract(cp);
	float d1 = 8.0, d2 = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			vec2 o = vec2(hs2(ci + g), hs2(ci + g + 17.0));
			float d = length(g + o - cf);
			if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
		}
	}
	return (1.0 - smoothstep(0.0, 0.03, d2 - d1)) * smoothstep(0.55, 0.75, vn2(p * 0.21 + 2.0));
}

void fragment() {
	// Matériaux Low et Standard : le jeu web peint le sol à 8 pixels par mètre (6 dans le XL)
	// au lieu de 12 (9) et dessine ses textures de détail deux fois plus petites ; on lit les
	// mêmes images un peu plus floues (niveau de détail +0,585 = log2(12 / 8), +1 pour le
	// détail), sinon le sol est plus fin et plus bruité que celui du jeu web.
	float gb = hq ? 0.0 : 0.585;
	float db = hq ? 0.0 : 1.0;
	vec2 uvg = (wp.xz + g_origin) / g_size;
	vec3 c = srgb_lin(texture(ground_col, uvg, gb).rgb);
	vec4 rt = texture(ground_rt, uvg);
	float v_tar = rt.g;
	vec2 p = wp.xz;
	float gr = smoothstep(1.05, 1.32, c.g / max(c.r, 0.002)) * (1.0 - v_tar);
	float md = (1.0 - gr) * (1.0 - v_tar);
	float g_h = 0.0, g_wt = 0.0, g_ck = 0.0, g_am = 0.0, g_pr = 0.8, g_pf = 0.0;
	vec2 g_pn = vec2(0.0);
	float dist = length(VERTEX);
	if (pbr) {
		float fdd = 1.0 - smoothstep(28.0, 80.0, dist);
		vec2 q1 = p, q2 = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p * 0.43 + 0.37;
		vec2 dx1 = dFdx(q1), dy1 = dFdy(q1), dx2 = dFdx(q2), dy2 = dFdy(q2);
		float bl = smoothstep(0.25, 0.75, vn2(p * 0.09 + 3.0));
		vec3 al_s = vec3(0.0), nr_s = vec3(0.0);
		float ws = 0.0;
		ps(gr, vec2(0.0, 0.5), 1.0, PM0, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
		ps(v_tar, vec2(0.5, 0.5), 1.0, PM1, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
		ps(md * (1.0 - sand), vec2(0.0, 0.0), 1.5, PM2, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
		ps(md * sand, vec2(0.5, 0.0), 1.0, PM3, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
		al_s /= max(ws, 0.001);
		nr_s /= max(ws, 0.001);
		g_pn = (nr_s.rg * 2.0 - 1.0) * fdd;
		g_pr = nr_s.b;
		g_pf = fdd;
		c *= mix(vec3(1.0), clamp(al_s, 0.0, 3.0), fdd * 0.92);
		if (hq) {
			c *= mix(vec3(1.0), vec3(1.12, 1.05, 0.7), smoothstep(0.55, 0.8, vn2(p * 0.045 + 11.0)) * 0.4 * gr);
			c *= mix(1.0, 0.82, smoothstep(0.5, 0.75, vn2(p * 0.31 + 4.0)) * 0.45 * gr);
			c *= mix(1.0, 0.84, smoothstep(0.45, 0.7, vn2(p * 1.3 + 6.0)) * 0.4 * md);
			if (v_tar > 0.01) {
				g_ck = cracks(p);
				c *= 1.0 - g_ck * 0.45 * v_tar;
				c *= 1.0 - smoothstep(0.62, 0.8, vn2(p * 0.37 + 9.0)) * 0.2 * v_tar;
			}
		}
	} else {
		float lf = vn2(p * 0.13 + 3.0);
		vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p;
		vec3 dt = mix(texture(det_tex, fy(p / 2.3), db).rgb, texture(det_tex, fy(q / 3.6 + 0.37), db).rgb, smoothstep(0.3, 0.7, lf));
		float as = texture(asp_tex, fy(p / 1.7), db).r * 0.6 + texture(asp_tex, fy(q / 4.3), db).r * 0.4;
		g_h = dt.r * gr + dt.b * md * 0.7 + as * v_tar * 0.5;
		float d = vn2(p * 1.7) * 0.5 + vn2(p * 4.3) * 0.3 + vn2(p * 11.0) * 0.2;
		c *= mix(0.86 + 0.28 * d, 0.62 + 0.76 * as, v_tar);
		c *= mix(1.0, 0.42 + 1.3 * dt.r, gr);
		c = mix(c, c * vec3(1.4, 1.18, 0.5), dt.g * gr * 0.55);
		c *= mix(1.0, 0.68 + 0.64 * dt.b, md);
		float fd = 1.0 - smoothstep(5.0, 24.0, dist);
		vec2 r2 = mat2(vec2(0.6, 0.8), vec2(-0.8, 0.6)) * p;
		vec3 mi = texture(det_tex, fy(r2 / 0.85 + 0.13), db).rgb;
		float am = texture(asp_tex, fy(r2 / 0.55 + 0.71), db).r;
		vec3 gc = c * mix(1.0, 0.6 + 0.8 * mi.r, fd * 0.7);
		vec3 mc = c * mix(1.0, 0.65 + 0.7 * mi.b, fd * 0.7);
		vec3 ac = c * mix(1.0, 0.75 + 0.5 * am, fd * 0.8);
		if (hq) {
			float pt = vn2(p * 0.045 + 11.0), pt2 = vn2(p * 0.31 + 4.0);
			gc *= mix(vec3(1.0), vec3(1.16, 1.07, 0.66), smoothstep(0.55, 0.8, pt) * 0.5);
			gc *= mix(1.0, 0.8, smoothstep(0.5, 0.75, pt2) * 0.55);
			gc = mix(gc, vec3(0.8, 0.76, 0.5), step(0.987, hs2(floor(p * 9.0))) * fd * 0.45);
			mc *= mix(1.0, 0.82, smoothstep(0.45, 0.7, vn2(p * 1.3 + 6.0)) * 0.5);
			if (v_tar > 0.01) {
				g_ck = cracks(p);
				ac *= (1.0 - g_ck * 0.45) * (1.0 - smoothstep(0.62, 0.8, vn2(p * 0.37 + 9.0)) * 0.2);
				g_am = step(0.92, am) * fd;
				ac += vec3(0.05) * g_am;
			}
		}
		c = (gc * gr + mc * md + ac * v_tar) / max(gr + md + v_tar, 0.001);
		g_h += ((mi.r * gr + mi.b * md) * 0.55 + am * v_tar * 0.4) * fd - g_ck * v_tar * 0.5;
	}
	float pm = smoothstep(0.52, 0.7, vn2(p * 0.09 + 7.0)) * wet;
	c *= 1.0 - 0.28 * wet - 0.22 * pm;
	g_wt = max(wet * 0.7, pm);
	ALBEDO = c;

	// Rugosité : roughness 1 × rTex, puis les retouches du jeu web.
	float rf = rt.r;
	rf = mix(rf, 0.8 + 0.12 * hs2(floor(p * 30.0)), v_tar);
	rf = mix(rf, 0.42, g_am * v_tar);
	rf = mix(rf, max(g_pr, 0.5), g_pf * 0.6);
	rf = mix(rf, 1.0, g_ck * v_tar);
	rf = mix(rf, 0.13, g_wt);
	ROUGHNESS = rf;
	METALLIC = 0.0;

	// Relief : carte de bosses (bumpScale 0,05) comme three.js (dHdxy_fwd, perturbNormalArb).
	vec2 dstx = dFdx(uvg), dsty = dFdy(uvg);
	float hll = 0.05 * texture(ground_bump, uvg, gb).r;
	float dbx = 0.05 * texture(ground_bump, uvg + dstx, gb).r - hll + dFdx(g_h) * (hq ? 0.036 : 0.022);
	float dby = 0.05 * texture(ground_bump, uvg + dsty, gb).r - hll + dFdy(g_h) * (hq ? 0.036 : 0.022);
	vec3 n = normalize(NORMAL);
	vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float fdet = dot(sx, r1);
	vec3 grad = sign(fdet) * (dbx * r1 + dby * r2);
	n = normalize(abs(fdet) * n - grad);
	if (g_pf > 0.0) {
		vec2 tn = g_pn * 1.1;
		n = normalize(n + (VIEW_MATRIX * vec4(tn.x, 0.0, tn.y, 0.0)).xyz);
	} else {
		vec2 q = p * 2.6;
		float h0 = vn2(q), hx = vn2(q + vec2(0.06, 0.0)), hz = vn2(q + vec2(0.0, 0.06));
		vec3 gw = vec3(h0 - hx, 0.0, h0 - hz) * 4.0 * (1.0 - v_tar);
		n = normalize(n + (VIEW_MATRIX * vec4(gw, 0.0)).xyz);
	}
	if (rain > 0.02 && g_wt > 0.25) {
		float dc = length(wp - CAMERA_POSITION_WORLD);
		if (dc < 32.0) {
			float fr = floor(fract(rain_t * 1.1) * 16.0);
			vec2 rn = rip_n(p / 0.6, fr) + rip_n(p / 0.43 + 7.3, fr + 7.0) * 0.8;
			rn *= 2.6 * rain * smoothstep(0.25, 0.6, g_wt) * (1.0 - dc / 32.0);
			n = normalize(n + (VIEW_MATRIX * vec4(rn.x, 0.0, rn.y, 0.0)).xyz);
		}
	}
	NORMAL = n;
}
