// Habitacle de la vue cockpit (car_cockpit.gd) : matériau commun des pièces du kit Blender
// (tools/blender/blend_cockpit.py). Couleur × détail en niveaux de gris (ck_detail.jpg : R plastique
// rayé, G trame du tissu, B éclats de peinture), normale et rugosité de nr_tex (RG normale OpenGL,
// B rugosité), occlusion ambiante cuite dans Blender (COLOR.r) et ombre de l'habitacle (cab_ao).
// tri : projection triplanaire dans le repère de la voiture (tubes de l'arceau, étirés).
// hq = false (Low) : ni texture ni normale.
// tile : couleur lue dans une tuile de 32 cm (tissu ou placage de la famille) ; sew : couture double le
// long du ruban (UV.x en mètres, UV.y centré sur 1) ; dust : poussière sur le dessus ; cloth : reflet rasant.
// glove : gants (tools/blender/mains.py), relief lu vers le bas de l'image, trois teintes par COLOR.gb en Low ;
// gal : manche de la combinaison (tools/blender/manches.py), galon et coutures ; uv en mètres x 1,7, u depuis l'axe du galon,
// COLOR.g : distance à la couture de dessous (1 pour 2 cm) ;
// hands : jante du volant, ombre de contact des deux mains (car_arms.gd).
shader_type spatial;
render_mode cull_back;

uniform vec3 albedo : source_color = vec3(0.05);
uniform float roughness : hint_range(0.0, 1.0) = 0.6;
uniform float metallic : hint_range(0.0, 1.0) = 0.0;
uniform float specular : hint_range(0.0, 1.0) = 0.5;
uniform sampler2D nr_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D det_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float uv_scale = 4.0;
uniform float nr_amt = 1.0;
uniform float rough_tex : hint_range(0.0, 1.0) = 0.5;
uniform vec3 det_ch = vec3(0.0);
uniform float det_amt = 0.0;
uniform float cab_ao = 0.6;
uniform float ao_light = 0.15;     // part de l'occlusion sur la lumière directe (habitacle modelé : 0.75, elle compte aussi le dehors vu par les vitres)
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_k = 0.0;
uniform bool hq = true;
uniform bool tri = false;
uniform sampler2D tile_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool tile = false;
uniform float tile_scale = 3.125;
uniform bool sew = false;
uniform vec3 sew_color : source_color = vec3(0.8, 0.1, 0.07);
uniform float dust = 0.0;
uniform float cloth = 0.0;
uniform bool glove = false;
uniform vec3 glove_1 : source_color = vec3(0.1);
uniform vec3 glove_2 : source_color = vec3(0.5, 0.1, 0.1);
uniform bool gal = false;
uniform vec3 gal_color : source_color = vec3(0.8);
uniform float gal_rough = 0.85;
uniform float gal_metal = 0.0;
uniform bool hands = false;
uniform vec4 hand_at = vec4(0.0);      // places autour de la jante (gauche, droite), puis forces
uniform float hand_r = 0.18;
uniform vec3 bounce = vec3(0.0);   // lumière du ciel renvoyée par l'habitacle (car_cockpit.gd)
uniform float near_k = 0.0;        // garniture posée sur une tôle bosselée : profondeur avancée vers l'œil (m), même place à l'écran

varying vec3 opos;
varying vec3 onrm;

// Couture double, p en mètres : x le long du ruban, y en travers. Renvoie (fil, sillon) ; les points se
// fondent en trait continu quand ils passent sous le pixel.
vec2 stitch(vec2 p) {
	vec2 w = fwidth(p);
	float a = max(w.y, 0.0004);
	float r = abs(abs(p.y) - 0.0046) - 0.0012;
	float u = fract(p.x / 0.0095);
	float e = max(w.x / 0.0095, 0.06);
	float d = smoothstep(0.0, e, u) * (1.0 - smoothstep(0.74 - e * 0.5, 0.74 + e * 0.5, u));
	return vec2((1.0 - smoothstep(-a * 0.5, a * 0.5, r)) * mix(d, 0.7, smoothstep(0.35, 0.9, e)),
		1.0 - smoothstep(0.0003, 0.0016 + a, abs(p.y)));
}

// Ombre de contact des mains : 1 hors des mains.
float contact(vec2 p) {
	vec2 d = abs(mod(vec2(atan(p.y, p.x)) - hand_at.xy + PI, TAU) - PI) * hand_r;
	vec2 k = (1.0 - smoothstep(vec2(0.030), vec2(0.078), d)) * hand_at.zw * smoothstep(hand_r - 0.05, hand_r - 0.018, length(p));
	return (1.0 - 0.72 * k.x) * (1.0 - 0.72 * k.y);
}

void vertex() {
	opos = VERTEX;
	onrm = NORMAL;
	vec3 vp = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * vec4(vp * (1.0 - near_k / max(length(vp), 0.1)), 1.0);
}

void fragment() {
	vec3 nr = vec3(0.5, 0.5, roughness);
	float det = 0.5;
	if (hq) {
		if (tri) {
			vec3 w = pow(abs(onrm), vec3(4.0));
			w /= (w.x + w.y + w.z);
			vec3 p = opos * uv_scale;
			vec3 d = texture(det_tex, p.zy).rgb * w.x + texture(det_tex, p.xz).rgb * w.y + texture(det_tex, p.xy).rgb * w.z;
			det = dot(d, det_ch);
			nr.b = roughness;
		} else {
			nr = texture(nr_tex, UV * uv_scale).rgb;
			vec3 d = texture(det_tex, UV * uv_scale * 0.61).rgb;
			det = dot(d, det_ch);
			NORMAL_MAP = vec3(nr.r, glove ? 1.0 - nr.g : nr.g, 1.0);
			NORMAL_MAP_DEPTH = nr_amt;
		}
	}
	vec3 base = albedo;
	if (tile) {
		base = texture(tile_tex, UV * tile_scale).rgb;
	} else if (glove) {
		base = mix(mix(albedo, glove_1, COLOR.g), glove_2, COLOR.b);
	}
	float g = 0.0;
	if (gal) {
		float d = abs(UV.x) / 1.7 - 0.0125;
		float w = max(fwidth(d), 1e-5);
		g = 1.0 - smoothstep(-0.6 * w, 0.6 * w, d);
		base = mix(base, gal_color, g);
	}
	float ao = COLOR.r * cab_ao;
	vec3 c = base * mix(1.0, 0.55 + det * 0.9, det_amt);
	if (sew) {
		vec2 k = stitch(UV - vec2(0.0, 1.0));
		c = mix(c * (1.0 - 0.65 * k.y), sew_color, k.x);
	}
	if (gal && hq) {
		vec2 p = abs(UV) / 1.7;
		vec2 k = stitch(vec2(p.y, p.x - 0.0125) * 2.0);
		c = mix(c * (1.0 - 0.5 * k.y), mix(gal_color, albedo, mix(0.45, 0.4, g)), k.x);
		k = stitch(vec2(p.y, COLOR.g * 0.02) * 2.0);
		c = mix(c * (1.0 - 0.5 * k.y), albedo * 1.4, k.x * step(COLOR.g, 0.9));
	}
	if (hands) {
		float k = contact(opos.xy);
		ao *= k;
		c *= mix(1.0, k, 0.45);
	}
	float r = mix(mix(roughness, nr.b, rough_tex), gal_rough, g * 0.6);
	if (dust > 0.0) {
		float q = smoothstep(0.35, 0.95, normalize(onrm).y) * (0.35 + 0.9 * texture(det_tex, UV * 1.3).r) * dust;
		c = mix(c, vec3(0.17, 0.155, 0.13), q * 0.3);
		r = mix(r, 0.95, q * 0.45);
	}
	if (cloth > 0.0) {
		c *= 1.0 + cloth * pow(1.0 - clamp(abs(dot(VIEW, NORMAL)), 0.0, 1.0), 3.0);
	}
	float m = mix(metallic, gal_metal, g);
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = m;
	SPECULAR = specular;
	AO = ao;
	AO_LIGHT_AFFECT = ao_light;
	EMISSION = emission * emission_k + c * bounce * (1.1 * ao * (1.0 - 0.65 * m));
}
