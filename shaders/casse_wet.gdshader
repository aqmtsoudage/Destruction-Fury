shader_type spatial;
render_mode diffuse_lambert, cull_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
// Matières de la Casse auto après la pluie (scripts/arena/casse_night.gd). Trois familles qui ne
// brillent pas pareil, sans texture (bruit procédural en coordonnées monde) :
//   mode 0 : tôle mouillée (peinture ou acier : traînées de ruissellement, zones lisses et zones ternes) ;
//   mode 1 : rouille mate (rugosité haute, plaques de peinture qui restent, bas éclaboussé) ;
//   mode 2 : béton taché (halos d'huile lisses, plaques humides, joints sombres).
// Le bas des objets est détrempé (éclaboussures) : plus sombre et plus lisse.

uniform vec4 albedo : source_color = vec4(0.4, 0.3, 0.25, 1.0);
uniform int mode = 0;
uniform float rough = 0.5;
uniform float metal = 0.0;
uniform bool vcol = false;
uniform float var_amt = 0.35;         // variation de teinte d'un endroit à l'autre
uniform float floor_y = 1.4;          // hauteur du sol local (début des éclaboussures)

varying vec3 wp;
varying vec3 wn;
varying vec4 vc;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vc = COLOR;
}

float hs(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) { return vn(p) * 0.55 + vn(p * 2.3 + 5.0) * 0.3 + vn(p * 5.1 + 11.0) * 0.15; }

void fragment() {
	vec3 an = abs(wn);
	// Plan de projection : dessus (xz), faces est-ouest (zy) ou nord-sud (xy).
	vec2 uv = an.y > 0.6 ? wp.xz : (an.x > an.z ? wp.zy : wp.xy);
	bool side = an.y <= 0.6;
	vec3 base = df_in(albedo.rgb);
	if (vcol) {
		base *= vc.rgb;
	}
	float h = wp.y - floor_y;
	float damp = (1.0 - smoothstep(0.1, 1.3, h)) * (side ? 1.0 : 0.0);   // éclaboussures au pied
	float n1 = fbm(uv * 0.9 + 3.0);
	float n2 = fbm(uv * 3.7 + 9.0);
	vec3 c = base * (1.0 - var_amt * 0.5 + var_amt * n1);
	float r = rough;
	float m = metal;
	vec2 bump = vec2(0.0);
	if (mode == 0) {
		// Tôle mouillée : traînées verticales de ruissellement, plaques de peinture ternes ou lisses.
		float st = fbm(vec2(uv.x * 7.0, uv.y * 0.55) + 17.0);
		float wetm = smoothstep(0.35, 0.68, st) * (side ? 1.0 : 0.65) + damp * 0.6;
		c *= 1.0 - 0.22 * smoothstep(0.55, 0.8, st) - 0.28 * damp;
		c *= mix(vec3(1.0), vec3(0.9, 0.96, 1.08), wetm * 0.5);
		r = mix(r + 0.28, max(r * 0.4, 0.1), clamp(wetm, 0.0, 1.0));
		bump = vec2(vn(uv * vec2(14.0, 1.6)) - 0.5, vn(uv * vec2(14.0, 1.6) + 4.0) - 0.5) * 0.35;
	} else if (mode == 1) {
		// Rouille mate : orange profond, plaques de peinture écaillée, jamais de brillance franche.
		float paint = smoothstep(0.4, 0.55, fbm(uv * 1.3 + 21.0));
		vec3 rust = mix(vec3(0.15, 0.08, 0.05), vec3(0.26, 0.13, 0.07), n2) * (0.8 + 0.4 * n1);
		c = mix(rust, c, paint * 0.8);
		c *= 1.0 - 0.35 * damp;
		float streak = smoothstep(0.62, 0.78, fbm(vec2(uv.x * 9.0, uv.y * 0.5) + 33.0));
		c = mix(c, c * vec3(0.55, 0.5, 0.48), streak * 0.6);
		r = mix(0.93, 0.62, damp * 0.6 + streak * 0.15) ;
		m = 0.0;
		bump = vec2(vn(uv * 18.0) - 0.5, vn(uv * 18.0 + 6.0) - 0.5) * 0.5;
	} else {
		// Béton taché : halos d'huile lisses et sombres, plaques humides, souillures.
		float oil = smoothstep(0.58, 0.7, fbm(uv * 0.55 + 41.0)) * (side ? 0.0 : 1.0);
		float wetp = smoothstep(0.42, 0.55, fbm(uv * 0.3 + 7.0));
		float grit = vn(uv * 24.0);
		c *= 0.82 + 0.3 * grit;
		c = mix(c, c * vec3(0.5, 0.52, 0.56), wetp * 0.55);
		c = mix(c, vec3(0.03, 0.03, 0.035), oil * 0.7);
		c *= 1.0 - 0.3 * damp;
		r = mix(0.88, 0.32, wetp);
		r = mix(r, 0.12, oil);
		m = 0.0;
		bump = vec2(grit - 0.5, vn(uv * 24.0 + 3.0) - 0.5) * 0.12;
	}
	ALBEDO = df_out(clamp(c, 0.0, 1.0));
	ROUGHNESS = clamp(r, 0.04, 1.0);
	METALLIC = m;
	SPECULAR = 0.5;
	// Relief léger (en repère de vue) : casse les reflets plats et marque les arêtes usées.
	NORMAL = normalize(NORMAL + vec3(bump * 0.25, 0.0));
}
