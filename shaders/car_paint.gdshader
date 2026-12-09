// Carrosserie : peinture vernie qui s'abîme là où la tôle a été enfoncée.
// COLOR.rgb = occlusion du modèle, COLOR.a = 1 - dégâts du sommet (écrit par CarDamage).
// Peu de dégâts : rayures grises ; beaucoup : métal nu sombre. burn noircit l'épave,
// glow la fait rougeoyer pendant qu'elle brûle.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 paint_color : source_color = vec3(0.5, 0.03, 0.02);
uniform float paint_metallic = 0.35;
uniform float paint_roughness = 0.32;
uniform float clearcoat_amount = 1.0;
uniform float burn = 0.0;
uniform float glow = 0.0;

varying vec3 lpos;

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

void vertex() {
	lpos = VERTEX;
}

void fragment() {
	float dmg = 1.0 - COLOR.a;
	vec3 base = mix(paint_color, vec3(0.024, 0.019, 0.016), burn);
	// Rayures : bruit en bandes allongées, plus dense quand les dégâts augmentent.
	float n = hash3(floor(lpos * vec3(26.0, 60.0, 9.0)));
	float sc = smoothstep(0.08, 0.5, dmg + (n - 0.5) * 0.45);
	vec3 metal = mix(vec3(0.34, 0.33, 0.32), vec3(0.06, 0.05, 0.045), smoothstep(0.55, 1.0, dmg));
	metal = mix(metal, vec3(0.02), burn);
	ALBEDO = mix(base, metal, sc) * COLOR.rgb;
	METALLIC = mix(paint_metallic, 0.55, sc) * (1.0 - burn);
	ROUGHNESS = mix(mix(paint_roughness, 0.7, sc), 0.9, burn);
	CLEARCOAT = clearcoat_amount * (1.0 - sc) * (1.0 - burn);
	CLEARCOAT_ROUGHNESS = 0.1;
	EMISSION = vec3(0.9, 0.28, 0.05) * glow * (0.4 + 0.6 * n);
}
