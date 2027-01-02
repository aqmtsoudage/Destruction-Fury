shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
// Banque de bâtiments : murs et toit (voir inc/batiment.gdshaderinc).
#define LOT 0
#include "res://shaders/inc/batiment.gdshaderinc"

uniform sampler2D a_c : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D b_c : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_c : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D a_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D b_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D masque : filter_linear_mipmap, repeat_disable;       // ombre des creux, coulures, saleté, taches
uniform vec4 piece = vec4(0.0);                                        // jeu de teinte d'une pièce à l'autre, décalage, départ
uniform vec2 taille = vec2(0.0);                                       // pièces par mètre
uniform vec3 cote = vec3(1.0);                                         // images par mètre des trois matières
uniform vec3 pierre = vec3(1.0);
uniform vec4 sous = vec4(0.0);                                         // couleur sous la peinture, force de l'écaillage
uniform vec3 mousse = vec3(0.1);
uniform float facade = 0.0;                                            // murs de tour : vitres dans l'image
#ifdef USINE
uniform sampler2D d_c : filter_linear_mipmap_anisotropic, repeat_enable;     // quatrième matière
uniform sampler2D d_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float cote_d = 1.0;
uniform vec4 metal = vec4(0.0);                                        // par matière : part de métal nu, part qui rouille
uniform vec4 rouillable = vec4(0.0);
#endif

void fragment() {
	if (v_f > 0.0 && v_f < 1.0 && fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) < v_f) {
		discard;
	}
	vec2 m = UV * 0.001;                                                  // uv en millimètres dans le modèle
	vec3 n0 = NORMAL;
	int l = int(v_b.r * 255.0 + 0.5);
	bool sans = l > 3;
	l -= sans ? 4 : 0;
#ifdef USINE
	vec2 uv = vec2(m.x, -m.y) * (l == 0 ? cote.x : l == 1 ? cote.y : l == 2 ? cote.z : cote_d);
#else
	vec2 uv = vec2(m.x, -m.y) * (l == 0 ? cote.x : l == 1 ? cote.y : cote.z);
#endif
	vec4 c, n = vec4(0.5, 0.5, 0.5, 1.0);
	vec3 tb = vec3(1.0);
	if (l == 0) {
		c = texture(a_c, uv);
		n = relief ? texture(a_n, uv) : n;
	} else if (l == 1) {
		c = texture(b_c, uv);
		tb = pierre;
		n = relief ? texture(b_n, uv) : n;
#ifdef USINE
	} else if (l == 3) {
		c = texture(d_c, uv);
		n = relief ? texture(d_n, uv) : n;
#endif
	} else {
		c = texture(t_c, uv);
		n = relief ? texture(t_n, uv) : n;
	}
	vec4 k = sans ? vec4(1.0, 0.0, 0.0, 0.5) : texture(masque, v_k);
	vec3 b = lineaire(c.rgb) * tb, em = vec3(0.0);
	float u = v_m.w, ru = c.a, vitre = 0.0;
#ifdef USINE
	float ro = rouillable[l], me = metal[l];
	if (sans) {                                                           // pièce sans planche : bruit, et pied plus sale
		k = vec4(1.0, 0.0, 0.6 * exp(-max(v_d.w, 0.0) / 0.35), 0.12 + 0.76 * (0.62 * bruit_doux(m * 1.7 + v_d.z * 31.0) + 0.38 * bruit_doux(m * vec2(13.0, 5.0) + v_d.z * 17.0)));
	}
	if (l == 0 && piece.x > 0.0) {
		b *= 1.0 + piece.x * (hasard(mod(floor(vec2(m.x * taille.x + piece.z, piece.w)), 512.0) + v_d.z * 37.0) - 0.5) * (relief ? smoothstep(0.35, 0.6, n.b) : 1.0);
	}
	b *= mix(vec3(1.0), v_b.g > 0.5 ? v_v.rgb : v_m.rgb, v_b.b);
	if (me < 0.01 && v_b.b > 0.5) {
		b = passee(b, (INV_VIEW_MATRIX * vec4(n0, 0.0)).xyz, u);
	}
	b = usee(b, ro > 0.0 ? k * vec4(1.0, 0.45, 0.35, 1.0) : k, u, false, mousse);
	rouiller(b, ru, me, k, u, ro, n.b, m / 2.2 + v_d.z * 3.0);
#else
	if (l == 0 && piece.x > 0.0) {
		vec2 p = vec2(m.x * taille.x + piece.z, m.y * taille.y + piece.w);
		p.x -= piece.y * mod(floor(p.y), 2.0);
		b *= 1.0 + piece.x * (hasard(mod(floor(p), 512.0) + v_d.z * 37.0) - 0.5) * (relief ? smoothstep(0.35, 0.6, n.b) : 1.0);
	}
	if (l == 0 && sous.w > 0.0) {
		float t = k.a * 0.85 + k.b * 0.30 + k.g * 0.12 + (n.b - 0.5) * 0.22 * sous.w;
		float h = 1.16 - 0.52 * u + (v_d.z - 0.5) * 0.06 + (piece.x > 0.0 ? 0.30 * (hasard(mod(floor(vec2(m.x * taille.x + piece.z, 0.0)), 512.0) + v_d.z * 19.0) - 0.5) : 0.0);
		float e = smoothstep(h, h + 0.02, t), d = smoothstep(h - 0.035, h, t) - e;
		b = mix(b * mix(vec3(1.0), v_m.rgb, v_b.b), sous.rgb * (0.75 + 0.5 * n.b), e) * (1.0 - 0.35 * d);
	} else {
		b *= mix(vec3(1.0), v_m.rgb, v_b.b);
	}
	b = usee(b, k, u, l == 2, mousse);
#endif
	if (l == 0 && facade > 0.5 && c.a < 0.15) {
		vitre = 1.0;
		float h = hasard(mod(floor(m / 3.3), 64.0) + v_d.z * 41.0);
		b *= 0.6 + h;
		ru = 0.12;
		em = mix(vec3(1.0, 0.72, 0.42), vec3(0.85, 0.88, 0.92), step(0.7, fract(h * 29.0))) * (0.35 + 0.6 * fract(h * 13.0)) * step(h, v_v.w) * nuit;
	}
	vec3 nn = relief ? bosse(n0, VERTEX, m, n.xy * 2.0 - 1.0) : n0;
	float o = k.r * v_b.a * mix(1.0, n.a, 0.85);
	vec3 w = (INV_VIEW_MATRIX * vec4(mix(nn, n0, v_d.x), 0.0)).xyz;
	float d = couche(w, v_d, mix(n.b, 0.5, v_d.x * 0.7), k.a);
	b = mix(b, depot, d);
	o = mix(o, max(o, 0.75 * k.r + 0.2), d);
	nn = normalize(mix(nn, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, d * 0.35));
	ALBEDO = df_out(b);
	ROUGHNESS = mix(clamp(ru + 0.1 * k.g * u, 0.3, 1.0), 0.95, d);
#ifdef USINE
	me *= 1.0 - d;
	ROUGHNESS = mix(clamp(ru + 0.1 * k.g * u, 0.2, 1.0), 0.95, d);
	em += reflet_metal(nn, VIEW, INV_VIEW_MATRIX, b * 1.2, me, ROUGHNESS, o);
	ALBEDO = df_out(b * (1.0 - 0.88 * me));
#endif
	SPECULAR = mix(0.5, 0.9, vitre);
	AO = o;
	AO_LIGHT_AFFECT = 0.3;
	NORMAL = nn;
	EMISSION = df_out(em + vitre * reflet(nn, VIEW, INV_VIEW_MATRIX));
}
