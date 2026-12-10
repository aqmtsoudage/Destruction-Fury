// Combiné d'instruments de la vue cockpit (car_cockpit.gd), atlas ck_gauges.png
// (tools/blender/post_cockpit.py) : RGB = couleur, A = parties rétroéclairées.
// mode 0 : cadrans (dial_off choisit les grands cadrans diesel / camion ; la zone rouge du
// compte-tours part de red_from, en part du balayage de 270°) ; mode 1 : 8 témoins (bits de warn) ;
// mode 2 : étiquettes. back : rétroéclairage (nuit).
shader_type spatial;
render_mode cull_back;

uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform int mode = 0;
uniform float back = 0.0;
uniform vec2 dial_off = vec2(0.0);
uniform float red_from = 0.85;
uniform int warn = 0;
uniform vec3 back_col : source_color = vec3(1.0, 0.93, 0.82);
uniform float cab_ao = 0.6;

void fragment() {
	vec2 uv = UV;
	bool big = UV.x < 0.78125 && UV.y < 0.390625;
	if (mode == 0 && big) {
		uv += dial_off;
	}
	vec4 t = texture(atlas, uv);
	vec3 col = t.rgb;
	float lit = t.a;
	if (mode == 0 && big && UV.x < 0.390625) {
		// Zone rouge du compte-tours : couronne sous les graduations (rayon des graduations 184 px).
		vec2 d = (UV - vec2(200.0 / 1024.0)) * (1024.0 / 184.0);
		float r = length(d);
		float sw = (atan(d.x, -d.y) + 2.3562) / 4.7124;
		float band = step(0.885, r) * step(r, 0.985) * step(red_from, sw) * step(sw, 1.0);
		col = mix(col, vec3(0.8, 0.04, 0.02), band);
		lit = max(lit, band);
	}
	if (mode == 1) {
		int k = clamp(int(floor(UV.x * 8.0)), 0, 7);
		bool on = ((warn >> k) & 1) != 0;
		ALBEDO = col * (on ? 0.3 : 0.05);
		EMISSION = on ? col * t.a * 3.5 : vec3(0.0);
		ROUGHNESS = 0.3;
	} else {
		ALBEDO = col;
		EMISSION = col * lit * back * back_col * 1.4;
		ROUGHNESS = mode == 2 ? 0.55 : 0.28;
	}
	SPECULAR = 0.5;
	AO = cab_ao;
}
