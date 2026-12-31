// Sol des arènes : portage du MeshStandardMaterial du jeu web et de son onBeforeCompile
// (reference/web/index.html, « ground mesh follows the bumps »).
// - couleur, relief et rugosité viennent de la peinture du sol (canvas gTex / bTex / rTex du
//   jeu web, précalculés par tools/gen_ground.py) ; couleur et relief reçoivent les traces de
//   pneus pendant le match (scripts/arena/ground_marks.gd) ;
// - détail de l'atlas PBR (réglage Textures 1K à 4K) multiplié à la couleur, normalisé par la
//   couleur moyenne de chaque case (uPM), répété tous les 1,5 à 2 m (RLT) avec un second
//   échantillon tourné, fondu entre 28 et 80 m ; le canal bleu de l'atlas normal est la rugosité,
//   l'alpha de l'atlas de couleur est la hauteur : relief et ombre propre (inc/relief.gdshaderinc) ;
// - xHigh (xq) : pavage hexagonal du détail (psx) : chaque hexagone montre l'atlas décalé au
//   hasard et tourné, avec un fondu aux frontières, au lieu des deux échantillons répétés
//   toutes les cases (le damier de la boue et de l'herbe disparaît) ;
// - réglage Textures « Simples » : détail procédural (textures GDET et ADET du jeu web) ;
// - pluie : sol assombri et lisse, flaques, ronds de gouttes (×2,6) ;
// - Clairière à l'aube : ombre de la forêt précalculée (canal B de ground_rt, gen_ground.py)
//   au-delà de la portée des vraies ombres (52 à 66 m, comme leur fondu), teinte froide ;
// - City au crépuscule : lumière des lanternes, des vitrines et du cinéma au sol, précalculée (même canal B) ; leur
//   reflet sur le sol mouillé est dans city_lamp.gdshader ;
// - boue (ruts : Stade, Clairière, Casse auto, Champ de maïs, bois) : ornières de Pacific Fury (ground_cote.gdshader),
//   même carte de profondeur que la physique (GroundMarks), mêmes seuils : parallaxe courte et ombre propre dès
//   Standard, pentes et fond sombre en Low ; le détail du sol suit le creux. Même calcul dans docs/index.html (mudRut) ;
// - pelouse dense (pel_on : Stade, Clairière, bois, au-delà de Low ; PEL et USU du jeu web) : sous les touffes, un tapis
//   d'herbe (pelouse.webp) à la place de la peinture verte, et usure au creux des ornières (jaunie puis terre).
// Les textures chargées par three.js sont retournées (flipY) : fy() remet leurs coordonnées
// à l'endroit pour lire les mêmes pixels que le jeu web.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap, repeat_disable;        // carte douce : le filtrage anisotrope n'y change rien
uniform sampler2D ground_rt : filter_linear_mipmap, repeat_disable;   // R rugosité, G goudron, B ombre de la forêt (City : G îlots, B lanternes)
uniform vec2 g_origin = vec2(77.0, 52.0);    // le sol va de -g_origin à g_size - g_origin
uniform vec2 g_size = vec2(154.0, 104.0);
uniform bool hq = true;                       // matériaux High et xHigh (GHQ du jeu web)
uniform bool pbr = true;                      // atlas chargé (Textures 1K, 2K ou 4K)
uniform bool xq = false;                      // matériaux xHigh : détail de l'atlas sans répétition
uniform float sand = 0.0;                     // Stade, Clairière : la terre claire de la peinture prend la case « sable »
// En Compatibility, les lectures textureGrad anisotropes de ces deux atlas
// produisent des rangées de points noirs sur Mesa llvmpipe à angle rasant.
// Garder les mipmaps et le relief, sans toucher au filtrage des traces de pneus.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform sampler2D atlas_albedo : filter_linear_mipmap, repeat_disable;
uniform sampler2D atlas_normal : filter_linear_mipmap, repeat_disable;
#else
uniform sampler2D atlas_albedo : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_normal : filter_linear_mipmap_anisotropic, repeat_disable;
#endif
uniform sampler2D det_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D asp_tex : filter_linear_mipmap_anisotropic, repeat_enable;      // grain de l'enrobé des textures « Simples » ; avec `usure`, l'usure du circuit (même place : pas de texture de plus)
uniform float wet = 0.0;
uniform bool pel_on = false;                  // pelouse dense : UV2 = (part hors boue, herbe sèche)
uniform vec4 pel_vert = vec4(1.0, 1.14, 0.96, 1.14);     // seuils de vert peint du tapis puis de l'usure (bois : herbe olive, 0,8 à 0,95)
uniform sampler2D pel_tex : filter_linear_mipmap, repeat_enable;     // tapis vu de dessus, lu sans conversion (pas d'anisotropie : trop chère à 1 m)
uniform float shade_k = 0.0;                  // ombre portée précalculée (forêt de la Clairière, rangs du Champ de maïs)
uniform float grain = 1.0;                    // force du grain de l'enrobé (Skatepark : béton lissé, grain atténué)
uniform bool fissures = true;                 // faïençage de l'enrobé (HQ) ; faux au Skatepark : dalles de béton sciées
uniform bool usure = false;                   // Stade, Stade XL, Clairière : usure répétée tous les 32 m (R éclat de l'enrobé, G rugosité, B herbe rase ou dense)
uniform vec3 usure_c = vec3(1.9);
uniform float usure_plat = 1.0;               // 0 au Parking : la peinture garde ses taches, ses brûlures et ses traces
uniform float gloss = 1.0;                    // reflet du sol sec (Parking de jour : 0,4, le soleil bas blanchissait le bitume et effaçait le marquage)
uniform float relief = 1.0;                   // force du petit relief et du reflet (Champ de maïs : terre poudreuse, soleil rasant)
uniform vec3 shade_tint = vec3(0.36, 0.42, 0.55);
uniform vec2 shade_r = vec2(52.0, 66.0);     // elle prend le relais des vraies ombres entre ces deux distances (m)
uniform float couvert = 0.0;                 // sous-bois : part du ciel cachée là où tombe cette ombre (le sol mouillé ne l'y reflète pas)
uniform vec4 grain_r = vec4(28.0, 80.0, 0.41, 0.59);      // grain de l'atlas : fondu au loin (m), puis couture entre ses deux épaisseurs (étroite : une seule lecture presque partout)
uniform float lamp_k = 0.0;                   // City : force des lanternes au sol (0 : ailleurs)
uniform float rain = 0.0;
uniform bool ruts = false;                    // arène à boue : ornières creusées
uniform sampler2D rut_tex : filter_linear, repeat_disable;     // profondeur d'ornière (1 = 255 mm)
uniform sampler2D rut_lo : filter_nearest, repeat_disable;     // cases de 16 pixels : > 0 là où une trace existe ou passe à côté
uniform int rut_steps = 0;                    // couches de parallaxe (0 : Low)
uniform int sh_steps = 0;                     // pas de l'ombre propre
uniform float rut_gain = 1.0;                 // Low : pentes renforcées
uniform vec3 key_dir = vec3(-0.55, 0.75, -0.37);     // vers le soleil (Weather)
uniform float rain_t = 0.0;
uniform sampler2D ripples : filter_linear, repeat_disable;
// Casse auto après la pluie : aspect seulement, indépendant de `wet` (que la voiture lit pour
// l'adhérence). spill : x, z, rayon et force du reflet chaud du hangar dans les flaques.
uniform float after_rain = 0.0;
// Casse auto, Standard et plus : pellicule d'huile par plaques dans les flaques (0 = sans).
uniform float oil_film = 0.0;
uniform vec4 spill = vec4(0.0);
// Lampes de la Casse auto, calculées aux sommets (un tous les 0,5 m) au lieu de vraies lumières à chaque pixel :
// projecteur (place, axe) et lampe d'atelier, posés par CasseNight avec les mêmes valeurs que ses lumières ; phares
// posés par Weather : hl_pos = lampe (xyz) et force, hl_dir = axe du faisceau, hl_n = nombre de voitures éclairées (2 en
// Low, jusqu'à 6 en High).
uniform vec3 pj_pos = vec3(0.0);
uniform vec3 pj_dir = vec3(0.0, -1.0, 0.0);
uniform vec3 at_pos = vec3(0.0);
uniform int hl_n = 0;
uniform vec4 hl_pos[6];
uniform vec4 hl_dir[6];

// Variation large (macro.webp, tools/gen_macro.py, 48 m) : rouge le ton, vert le sec (+) ou l'humide (-), bleu les plaques
// usées. Une lecture, deux à partir de High, à la place des bruits calculés ; aucune en Low (macro_on = 0).
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform float macro_on = 0.0;
uniform vec2 macro_k = vec2(1.0);              // force du ton et de la teinte, force des plaques usées
uniform bool traits = false;                   // High et au-delà : bord des lignes peintes recoupé de près
uniform bool bord_tar = false;                 // High et au-delà, stades et bois : bord du bitume émietté
uniform float gris = 0.0;                      // Parking : vieil enrobé gris clair, la peinture reste
uniform bool brune = false;                    // Champ de maïs : terre brune, plus rouge brique

// Couleur moyenne de chaque case (tools/blender/post_tex.py) : herbe, enrobé, terre, sable.
const vec3 PM0 = vec3(0.07521, 0.10342, 0.02536);
const vec3 PM1 = vec3(0.19006, 0.19001, 0.18995);
const vec3 PM2 = vec3(0.14815, 0.09193, 0.04224);
const vec3 PM3 = vec3(0.28465, 0.21119, 0.12081);
const float RLT[4] = float[4](1.5, 1.5, 1.5, 2.0);                        // côté du carreau (m) : herbe, enrobé, terre, sable
const float RLE[4] = float[4](0.0478, 0.004, 0.0411, 0.0081);           // épaisseur de son relief (m)

#include "res://shaders/inc/front.gdshaderinc"

varying vec3 wp;
varying vec3 v_front;                         // calculé au sommet : l'ombre du front a un bord de 26 m
// Lumière reçue du projecteur, de l'atelier et des phares : un vecteur tourné vers la lampe, long comme l'éclairement
// de face (repère de vue). Le pixel n'a plus qu'à le multiplier par sa normale : le relief reste visible.
varying vec3 v_pj;
varying vec3 v_at;
varying vec3 v_hl;
varying float v_bg;                           // Casse auto : grandes plaques de terre détrempée
varying float v_up;                           // pente du terrain (la parallaxe s'efface sur les talus)
varying vec2 v_pel;                           // pelouse dense : part hors boue, herbe sèche

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Lampe de portée rng, énergie e et décroissance att, dans la direction l : même loi que les lumières de Godot.
vec3 lampe(vec3 l, float rng, float e, float att) {
	float d = max(length(l), 0.05), q = d / rng;
	q *= q;
	q = max(1.0 - q * q, 0.0);
	return l * (e * q * q * pow(d, -att - 1.0));
}
// Cône de demi-angle dont le cosinus est cut : 1 dans l'axe, 0 au bord.
float cone(vec3 l, vec3 dir, float cut, float k) {
	return 1.0 - pow(clamp((1.0 + dot(normalize(l), dir)) / (1.0 - cut), 0.0001, 1.0), k);
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_up = NORMAL.y;
	v_pel = UV2;
	v_front = df_front.z > 0.0 ? front_light(wp.xz) : vec3(1.0);
	v_pj = vec3(0.0);
	v_at = vec3(0.0);
	v_hl = vec3(0.0);
	v_bg = 0.0;
	if (after_rain > 0.5) {
		v_bg = vn2(wp.xz * 0.05 + 31.0) * 0.55 + vn2(wp.xz * 0.13 + 3.1) * 0.3 + vn2(wp.xz * 0.42 + 8.0) * 0.15;
		vec3 l = pj_pos - wp;
		v_pj = (VIEW_MATRIX * vec4(lampe(l, 70.0, 24.0, 0.8) * cone(l, pj_dir, 0.891, 2.2), 0.0)).xyz;
		v_at = (VIEW_MATRIX * vec4(lampe(at_pos - wp, 28.0, 17.0, 1.3), 0.0)).xyz;
		vec3 s = vec3(0.0);
		for (int i = 0; i < hl_n; i++) {
			l = hl_pos[i].xyz - wp;
			s += lampe(l, 48.0, 4.34 * hl_pos[i].w, 0.32) * cone(l, normalize(hl_dir[i].xyz - vec3(0.0, 0.1, 0.0)), 0.8776, 1.5);
		}
		v_hl = (VIEW_MATRIX * vec4(s, 0.0)).xyz;
	}
}

// vn2 et sa pente (y, z) en un seul calcul.
vec3 vn2_d(vec2 p) {
	vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f), du = 6.0 * f * (1.0 - f);
	float a = hs2(i), b = hs2(i + vec2(1.0, 0.0)), c = hs2(i + vec2(0.0, 1.0)), d = hs2(i + vec2(1.0, 1.0));
	return vec3(mix(mix(a, b, u.x), mix(c, d, u.x), u.y), du * vec2(mix(b - a, d - c, u.y), mix(c - a, d - b, u.x)));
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

// Hauteur 0 à 1 de la case o au point u (en carreaux).
float rl_h(vec2 u, vec2 o, float lod) {
	return clamp((textureLod(atlas_albedo, a_uv(u, o, min(exp2(lod) * 0.5 / float(textureSize(atlas_albedo, 0).x), 0.24)), lod).a - 0.4) * 1.6667, 0.0, 1.0);
}
#include "res://shaders/inc/relief.gdshaderinc"

// À la limite de deux matières, la plus haute recouvre l'autre.
float rl_w(float w, float a) {
	a *= a;
	return w > 0.97 ? 1.0 : 0.05 + a * a;
}

// Une case de l'atlas (macro PS du jeu web).
void ps(float w, vec2 o, float t, vec3 pm, vec2 q1, vec2 q2, vec2 dx1, vec2 dy1, vec2 dx2, vec2 dy2, float bl,
		inout vec4 al_s, inout vec3 nr_s, inout float ws) {
	if (w > 0.01) {
		vec2 k = vec2(1.0, -1.0) * (0.4921875 / t);
		float h1 = min(max(length(dx1 * k), length(dy1 * k)), 0.24);
		float h2 = min(max(length(dx2 * k), length(dy2 * k)), 0.24);
		vec2 a1 = a_uv(q1 / t, o, h1), a2 = a_uv(q2 / t, o, h2);
		vec4 al = mix(textureGrad(atlas_albedo, a1, dx1 * k, dy1 * k), textureGrad(atlas_albedo, a2, dx2 * k, dy2 * k), bl);
		vec3 n2 = textureGrad(atlas_normal, a2, dx2 * k, dy2 * k).rgb;
		n2.xy = (n2.xy - 0.5) * RL_R + 0.5;      // pente ramenée dans le repère du monde
		vec3 nr = mix(textureGrad(atlas_normal, a1, dx1 * k, dy1 * k).rgb, n2, bl);
		w *= rl_w(w, al.a);
		al_s += w * vec4(pow(al.rgb, vec3(2.2)) / pm, al.a);
		nr_s += w * nr;
		ws += w;
	}
}

// La même, une seule des deux épaisseurs : hors de la couture, quand elle est étroite.
void ps1(float w, vec2 o, float t, vec3 pm, vec2 q, vec2 dx, vec2 dy, bool un, inout vec4 al_s, inout vec3 nr_s, inout float ws) {
	if (w > 0.01) {
		vec2 k = vec2(1.0, -1.0) * (0.4921875 / t);
		vec2 a = a_uv(q / t, o, min(max(length(dx * k), length(dy * k)), 0.24));
		vec4 al = textureGrad(atlas_albedo, a, dx * k, dy * k);
		vec3 nr = textureGrad(atlas_normal, a, dx * k, dy * k).rgb;
		if (!un) {
			nr.xy = (nr.xy - 0.5) * RL_R + 0.5;
		}
		w *= rl_w(w, al.a);
		al_s += w * vec4(pow(al.rgb, vec3(2.2)) / pm, al.a);
		nr_s += w * nr;
		ws += w;
	}
}

// ---- xHigh : pavage hexagonal (Mikkelsen, « Practical Real-Time Hex-Tiling », 2022) ----
// Le plan est coupé en triangles ; chaque sommet porte un décalage et une rotation au hasard
// de la case de l'atlas. Un point lit la case depuis les 3 sommets de son triangle et fond les
// trois lectures (poids^7 : fondu étroit, le contraste du détail est conservé). Les normales
// de détail sont retournées avec la rotation. Les dérivées sont passées à textureGrad (pas de
// couture).
const float HX_EXP = 7.0;

vec2 hx_hash(vec2 v) {
	return fract(sin(vec2(dot(v, vec2(127.1, 311.7)), dot(v, vec2(269.5, 183.3)))) * 43758.5453);
}

// Triangle du pavage : poids barycentriques w et numéros v1, v2, v3 de ses 3 sommets.
void hx_grid(vec2 st, out vec3 w, out vec2 v1, out vec2 v2, out vec2 v3) {
	st *= 3.4641016;                                    // 2 * racine de 3
	vec2 sk = vec2(st.x, 1.15470054 * st.y - 0.57735027 * st.x);
	vec2 id = floor(sk);
	vec3 t = vec3(fract(sk), 0.0);
	t.z = 1.0 - t.x - t.y;
	float s = step(0.0, -t.z);
	float s2 = 2.0 * s - 1.0;
	w = max(vec3(-t.z * s2, s - t.y * s2, s - t.x * s2), vec3(0.0));
	v1 = id + vec2(s);
	v2 = id + vec2(s, 1.0 - s);
	v3 = id + vec2(1.0 - s, s);
}

// Centre d'un sommet du pavage (dans la même échelle que st).
vec2 hx_cen(vec2 v) {
	return vec2(v.x + 0.5 * v.y, v.y / 1.15470054) / 3.4641016;
}

// Une lecture (un sommet) : albedo et normale (retournée de la rotation), pondérées par wt.
// Toujours exécutée pour les 3 sommets : une lecture sautée quand son poids est faible
// (branchement différent d'un pixel à l'autre) dessinait des points sombres le long des arêtes.
void hx_tap(vec2 v, float wt, vec2 st, vec2 dsx, vec2 dsy, vec2 o, float h, inout vec4 al, inout vec3 nr) {
	vec2 rnd = hx_hash(v);
	vec2 hh = hx_hash(v + 17.3);
	float a = (hh.x * 2.0 - 1.0) * 3.14159265;
	float c = cos(a), s = sin(a);
	mat2 r = mat2(vec2(c, s), vec2(-s, c));
	// Un hexagone sur deux montre la case agrandie 1,4 fois (comme le second échantillon du
	// détail ordinaire) : la taille des brins et des granulats varie.
	float zm = mix(1.0, 0.71, step(0.5, hh.y));
	vec2 cen = hx_cen(v);
	vec2 u = (r * (st - cen) + cen) * zm + rnd;
	vec2 k = vec2(1.0, -1.0) * 0.4921875;
	vec2 gx = (r * dsx) * k * zm;
	vec2 gy = (r * dsy) * k * zm;
	vec2 uv = a_uv(u, o, h * zm);
	vec3 n = textureGrad(atlas_normal, uv, gx, gy).rgb;
	vec2 tn = n.rg * 2.0 - 1.0;
	tn = vec2(c * tn.x + s * tn.y, -s * tn.x + c * tn.y);
	al += wt * textureGrad(atlas_albedo, uv, gx, gy);
	nr += wt * vec3(tn * 0.5 + 0.5, n.b);
}

// Une case de l'atlas en pavage hexagonal (équivalent de ps()).
void psx(float w, vec2 o, float t, vec3 pm, vec2 p, vec2 dpx, vec2 dpy,
		inout vec4 al_s, inout vec3 nr_s, inout float ws) {
	if (w > 0.01) {
		vec2 st = p / t;
		vec2 dsx = dpx / t, dsy = dpy / t;
		vec2 k = vec2(1.0, -1.0) * 0.4921875;
		float h = min(max(length(dsx * k), length(dsy * k)), 0.24);
		vec3 hw;
		vec2 v1, v2, v3;
		hx_grid(st, hw, v1, v2, v3);
		vec3 wt = pow(hw, vec3(HX_EXP));
		wt /= wt.x + wt.y + wt.z;
		vec4 al = vec4(0.0);
		vec3 nr = vec3(0.0);
		hx_tap(v1, wt.x, st, dsx, dsy, o, h, al, nr);
		hx_tap(v2, wt.y, st, dsx, dsy, o, h, al, nr);
		hx_tap(v3, wt.z, st, dsx, dsy, o, h, al, nr);
		w *= rl_w(w, al.a);
		al_s += w * vec4(pow(al.rgb, vec3(2.2)) / pm, al.a);
		nr_s += w * nr;
		ws += w;
	}
}

// Matière et épaisseur qui dominent au point p : coin o de la case, côté t, épaisseur e, repère (J, c) du carreau ; rend la
// force du relief, nulle sur les coutures.
float rl_sel(vec2 p, vec4 m, float bl, out vec2 o, out float t, out float e, out mat2 J, out vec2 c) {
	float w = m.x;
	o = vec2(0.0, 0.5);
	t = RLT[0];
	e = RLE[0];
	if (m.y > w) { w = m.y; o = vec2(0.5); t = RLT[1]; e = RLE[1]; }
	if (m.z > w) { w = m.z; o = vec2(0.0); t = RLT[2]; e = RLE[2]; }
	if (m.w > w) { w = m.w; o = vec2(0.5, 0.0); t = RLT[3]; e = RLE[3]; }
	float k = smoothstep(0.5, 0.85, w);
	if (xq) {
		vec3 hw;
		vec2 v1, v2, v3;
		hx_grid(p / t, hw, v1, v2, v3);
		float b = hw.x;
		if (hw.y > b) { b = hw.y; v1 = v2; }
		if (hw.z > b) { b = hw.z; v1 = v3; }
		vec2 hh = hx_hash(v1 + 17.3), cen = hx_cen(v1);
		float a = (hh.x * 2.0 - 1.0) * 3.14159265, zm = mix(1.0, 0.71, step(0.5, hh.y));
		mat2 r = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
		J = r * (zm / t);
		c = (cen - r * cen) * zm + hx_hash(v1);
		return k * smoothstep(0.36, 0.5, b);
	}
	J = bl < 0.5 ? mat2(vec2(1.0 / t, 0.0), vec2(0.0, 1.0 / t)) : RL_R * (0.71 / t);
	c = bl < 0.5 ? vec2(0.0) : vec2(0.37 / t);
	return k * smoothstep(0.0, 0.5, abs(bl * 2.0 - 1.0));
}

// Fissures du goudron (cellules de Voronoï, HQ).
float cracks(vec2 p) {
	float cm = smoothstep(0.55, 0.75, vn2(p * 0.21 + 2.0));      // là où elles se voient seulement
	if (cm <= 0.0) {
		return 0.0;
	}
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
	return (1.0 - smoothstep(0.0, 0.03, d2 - d1)) * cm;
}

// Ciel de la Casse auto (photo ember) tel qu'une flaque le renvoie, au-dessus des gradins : braise à l'ouest, bleu nuit
// ailleurs. Même formule dans docs/index.html (emS).
vec3 ember_sky(vec3 r) {
	float w = max(-r.x, 0.0) / max(length(r.xz), 0.001);
	return vec3(0.77, 0.31, 0.1) * pow(w, 2.5) * exp((0.12 - max(r.y, 0.12)) * 5.0) + vec3(0.01, 0.02, 0.07);
}

float rut(vec2 p) { return texture(rut_tex, (p + g_origin) / g_size).r * 0.255; }

const vec3 W = vec3(0.9, 0.3, -0.6);
// Peinture du sol (8 cm par point) vue de près : le bord flou d'une ligne est recoupé entre les deux couleurs les plus
// opposées à 17 cm autour (échelle W : blanc, jaune, orange et bleu s'écartent du gris), puis émietté par le grain.
// gl : pente de la peinture par mètre, pour ne rien lire sur le bitume nu. Même calcul dans docs/index.html (map_fragment du sol).
vec3 trait_net(vec3 c, float gl, vec2 uv, vec2 ex, vec2 ey, vec2 p, float px, float d0) {
	vec3 hi = c, lo = c;
	float l = dot(c, W), lh = l, ll = l;
	for (int i = 0; i < 4; i++) {
		vec2 o = i < 2 ? vec2(float(i) * 2.0 - 1.0, 0.0) : vec2(0.0, float(i) * 2.0 - 5.0);
		vec3 q = srgb_lin(textureGrad(ground_col, uv + o * 0.17 / g_size, ex, ey).rgb);
		float lq = dot(q, W);
		if (lq > lh) { lh = lq; hi = q; }
		if (lq < ll) { ll = lq; lo = q; }
	}
	float k = gl * smoothstep(0.05, 0.16, lh - ll) * (1.0 - smoothstep(20.0, 34.0, d0));
	if (k <= 0.0) {
		return c;
	}
	float f = clamp(px * 4.0, 0.07, 0.5);
	return mix(c, mix(lo, hi, smoothstep(0.5 - f, 0.5 + f, (l - ll) / (lh - ll) + (vn2(p * 47.0) - 0.5) * 0.2 + (vn2(p * 13.0) - 0.5) * 0.06)), k);
}

void fragment() {
	// Matériaux Low et Standard : le jeu web peint le sol à 8 pixels par mètre (6 dans le XL)
	// au lieu de 12 (9) et dessine ses textures de détail deux fois plus petites ; on lit les
	// mêmes images un peu plus floues (niveau de détail +0,585 = log2(12 / 8), +1 pour le
	// détail), sinon le sol est plus fin et plus bruité que celui du jeu web.
	float gb = hq ? 0.0 : 0.585;
	float db = hq ? 0.0 : 1.0;
	vec2 uvg = (wp.xz + g_origin) / g_size;
	if (after_rain > 0.5) {      // talus de la Casse auto : hors de l'aire, la peinture se replie en miroir (sans traînées)
		uvg = mix(abs(uvg), 2.0 - uvg, vec2(greaterThan(uvg, vec2(1.0))));
	}
	vec4 rt = texture(ground_rt, uvg);
	float v_tar = lamp_k > 0.0 ? 1.0 : rt.g;      // City : tout est enrobé ou pierre, le canal G sert aux îlots
	vec2 p = wp.xz, p0 = wp.xz;
	float px = max(length(dFdx(p0)), length(dFdy(p0)));
	float tar0 = v_tar;
	if (bord_tar) {      // bord du bitume émietté sur quelques centimètres, au lieu d'un dégradé d'un mètre
		float f = clamp(px, 0.1, 0.5);
		if (tar0 > 0.002 && tar0 < 0.998) {
			v_tar = smoothstep(0.5 - f, 0.5 + f, tar0 + ((vn2(p * 1.7) - 0.5) * 0.3 + (vn2(p * 7.0) - 0.5) * 0.3 + (vn2(p * 29.0) - 0.5) * 0.16) * min(1.0, 6.0 * tar0 * (1.0 - tar0)));
		}
	}
	vec2 ddx = dFdx(p0), ddy = dFdy(p0);
	// ---- ornières de la boue : rien à lire sur sol intact (carte grossière à 0), sur le goudron ou sous le pixel
	float d_d = 0.0, d_m = 0.0, d_sh = 0.0, d_pk = 0.0, d_out = 1.0, d_in = 1.0, d_bm = 0.0;
	vec2 g_d = vec2(0.0);
	bool moved = false;
	if (ruts) {
		float rk = (1.0 - smoothstep(0.2, 0.55, max(length(ddx), length(ddy)))) * (1.0 - smoothstep(0.3, 0.7, v_tar));
		if (rk > 0.0 && texture(rut_lo, uvg).r > 0.0) {
			d_d = rut(p);
			vec3 cv = wp - CAMERA_POSITION_WORLD;
			float dc = length(cv);
			// Parallaxe courte : le rayon descend dans le creux jusqu'à toucher son fond ou sa paroi.
			if (rut_steps > 0 && d_d > 0.002 && dc < 26.0) {
				vec3 v = cv / dc;
				vec2 off = v.xz / max(-v.y, 0.07) * (1.0 - smoothstep(18.0, 26.0, dc)) * smoothstep(0.8, 0.96, v_up) * rk;
				float dl = 0.11 / float(rut_steps);
				float l = 0.0, pl = 0.0, pd = d_d, dd = d_d;
				for (int i = 0; i < 24; i++) {
					if (i >= rut_steps) break;
					l += dl;
					dd = rut(p0 + off * l);
					if (l >= dd) break;
					pl = l;
					pd = dd;
				}
				float a = pd - pl, b = l - dd;
				p = p0 + off * mix(pl, l, clamp(a / max(a + b, 0.00001), 0.0, 1.0));
				d_d = rut(p);
				moved = true;
			}
			// Pente (4 lectures à un pixel de la carte) et ombre propre du creux vers le soleil.
			float dE = rut(p + vec2(0.125, 0.0)), dW = rut(p - vec2(0.125, 0.0)), dS = rut(p + vec2(0.0, 0.125)), dN = rut(p - vec2(0.0, 0.125));
			if (sh_steps > 0 && d_d > 0.004) {
				float te = max(key_dir.y, 0.001) / max(length(key_dir.xz), 0.001);
				vec2 ld = normalize(key_dir.xz) * min(d_d / te, 0.5) / float(sh_steps);
				for (int i = 1; i <= 8; i++) {
					if (i > sh_steps) break;
					float ry = d_d * (1.0 - float(i) / float(sh_steps));
					d_sh = max(d_sh, smoothstep(0.0, 0.012, ry - rut(p + ld * float(i))));
				}
				d_sh *= rk;
			}
			d_d *= rk;
			float da = (dE + dW + dS + dN) * 0.25 * rk;
			d_m = (d_d + da) * 0.5;                                    // profondeur lissée (teintes)
			d_out = 1.0 - smoothstep(0.0, 0.008, d_d);                 // hors du creux
			d_bm = smoothstep(0.0, 0.008, da - d_d) * d_out;           // bourrelet
			g_d = vec2(dE - dW, dS - dN) * 4.0 * rk;
			// Le premier centimètre (herbe, terre ferme) garde le sillon peint ; plus bas, la roue a tout lissé.
			d_pk = 1.0 - exp(-max(d_m - 0.004, 0.0) / 0.02);
			d_in = 1.0 - smoothstep(0.01, 0.03, da);
		}
	}
	vec3 c = srgb_lin(texture(ground_col, uvg, gb).rgb);
	if (moved) {
		float gm = hq ? 1.0 : 1.5;                                     // même flou que gb
		c = srgb_lin(textureGrad(ground_col, (p + g_origin) / g_size, ddx * gm / g_size, ddy * gm / g_size).rgb);
	}
	float gl = 0.0;
	if (traits) {
		float l0 = dot(c, W);
		gl = smoothstep(0.07, 0.15, max(abs(dFdx(l0)) / max(length(dFdx(p0)), 1e-5), abs(dFdy(l0)) / max(length(dFdy(p0)), 1e-5)));
	}
	if (gl > 0.0 && !moved && v_tar > 0.3 && length(VERTEX) < 34.0) {
		c = trait_net(c, gl, uvg, ddx / g_size, ddy / g_size, p, px, length(VERTEX));
	}
	if (bord_tar) {      // la peinture fond l'herbe et le bitume sur un mètre : gris d'un côté, herbe de l'autre
		float q = smoothstep(0.97, 1.06, c.g / max(c.r, 0.002));
		c = mix(c, vec3(dot(c, vec3(0.3, 0.6, 0.1))), v_tar * q);
		c = mix(c, vec3(0.078, 0.112, 0.015), (1.0 - v_tar) * q * smoothstep(0.02, 0.4, tar0));
	}
	float gr = smoothstep(1.05, 1.32, c.g / max(c.r, 0.002)) * (1.0 - v_tar);
	float md = (1.0 - gr) * (1.0 - v_tar);
	float g_h = 0.0, g_wt = 0.0, g_ck = 0.0, g_am = 0.0, g_pr = 0.8, g_pf = 0.0;
	vec2 g_pn = vec2(0.0);
	float g_rs = 0.0;                   // ombre propre du relief
	float dist = length(VERTEX);
	vec3 c0 = c;                        // peinture seule, avant le grain
	if (pbr) {
		float fdd = 1.0 - smoothstep(grain_r.x, grain_r.y, dist);
		vec4 al_s = vec4(0.0);
		vec3 nr_s = vec3(0.0);
		float ws = 0.0;
		// ---- relief : p glisse jusqu'au point que le regard touche ; les dérivées restent celles du sol non déplacé (pas de couture)
		float bl = smoothstep(grain_r.z, grain_r.w, vn2(p * 0.09 + 3.0));
		float sa = sand * smoothstep(0.1, 0.2, dot(c, vec3(0.3333)));
		float r_k = 0.0, r_t, r_e, r_lod = 0.0;
		vec2 r_o, r_c, r_u;
		mat2 r_j;
		if (rl_steps + rl_sh > 0 && dist < rl_dist) {      // Casse auto : relief sans ombre propre (rl_sh = 0)
			r_k = rl_sel(p, vec4(gr, v_tar, md * (1.0 - sa), md * sa), bl, r_o, r_t, r_e, r_j, r_c) * (1.0 - smoothstep(rl_dist * 0.45, rl_dist, dist));
			r_u = r_j * p + r_c;
			r_lod = max(log2(sqrt(length(ddx) * length(ddy)) * length(r_j[0]) * 0.4921875 * float(textureSize(atlas_albedo, 0).x)), 0.0);
			if (rl_steps > 0 && r_k > 0.01) {
				float h0;
				p += rl_march(r_u, r_o, r_j, r_e * r_k, normalize(wp - CAMERA_POSITION_WORLD), r_lod, h0);
				g_rs = rl_shadow(r_u, r_o, r_j, r_e, key_dir, h0, r_lod) * r_k;
			}
		}
		if (xq) {
			if (fdd > 0.0) {
				psx(gr, vec2(0.0, 0.5), RLT[0], PM0, p, ddx, ddy, al_s, nr_s, ws);
				psx(v_tar, vec2(0.5, 0.5), RLT[1], PM1, p, ddx, ddy, al_s, nr_s, ws);
				psx(md * (1.0 - sa), vec2(0.0, 0.0), RLT[2], PM2, p, ddx, ddy, al_s, nr_s, ws);
				psx(md * sa, vec2(0.5, 0.0), RLT[3], PM3, p, ddx, ddy, al_s, nr_s, ws);
			}
		} else {
			vec2 q1 = p, q2 = RL_R * p * 0.71 + 0.37;
			mat2 r2 = RL_R * 0.71;
			vec2 dx1 = ddx, dy1 = ddy, dx2 = r2 * ddx, dy2 = r2 * ddy;
			if (fdd > 0.0 && (bl <= 0.0 || bl >= 1.0)) {
				bool un = bl <= 0.0;
				vec2 q = un ? q1 : q2, dx = un ? dx1 : dx2, dy = un ? dy1 : dy2;
				ps1(gr, vec2(0.0, 0.5), RLT[0], PM0, q, dx, dy, un, al_s, nr_s, ws);
				ps1(v_tar, vec2(0.5, 0.5), RLT[1], PM1, q, dx, dy, un, al_s, nr_s, ws);
				ps1(md * (1.0 - sa), vec2(0.0, 0.0), RLT[2], PM2, q, dx, dy, un, al_s, nr_s, ws);
				ps1(md * sa, vec2(0.5, 0.0), RLT[3], PM3, q, dx, dy, un, al_s, nr_s, ws);
			} else if (fdd > 0.0) {      // au-delà du fondu, plus rien à lire
				ps(gr, vec2(0.0, 0.5), RLT[0], PM0, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
				ps(v_tar, vec2(0.5, 0.5), RLT[1], PM1, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
				ps(md * (1.0 - sa), vec2(0.0, 0.0), RLT[2], PM2, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
				ps(md * sa, vec2(0.5, 0.0), RLT[3], PM3, q1, q2, dx1, dy1, dx2, dy2, bl, al_s, nr_s, ws);
			}
		}
		al_s /= max(ws, 0.001);
		nr_s /= max(ws, 0.001);
		g_pn = (nr_s.rg * 2.0 - 1.0) * fdd * mix(1.0, grain, v_tar);
		g_pr = nr_s.b;
		g_pf = fdd;
		c *= mix(vec3(1.0), clamp(al_s.rgb, 0.0, 3.0), fdd * 0.92 * mix(1.0, grain, v_tar));
		if (rl_steps == 0 && r_k > 0.01) {      // Standard : une lecture vers le soleil, depuis la hauteur déjà lue
			g_rs = rl_shadow(r_u, r_o, r_j, r_e, key_dir, clamp((al_s.a - 0.4) * 1.6667, 0.0, 1.0), r_lod) * r_k;
		}
		c *= 1.0 - 0.5 * g_rs;
		if (macro_on > 0.5) {
			vec3 mc = texture(macro_tex, p * 0.0208).rgb - vec3(0.5, 0.5, 0.0);
			if (hq) {
				mc.rg += (texture(macro_tex, mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p * 0.079 + 0.31).rg - 0.5) * 0.55;
			}
			mc *= macro_k.xxy;
			float dr = clamp(mc.g * 2.4, 0.0, 1.0), fr = clamp(-mc.g * 2.4, 0.0, 1.0);
			c *= 1.0 + mc.r * (gr * 0.95 + v_tar * 0.62 + md * 0.7);
			c *= mix(vec3(1.0), mix(vec3(1.0), vec3(1.26, 1.07, 0.72), dr * 0.75) * mix(vec3(1.0), vec3(0.74, 0.9, 0.86), fr * 0.8), gr);
			c *= mix(vec3(1.0), mix(vec3(1.0), vec3(1.09, 1.02, 0.92), dr) * mix(vec3(1.0), vec3(0.93, 0.99, 1.07), fr), v_tar);
			c *= mix(vec3(1.0), mix(vec3(1.0), vec3(1.22, 1.17, 1.08), dr * 0.8) * mix(vec3(1.0), vec3(0.72, 0.72, 0.76), fr * 0.8), md);
			c *= 1.0 - mc.b * (0.2 * gr + 0.13 * v_tar + 0.12 * md);
			c *= 1.0 + gris * v_tar * (1.0 - smoothstep(0.08, 0.22, dot(c0, vec3(0.3333))));
			if (brune) {
				c = mix(vec3(dot(c, vec3(0.34, 0.55, 0.11))), c, 0.52) * vec3(1.08, 0.98, 0.76);
			}
		}
		if (hq && v_tar > 0.01) {
			g_ck = usure || !fissures ? 0.0 : cracks(p);
			c *= 1.0 - g_ck * 0.45 * v_tar;
		}
	} else {
		p = p0;
		vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p;
		vec2 r2 = mat2(vec2(0.6, 0.8), vec2(-0.8, 0.6)) * p;
		// Herbe et terre (dt, mi, d) : pas lues en City, où tout est enrobé.
		vec3 dt = vec3(0.0), mi = vec3(0.0);
		float d = 0.0;
		if (lamp_k <= 0.0) {
			dt = mix(texture(det_tex, fy(p / 2.3), db).rgb, texture(det_tex, fy(q / 3.6 + 0.37), db).rgb, smoothstep(0.3, 0.7, vn2(p * 0.13 + 3.0)));
			mi = texture(det_tex, fy(r2 / 0.85 + 0.13), db).rgb;
			d = vn2(p * 1.7) * 0.5 + vn2(p * 4.3) * 0.3 + vn2(p * 11.0) * 0.2;
		}
		float as, am;
		if (usure) {      // le grain vient de la matière déjà lue
			as = 0.5 + (dt.b - 0.49) * 1.65;
			am = 0.5 + (mi.b - 0.49) * 1.65;
		} else {
			as = texture(asp_tex, fy(p / 1.7), db).r * 0.6 + texture(asp_tex, fy(q / 4.3), db).r * 0.4;
			am = texture(asp_tex, fy(r2 / 0.55 + 0.71), db).r;
		}
		g_h = dt.r * gr + dt.b * md * 0.7 + as * v_tar * 0.5;
		c *= mix(0.86 + 0.28 * d, mix(1.0, 0.62 + 0.76 * as, grain), v_tar);
		c *= mix(1.0, 0.42 + 1.3 * dt.r, gr);
		c = mix(c, c * vec3(1.4, 1.18, 0.5), dt.g * gr * 0.55);
		c *= mix(1.0, 0.68 + 0.64 * dt.b, md);
		float fd = 1.0 - smoothstep(5.0, 24.0, dist);
		vec3 gc = c * mix(1.0, 0.6 + 0.8 * mi.r, fd * 0.7);
		vec3 mc = c * mix(1.0, 0.65 + 0.7 * mi.b, fd * 0.7);
		vec3 ac = c * mix(1.0, 0.75 + 0.5 * am, fd * 0.8 * grain);
		if (hq) {
			float pt = vn2(p * 0.045 + 11.0), pt2 = vn2(p * 0.31 + 4.0);
			gc *= mix(vec3(1.0), vec3(1.16, 1.07, 0.66), smoothstep(0.55, 0.8, pt) * 0.5);
			gc *= mix(1.0, 0.8, smoothstep(0.5, 0.75, pt2) * 0.55);
			gc = mix(gc, vec3(0.8, 0.76, 0.5), step(0.987, hs2(floor(p * 9.0))) * fd * 0.45);
			mc *= mix(1.0, 0.82, smoothstep(0.45, 0.7, vn2(p * 1.3 + 6.0)) * 0.5);
			if (v_tar > 0.01) {
				g_ck = usure || !fissures ? 0.0 : cracks(p);
				ac *= (1.0 - g_ck * 0.45) * (1.0 - smoothstep(0.62, 0.8, vn2(p * 0.37 + 9.0)) * 0.2);
				g_am = step(0.92, am) * fd;
				ac += vec3(0.05) * g_am;
			}
		}
		c = (gc * gr + mc * md + ac * v_tar) / max(gr + md + v_tar, 0.001);
		g_h += ((mi.r * gr + mi.b * md) * 0.55 + am * v_tar * 0.4) * fd - g_ck * v_tar * 0.5;
	}
	float us_r = 0.0;
	if (usure) {
		vec3 us = texture(asp_tex, mat2(vec2(0.96, -0.28), vec2(0.28, 0.96)) * p * 0.03125).rgb;
		us_r = (us.g - 0.5) * v_tar;
		float a = dot(pbr ? c0 : c, vec3(0.3333));          // sur la peinture seule, sinon le grain de l'atlas serait aplani ; mouchetures de la peinture du sol resserrées (plus claires ici que dans le canvas du web : 0.72, 0.09, 0.2)
		c *= mix(1.0, clamp(mix(0.043, 0.084, macro_on) / max(a, 0.01), 0.4, mix(1.7, 2.8, macro_on)), v_tar * usure_plat * mix(0.85, 0.96, g_pf) * (1.0 - smoothstep(0.12, 0.26, a)));
		c *= mix(1.0, clamp(0.05 / max(a, 0.01), 0.35, 1.0), md * 0.8);      // taches claires de la terre atténuées
		c *= mix(vec3(1.0), us.r * usure_c, v_tar) * mix(1.0, 0.72 + 0.56 * us.b, md);
		vec3 gc = mix(mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, mix(1.0, 0.84, macro_on)) * mix(vec3(0.68, 0.6, 0.62), vec3(1.08, 1.02, 0.9), macro_on), vec3(dot(c, vec3(0.35, 0.6, 0.05))) * mix(vec3(1.12, 0.88, 0.42), vec3(1.42, 1.18, 0.6), macro_on), smoothstep(0.62, 0.2, us.b) * 0.6) * (0.56 + 0.8 * us.b);
		c = mix(c, gc, gr);
	}
	if (pel_on) {
		float vert = c0.g / max(c0.r, 0.002);
		// Tapis : hors boue et là où la peinture reste verte (traces et ornières se voient toujours) ; chaque point lit
		// l'un de deux carreaux tournés, la clarté des grandes variations déjà calculées est gardée.
		float w = v_pel.x * smoothstep(pel_vert.x, pel_vert.y, vert) * (1.0 - v_tar);
		if (w > 0.01) {
			const mat2 RP = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));
			bool k = vn2(p * 0.6 + 5.0) > 0.5;
			vec3 t = textureGrad(pel_tex, k ? RP * wp.xz / 2.5 + 0.37 : wp.xz / 1.7, k ? RP * ddx / 2.5 : ddx / 1.7, k ? RP * ddy / 2.5 : ddy / 1.7).rgb;
			float se = v_pel.y;
			c = mix(c, t * t * (0.7 + 0.3 * t) * vec3(1.2 + 0.6 * se, 1.02 + 0.12 * se, 0.86 - 0.16 * se)
				* mix(1.02, 1.35, smoothstep(7.0, 34.0, dist)) * mix(1.0, clamp(dot(c, vec3(0.3, 0.6, 0.1)) * 6.0, 0.6, 1.5), 0.4), w);
		}
		// Usure : l'herbe foulée jaunit puis laisse voir la terre, à mesure que l'ornière se creuse.
		float wr = clamp((d_d - 0.002) / 0.018, 0.0, 1.0);
		if (wr > 0.0) {
			float ga = smoothstep(pel_vert.z, pel_vert.w, vert) * (1.0 - v_tar);
			c = mix(c, dot(c, vec3(0.3, 0.6, 0.1)) * vec3(1.3, 1.06, 0.5), smoothstep(0.0, 0.45, wr) * ga);
			c = mix(c, vec3(0.075, 0.047, 0.025) * (0.7 + 0.6 * vn2(p * 9.0)), smoothstep(0.35, 1.0, wr) * ga * 0.85);
		}
	}
	float pm = wet > 0.0 ? smoothstep(0.52, 0.7, vn2(p * 0.09 + 7.0)) * wet : 0.0;
	c *= 1.0 - 0.28 * wet - 0.22 * pm;
	g_wt = max(wet * 0.7, pm);
	c *= mix(vec3(1.0), shade_tint, rt.b * shade_k * smoothstep(shade_r.x, shade_r.y, dist));
	float g_pd = 0.0, g_dm = 0.0;
	vec3 g_nz = vec3(0.5, 0.0, 0.0);      // grain de la terre et sa pente (Casse auto)
	if (after_rain > 0.5) {
		// Terre battue détrempée par plaques, flaques peu profondes dans les creux, croûte plus claire
		// et plus sèche entre les deux : trois brillances différentes, aucune uniforme.
		g_pd = smoothstep(0.585, 0.64, v_bg) * (1.0 - v_tar);
		g_dm = smoothstep(0.42, 0.55, v_bg) * (1.0 - v_tar);
		// Terre détrempée : désaturée et refroidie par la lune (la chaleur ne vient que de l'atelier).
		float lum = dot(c, vec3(0.3, 0.5, 0.2));
		c = mix(vec3(lum) * vec3(0.8, 0.88, 1.08), c, 0.5);
		c = mix(c * vec3(0.7, 0.74, 0.86), c * vec3(0.44, 0.47, 0.58), g_dm);
		c = mix(c, vec3(0.022, 0.03, 0.042), g_pd * 0.8);
		g_wt = max(g_wt, g_dm * 0.3);
	}
	// Ornières : fond tassé plus sombre, bourrelet plus clair, creux dans l'ombre.
	c = mix(c, c * vec3(0.72, 0.7, 0.68), d_pk * 0.7);
	c *= 1.0 + 0.1 * clamp(length(g_d) * 2.0, 0.0, 1.0) * (1.0 - d_pk) + 0.14 * d_bm;
	c *= 1.0 - (rut_steps > 0 ? 0.16 : 0.3) * smoothstep(0.0, 0.08, d_m);
	c *= 1.0 - 0.5 * d_sh;
	if (df_front.z > 0.0) {
		c *= v_front;              // Champ de maïs : ombre du front qui traverse l'arène
	}
	ALBEDO = df_out(c);

	// Rugosité : roughness 1 × rTex, puis les retouches du jeu web.
	float rf = rt.r;
	rf = mix(rf, 0.8 + 0.12 * hs2(floor(p * 30.0)), v_tar);
	rf = mix(rf, 0.42, g_am * v_tar);
	rf = mix(rf, max(g_pr, 0.5), g_pf * 0.6);
	rf = mix(rf, 1.0, g_ck * v_tar);
	rf = mix(rf, 0.6, d_pk * 0.6 * step(0.99, relief));       // boue lissée au fond (pas la terre poudreuse du Champ de maïs)
	if (usure) {
		rf = clamp(rf + us_r, 0.3, 1.0);
	}
	rf = mix(rf, 0.13, g_wt);
	ROUGHNESS = rf;
	METALLIC = 0.0;
	SPECULAR = 0.5 * relief * mix(gloss * (usure ? mix(0.3, 1.0, v_tar) : 1.0), 1.0, wet) * (1.0 - g_pd) * (1.0 - couvert * rt.b);      // flaque : son miroir est calculé plus bas

	// Relief : carte de bosses (bumpScale 0,05) comme three.js (dHdxy_fwd, perturbNormalArb).
	vec2 dstx = dFdx(uvg), dsty = dFdy(uvg);
	float hll = 0.05 * texture(ground_bump, uvg, gb).r;
	float dbx = 0.05 * texture(ground_bump, uvg + dstx, gb).r - hll + dFdx(g_h) * (hq ? 0.036 : 0.022);
	float dby = 0.05 * texture(ground_bump, uvg + dsty, gb).r - hll + dFdy(g_h) * (hq ? 0.036 : 0.022);
	if (usure) {      // le grain et le relief viennent de l'atlas : bosses peintes (10 à 15 cm) effacées dessous
		dbx *= 1.0 - 0.85 * v_tar * g_pf;
		dby *= 1.0 - 0.85 * v_tar * g_pf;
	}
	vec3 n = normalize(NORMAL);
	vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float fdet = dot(sx, r1);
	vec3 grad = sign(fdet) * (dbx * r1 + dby * r2) * d_in;
	n = normalize(abs(fdet) * n - grad);
	// Creux (pente vers le fond), bourrelet (pente inverse hors du creux).
	vec2 g_n = g_d * rut_gain * mix(1.0, -0.6, d_out);
	n = normalize(n + (VIEW_MATRIX * vec4(g_n.x, 0.0, g_n.y, 0.0)).xyz);
	if (after_rain > 0.5 && (g_pf <= 0.0 || g_pd + g_dm > 0.03)) {
		g_nz = vn2_d(p * 2.6);
	}
	if (g_pf > 0.0) {
		vec2 tn = g_pn * 1.1 * relief;
		n = normalize(n + (VIEW_MATRIX * vec4(tn.x, 0.0, tn.y, 0.0)).xyz);
	} else if (after_rain > 0.5) {
		n = normalize(n - (VIEW_MATRIX * vec4(g_nz.y, 0.0, g_nz.z, 0.0)).xyz * 0.24 * relief * (1.0 - v_tar));
	} else if (lamp_k <= 0.0) {      // City : tout est enrobé, ce grain de terre n'y pèse rien
		vec2 q = p * 2.6;
		float h0 = vn2(q), hx = vn2(q + vec2(0.06, 0.0)), hz = vn2(q + vec2(0.0, 0.06));
		vec3 gw = vec3(h0 - hx, 0.0, h0 - hz) * 4.0 * relief * (1.0 - v_tar);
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
	if (after_rain > 0.5) {
		// Flaque : surface plate, miroir du ciel (ember_sky, le même à toutes les qualités) et reflet chaud du hangar.
		n = normalize(mix(n, normalize(NORMAL), g_pd * 0.85));
		vec3 em = c * (vec3(1.0, 0.381, 0.065) * max(dot(n, v_pj), 0.0) + vec3(1.0, 0.552, 0.195) * max(dot(n, v_at), 0.0)
			+ vec3(1.0, 0.94, 0.83) * max(dot(normalize(n + NORMAL), v_hl), 0.0));
		if (g_pd + g_dm > 0.03) {
			vec3 vw = normalize(CAMERA_POSITION_WORLD - wp);
			vec2 rg = vec2(g_nz.x - 0.5, g_nz.y * 0.3);
			vec3 rs = reflect(-vw, normalize(vec3(rg.x * 0.05, 1.0, rg.y * 0.05)));
			// Pellicule d'huile : le miroir prend les couleurs du film, qui glissent avec le regard (mêmes chiffres que le jeu web).
			vec3 fl = vec3(1.0);
			if (oil_film > 0.5) {
				float ol = g_pd * smoothstep(0.5, 0.68, vn2(p * 0.21 + 3.0));
				if (ol > 0.01) {
					fl = mix(fl, (0.5 + 0.5 * cos(6.2832 * (g_nz.x * 1.6 + (1.0 - vw.y) * 2.2 + vec3(0.0, 0.33, 0.67)))) * 1.8, ol * 0.8);
				}
			}
			em += ember_sky(rs) * (0.04 + 0.96 * pow(1.0 - clamp(rs.y, 0.0, 1.0), 5.0)) * g_pd * (1.0 + rg.x) * fl;
			float sp = smoothstep(spill.z, 0.0, length((p - spill.xy) * vec2(0.9, 0.55))) * spill.w;
			em += vec3(1.0, 0.52, 0.18) * sp * (g_pd * 0.6 * pow(1.0 - clamp(vw.y, 0.0, 1.0), 1.6) + g_dm * 0.1);
			if (hl_n > 0) {
				// Le miroir de la flaque renvoie la lampe là où le rayon caméra-sol-lampe se referme : la traînée
				// glisse sur l'eau quand la voiture (ou la caméra) bouge, et s'étire dans le sens du regard.
				vec3 rw = reflect(-vw, normalize(vec3(rg.x * 0.12 * g_pd, 1.0, rg.y * 0.12 * g_pd)));
				vec3 sh = vec3(0.0);
				for (int i = 0; i < hl_n; i++) {
					vec3 lv = hl_pos[i].xyz - wp;
					float dl = length(lv);
					vec3 ld = lv / dl;
					float lobe = pow(max(dot(ld, rw), 0.0), 150.0);
					float dv = smoothstep(0.15, 0.7, dot(-ld, hl_dir[i].xyz));
					sh += lobe * dv * hl_pos[i].w / (1.0 + dl * dl * 0.004);
				}
				em += vec3(1.0, 0.9, 0.72) * sh * 5.0 * (g_pd + g_dm * 0.18) * fl;
			}
		}
		EMISSION = df_out(em);
	}
	if (lamp_k > 0.0) {
		EMISSION = df_out(c * vec3(1.0, 0.5, 0.2) * lamp_k * rt.b);
	}
	NORMAL = n;
}
