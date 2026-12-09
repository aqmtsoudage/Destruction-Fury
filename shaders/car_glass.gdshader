// Vitres : fissures qui s'étendent avec les dégâts, puis la vitre éclate (trou).
// brk = état des vitres par côté (avant, arrière, gauche, droite) : 0 intacte, 0,85 et plus éclatée.
// Le côté d'un morceau de vitre se lit sur sa normale dans le repère du véhicule.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_opaque;

uniform vec4 brk = vec4(0.0);
uniform vec3 tint : source_color = vec3(0.015, 0.02, 0.025);

varying vec3 lpos;
varying vec3 lnrm;

vec2 hash2(vec2 p) {
	p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
	return fract(sin(p) * 43758.5453);
}

// Distance au bord de cellule de Voronoï le plus proche (réseau de fissures).
float crack(vec2 x) {
	vec2 n = floor(x);
	vec2 f = fract(x);
	vec2 mr = vec2(0.0);
	float md = 8.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = vec2(float(i), float(j));
			vec2 r = g + hash2(n + g) - f;
			float d = dot(r, r);
			if (d < md) {
				md = d;
				mr = r;
			}
		}
	}
	md = 8.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = vec2(float(i), float(j));
			vec2 r = g + hash2(n + g) - f;
			if (dot(mr - r, mr - r) > 0.00001) {
				md = min(md, dot(0.5 * (mr + r), normalize(r - mr)));
			}
		}
	}
	return md;
}

void vertex() {
	lpos = VERTEX;
	lnrm = NORMAL;
}

void fragment() {
	vec3 n = lnrm;
	bool fr = abs(n.z) > abs(n.x);
	float b = fr ? (n.z > 0.0 ? brk.x : brk.y) : (n.x > 0.0 ? brk.z : brk.w);
	if (b >= 0.85) {
		discard;
	}
	vec2 p = fr ? lpos.xy : lpos.zy;
	float lines = 0.0;
	if (b > 0.02) {
		float e = crack(p * (5.0 + b * 9.0));
		float w = 0.035 + b * 0.05;
		// Fissures présentes seulement dans une partie des cellules au début.
		float keep = step(hash2(floor(p * 2.0)).x, b * 1.6);
		lines = (1.0 - smoothstep(0.0, w, e)) * keep;
	}
	ALBEDO = mix(tint, vec3(0.8, 0.85, 0.9), lines);
	ALPHA = mix(0.55, 0.92, lines);
	METALLIC = 0.4;
	ROUGHNESS = mix(0.05, 0.6, lines);
}
