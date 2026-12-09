// Carrosserie : peinture vernie qui s'abîme là où la tôle a été enfoncée.
// COLOR.rgb = occlusion du modèle, COLOR.a = 1 - dégâts du sommet (écrit par CarDamage).
// Peu de dégâts : rayures grises ; beaucoup : métal nu sombre. burn noircit l'épave,
// glow la fait rougeoyer pendant qu'elle brûle.
// Mode Fury : rust_amount ajoute des plaques de rouille, war_style une peinture de guerre
// (1 bande centrale, 2 griffures sur les flancs) de couleur war_color.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 paint_color : source_color = vec3(0.5, 0.03, 0.02);
uniform float paint_metallic = 0.35;
uniform float paint_roughness = 0.32;
uniform float clearcoat_amount = 1.0;
uniform float burn = 0.0;
uniform float glow = 0.0;
uniform float rust_amount = 0.0;
uniform int war_style = 0;
uniform vec3 war_color : source_color = vec3(0.08, 0.07, 0.06);

varying vec3 lpos;

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float vnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	lpos = VERTEX;
}

void fragment() {
	float dmg = 1.0 - COLOR.a;
	vec3 pc = paint_color;
	float rough = paint_roughness;
	if (war_style == 1 && abs(lpos.x) < 0.2) {
		pc = war_color;
	} else if (war_style == 2 && abs(lpos.x) > 0.55) {
		float cl = fract((lpos.z + lpos.y * 0.9) * 2.2);
		if (cl < 0.12 && lpos.z > -0.4 && lpos.z < 1.0) {
			pc = war_color;
		}
	}
	if (rust_amount > 0.0) {
		// Rouille : plaques irrégulières, plus nombreuses en bas de caisse.
		float rn = vnoise(lpos * 2.6) * 0.65 + vnoise(lpos * 9.0) * 0.35;
		float r = smoothstep(0.6, 0.72, rn + (0.9 - lpos.y) * 0.12) * rust_amount;
		pc = mix(pc, mix(vec3(0.42, 0.18, 0.06), vec3(0.22, 0.1, 0.04), vnoise(lpos * 20.0)), r);
		rough = mix(rough, 0.95, r);
	}
	vec3 base = mix(pc, vec3(0.024, 0.019, 0.016), burn);
	// Rayures : bruit en bandes allongées, plus dense quand les dégâts augmentent.
	float n = hash3(floor(lpos * vec3(26.0, 60.0, 9.0)));
	float sc = smoothstep(0.08, 0.5, dmg + (n - 0.5) * 0.45);
	vec3 metal = mix(vec3(0.34, 0.33, 0.32), vec3(0.06, 0.05, 0.045), smoothstep(0.55, 1.0, dmg));
	metal = mix(metal, vec3(0.02), burn);
	ALBEDO = mix(base, metal, sc) * COLOR.rgb;
	METALLIC = mix(paint_metallic, 0.55, sc) * (1.0 - burn);
	ROUGHNESS = mix(mix(rough, 0.7, sc), 0.9, burn);
	CLEARCOAT = clearcoat_amount * (1.0 - sc) * (1.0 - burn);
	CLEARCOAT_ROUGHNESS = 0.1;
	EMISSION = vec3(0.9, 0.28, 0.05) * glow * (0.4 + 0.6 * n);
}
