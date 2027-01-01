// Pilote de la banque : coque, mousse, métal, visière, verres et cornées. Passe avant les vitres du véhicule
// (render_priority), qui écrivent la profondeur.
shader_type spatial;
render_mode blend_premul_alpha, depth_draw_always, cull_back;
#include "res://shaders/pilote_commun.gdshaderinc"
uniform float verre = 0.42;      // opacité de la visière ; plus haute pour un visage caché

void fragment() {
	vec4 o = texture(to, UV);
	float v = 1.0;
	if (dans(UV, vec4(0.7131, 0.2969, 0.7695, 0.4375))) {
		v = 1.0 - pow(1.0 - verre, 2.2);   // mélange linéaire ici, en sRVB sur le web : même voile à l'œil
	} else if (dans(UV, vec4(0.5410, 0.4414, 0.6191, 0.5195))) {
		v = 0.0;                 // cornée et ligne humide : le reflet seul
	}
	if (v > 0.9 && v == 1.0) {
		vec3 t = texture(tn, UV).xyz * 2.0 - 1.0;
		t.z = sqrt(max(0.0, 1.0 - dot(t.xy, t.xy)));
		NORMAL = normalize(TANGENT * t.x + BINORMAL * t.y + NORMAL * t.z);
	}
	ALBEDO = teinte(UV) * v;
	METALLIC = v == 1.0 ? o.b : 0.0;
	ROUGHNESS = v == 1.0 ? o.g : 0.045;
	AO = o.r;
	ALPHA = v;
}
