// Verre d'un phare ou d'un feu fêlé (car_damage.gd) : dessiné par-dessus le bloc optique
// (material_overlay). Étoile de fissures autour d'un point d'impact (imp, dans le repère du bloc),
// plus grande avec amt (0 à 1), et voile terne sur le verre.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;

uniform vec2 imp = vec2(0.0);
uniform float amt = 0.5;
uniform float seed = 0.0;
uniform vec2 sz = vec2(0.085, 0.065);

varying vec3 opos;

float hh(float n) {
	return fract(sin(n * 12.9898 + seed * 78.233) * 43758.5453);
}

void vertex() {
	opos = VERTEX;
}

void fragment() {
	vec2 q = opos.xy - imp;
	float r = length(q);
	float a = atan(q.y, q.x) + 3.1416;
	float R = mix(0.03, 0.22, amt);
	float n = 9.0;
	float i0 = floor(a / 6.2832 * n);
	float aw = fwidth(r) + 1e-4;
	float cr = 0.0;
	for (int k = -1; k <= 1; k++) {
		float ii = i0 + float(k);
		float im = mod(ii, n);
		float th = (ii + 0.2 + 0.6 * hh(im)) / n * 6.2832 + sin(r * 60.0 + im) * 0.05;
		float len = R * (0.35 + 0.65 * hh(im + 17.0));
		float da = a - th;
		if (cos(da) > 0.0 && r < len) {
			cr = max(cr, 1.0 - smoothstep(0.0008, 0.0008 + aw, r * abs(sin(da))));
		}
	}
	float rk = R * (0.3 + 0.2 * hh(i0 + 5.0));
	cr = max(cr, (1.0 - smoothstep(0.0008, 0.0008 + aw, abs(r - rk))) * step(0.4, hh(i0 + 9.0)));
	cr = max(cr, 1.0 - smoothstep(0.004, 0.012, r));
	ALBEDO = vec3(0.85, 0.87, 0.9);
	ROUGHNESS = 0.3;
	EMISSION = vec3(0.4) * cr;
	ALPHA = clamp(cr * 0.9 + amt * 0.18, 0.0, 1.0);
}
