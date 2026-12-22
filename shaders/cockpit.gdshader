// Habitacle de la vue cockpit (car_cockpit.gd) : matériau commun des pièces du kit Blender
// (tools/blender/blend_cockpit.py). Couleur × détail en niveaux de gris (ck_detail.jpg : R plastique
// rayé, G trame du tissu, B éclats de peinture), normale et rugosité de nr_tex (RG normale OpenGL,
// B rugosité), occlusion ambiante cuite dans Blender (COLOR.r) et ombre de l'habitacle (cab_ao).
// tri : projection triplanaire dans le repère de la voiture (tubes de l'arceau, étirés) ; chips :
// éclats de peinture qui montrent le métal nu. hq = false (Low) : ni texture ni normale.
// tile : couleur lue dans une tuile de 32 cm (tissu ou placage de la famille) ; sew : couture double le
// long du ruban (UV.x en mètres, UV.y centré sur 1) ; dust : poussière sur le dessus ; cloth : reflet rasant.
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
uniform float chips = 0.0;
uniform vec3 chip_color : source_color = vec3(0.42, 0.41, 0.39);
uniform float cab_ao = 0.6;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_k = 0.0;
uniform bool hq = true;
uniform bool tri = false;
uniform sampler2D tile_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool tile = false;
uniform bool sew = false;
uniform vec3 sew_color : source_color = vec3(0.8, 0.1, 0.07);
uniform float dust = 0.0;
uniform float cloth = 0.0;
uniform vec3 bounce = vec3(0.0);   // lumière du ciel renvoyée par l'habitacle (car_cockpit.gd)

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

void vertex() {
	opos = VERTEX;
	onrm = NORMAL;
}

void fragment() {
	vec3 nr = vec3(0.5, 0.5, roughness);
	float det = 0.5;
	float chip = 0.0;
	if (hq) {
		if (tri) {
			vec3 w = pow(abs(onrm), vec3(4.0));
			w /= (w.x + w.y + w.z);
			vec3 p = opos * uv_scale;
			vec3 d = texture(det_tex, p.zy).rgb * w.x + texture(det_tex, p.xz).rgb * w.y + texture(det_tex, p.xy).rgb * w.z;
			det = dot(d, det_ch);
			chip = d.b;
			nr.b = roughness;
		} else {
			nr = texture(nr_tex, UV * uv_scale).rgb;
			vec3 d = texture(det_tex, UV * uv_scale * 0.61).rgb;
			det = dot(d, det_ch);
			chip = d.b;
			NORMAL_MAP = vec3(nr.rg, 1.0);
			NORMAL_MAP_DEPTH = nr_amt;
		}
	}
	vec3 base = albedo;
	if (tile) {
		base = texture(tile_tex, UV * 3.125).rgb;
	}
	vec3 c = base * mix(1.0, 0.55 + det * 0.9, det_amt);
	if (sew) {
		vec2 k = stitch(UV - vec2(0.0, 1.0));
		c = mix(c * (1.0 - 0.65 * k.y), sew_color, k.x);
	}
	float r = mix(roughness, nr.b, rough_tex);
	if (dust > 0.0) {
		float q = smoothstep(0.35, 0.95, normalize(onrm).y) * (0.35 + 0.9 * texture(det_tex, UV * 1.3).r) * dust;
		c = mix(c, vec3(0.17, 0.155, 0.13), q * 0.3);
		r = mix(r, 0.95, q * 0.45);
	}
	if (cloth > 0.0) {
		c *= 1.0 + cloth * pow(1.0 - clamp(abs(dot(VIEW, NORMAL)), 0.0, 1.0), 3.0);
	}
	float m = metallic;
	if (chips > 0.0) {
		float k = smoothstep(0.35, 0.65, chip) * chips;
		c = mix(c, chip_color, k);
		m = mix(m, 0.9, k);
		r = mix(r, 0.42, k);
	}
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = m;
	SPECULAR = specular;
	AO = COLOR.r * cab_ao;
	AO_LIGHT_AFFECT = 0.15;
	EMISSION = emission * emission_k + c * bounce * (1.1 * COLOR.r * cab_ao * (1.0 - 0.65 * m));
}
