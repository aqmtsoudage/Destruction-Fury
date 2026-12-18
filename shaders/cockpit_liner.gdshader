// Face intérieure de la carrosserie en vue cockpit (car_cockpit.gd) : le même maillage que la tôle
// (car_damage.gd le déforme), rentré de 12 mm vers l'habitacle et éclairé du côté de l'œil. Voiture de
// derby dépouillée : tôle nue peinte à la volée de la couleur de la caisse, plaques d'apprêt gris,
// cordons de mastic aux jointures, rouille dans le bas, tôle froissée plus sombre (COLOR.a = 1 - dégâts).
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/cockpit_window.gdshaderinc"

uniform vec3 paint_color : source_color = vec3(0.5, 0.05, 0.03);
uniform float belt = 0.9;       // ceinture de caisse (m) : la rouille reste dessous
uniform bool hq = true;
uniform mat4 loc = mat4(1.0);   // repère du maillage -> repère de la voiture (bruits et ceinture)
uniform float axis_y = 1.0;     // hauteur de l'axe de l'habitacle (repère de la voiture)

varying vec3 lpos;

float hs3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float vn3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hs3(i), hs3(i + vec3(1, 0, 0)), f.x), mix(hs3(i + vec3(0, 1, 0)), hs3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hs3(i + vec3(0, 0, 1)), hs3(i + vec3(1, 0, 1)), f.x), mix(hs3(i + vec3(0, 1, 1)), hs3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	lpos = (loc * vec4(VERTEX, 1.0)).xyz;
	// Rentrée de 12 mm vers l'habitacle, quel que soit le sens des normales du modèle.
	vec3 dc = transpose(mat3(loc)) * vec3(-lpos.x, axis_y - lpos.y, 0.0);
	VERTEX += NORMAL * (dot(NORMAL, dc) >= 0.0 ? 0.012 : -0.012);
}

void fragment() {
	if (ck_cut && ck_window(lpos)) {
		discard;
	}
	if (dot(NORMAL, VIEW) < 0.0) {
		NORMAL = -NORMAL;
	}
	// Peinture de la caisse passée à la va-vite : plus mate et plus sombre que dehors.
	vec3 c = paint_color * 0.62 + vec3(0.012);
	float r = 0.55;
	float dmg = 1.0 - COLOR.a;
	if (hq) {
		float n = vn3(lpos * 2.3) * 0.6 + vn3(lpos * 8.0) * 0.3 + vn3(lpos * 31.0) * 0.1;
		float primer = smoothstep(0.64, 0.68, n);
		c = mix(c, vec3(0.27, 0.28, 0.27), primer * 0.35);
		float rust = smoothstep(0.62, 0.72, vn3(lpos * vec3(6.0, 14.0, 6.0)) * 0.7 + (belt - lpos.y) * 0.35);
		c = mix(c, vec3(0.16, 0.07, 0.03), rust * 0.75);
		r = mix(r, 0.85, max(primer * 0.5, rust));
		// voile de poussière
		c *= 0.94 + 0.12 * vn3(lpos * 17.0);
	}
	c = mix(c, c * 0.45 + vec3(0.04), clamp(dmg * 1.5, 0.0, 1.0));
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = 0.12;
	AO = 0.55;
	AO_LIGHT_AFFECT = 0.0;
}
