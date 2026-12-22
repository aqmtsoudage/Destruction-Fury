// Face intérieure de la carrosserie en vue cockpit (car_cockpit.gd) : le même maillage que la tôle
// (car_damage.gd le déforme), rentré de 12 mm vers l'habitacle et éclairé du côté de l'œil. Voiture de
// derby dépouillée : tôle nue peinte à la volée de la couleur de la caisse, plaques d'apprêt gris,
// cordons de mastic aux jointures, rouille dans le bas, tôle froissée plus sombre (COLOR.a = 1 - dégâts).
// Garnitures de la famille, dessinées dans le repère de la voiture (elles se plient et partent avec la
// tôle) : ciel de toit en tissu au-dessus du pare-brise et panneau de portière avec médaillon cousu.
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/cockpit_window.gdshaderinc"

uniform vec3 paint_color : source_color = vec3(0.5, 0.05, 0.03);
uniform float belt = 0.9;       // ceinture de caisse (m) : la rouille reste dessous
uniform bool hq = true;
uniform mat4 loc = mat4(1.0);   // repère du maillage -> repère de la voiture (bruits et ceinture)
uniform vec3 head_color : source_color = vec3(0.4);
uniform vec3 door_color : source_color = vec3(0.17);
uniform vec3 fabric_color : source_color = vec3(0.3);
uniform vec3 sew_color : source_color = vec3(0.8, 0.1, 0.07);
uniform vec4 door = vec4(1.0, 0.0, 0.0, 0.0);   // panneau de portière : y bas, y haut, z arrière, z avant
uniform vec3 trim = vec3(9.0, 9.0, 0.0);        // |x| du panneau, bas du ciel de toit, marge des faces couchées
uniform sampler2D det_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D tile_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool tile = false;
uniform vec3 bounce = vec3(0.0);                // lumière du ciel renvoyée par l'habitacle (car_cockpit.gd)
uniform float axis_y = 1.0;     // hauteur de l'axe de l'habitacle (repère de la voiture)

varying vec3 lpos;
varying float vup;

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
	vup = abs(normalize(mat3(loc) * NORMAL).y);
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
	float top = smoothstep(trim.y - 0.002, trim.y + 0.002, lpos.y + step(0.55, vup) * trim.z);
	vec2 q = lpos.zy;
	float card = step(trim.x, abs(lpos.x)) * step(door.x, q.y) * step(q.y, door.y) * step(door.z, q.x) * step(q.x, door.w) * (1.0 - top);
	if (hq && top + card < 0.99) {
		float n = vn3(lpos * 2.3) * 0.6 + vn3(lpos * 8.0) * 0.3 + vn3(lpos * 31.0) * 0.1;
		float primer = smoothstep(0.64, 0.68, n);
		c = mix(c, vec3(0.27, 0.28, 0.27), primer * 0.35);
		float rust = smoothstep(0.62, 0.72, vn3(lpos * vec3(6.0, 14.0, 6.0)) * 0.7 + (belt - lpos.y) * 0.35);
		c = mix(c, vec3(0.16, 0.07, 0.03), rust * 0.75);
		r = mix(r, 0.85, max(primer * 0.5, rust));
		// voile de poussière
		c *= 0.94 + 0.12 * vn3(lpos * 17.0);
	}
	if (top > 0.0) {
		vec3 h = head_color;
		if (hq) {
			h *= 0.66 + 0.68 * texture(det_tex, lpos.xz * 3.6).g;
			// lés cousus tous les 55 cm
			h *= 1.0 - 0.55 * (1.0 - smoothstep(0.0015, 0.005, abs(fract(lpos.z * 1.8) - 0.5) / 1.8));
		}
		c = mix(c, h, top);
		r = mix(r, 0.95, top);
	}
	if (card > 0.0) {
		vec2 a = vec2(door.z + 0.07, door.y - 0.27);
		vec2 b = vec2(door.w - 0.10, door.y - 0.075);
		vec2 e = abs(q - (a + b) * 0.5) - max((b - a) * 0.5, vec2(0.04)) + 0.04;
		float sd = length(max(e, vec2(0.0))) + min(max(e.x, e.y), 0.0) - 0.04;
		vec3 t = fabric_color;
		vec3 d = door_color;
		if (tile) {
			t = texture(tile_tex, q * 3.125).rgb;
		}
		if (hq) {
			d *= 0.7 + 0.6 * texture(det_tex, q * 2.4).r;
			t *= 0.75 + 0.5 * texture(det_tex, q * 8.0).g;
		}
		float ins = 1.0 - smoothstep(-0.0015, 0.0015, sd);
		c = mix(d, t, ins);
		c *= 1.0 - 0.6 * (1.0 - smoothstep(0.001, 0.005, abs(sd)));
		c *= 1.0 - 0.55 * (1.0 - smoothstep(0.002, 0.006, min(door.y - q.y, q.y - door.x)));
		if (hq) {
			float l = e.x > e.y ? q.y : q.x;
			c = mix(c, sew_color, (1.0 - smoothstep(0.0008, 0.0022, abs(sd - 0.012))) * step(0.3, fract(l / 0.0095)));
		}
		r = mix(0.7, 0.95, ins);
	}
	c = mix(c, c * 0.45 + vec3(0.04), clamp(dmg * 1.5, 0.0, 1.0));
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = 0.12;
	AO = 0.55;
	AO_LIGHT_AFFECT = 0.0;
	EMISSION = c * bounce * 1.3 * (0.18 + 0.6 * max(top, card));
}
