// Pancartes du public (MultiMesh) : atlas 4 x 4 (assets/textures/signs.png), case choisie par
// INSTANCE_CUSTOM.xy. Les pancartes se balancent et montent avec le public (jump, wave).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert;

uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float jump = 0.04;
uniform float wave = 0.0;
uniform float t = 0.0;

void vertex() {
	vec3 w = MODEL_MATRIX[3].xyz;
	float ph = fract(sin(dot(w.xz, vec2(12.9898, 78.233))) * 43758.5453);
	if (UV.x < 0.0) {
		UV = vec2(0.015, 0.5);    // manche : bord marron de l'atlas (entre deux rangées)
	} else {
		UV = INSTANCE_CUSTOM.xy + UV * 0.25;
	}
	float a = sin(t * (1.7 + ph * 2.0) + ph * 40.0) * (0.1 + jump * 2.2);
	float ca = cos(a), sa = sin(a);
	VERTEX.xy = vec2(ca * VERTEX.x - sa * VERTEX.y, sa * VERTEX.x + ca * VERTEX.y);
	VERTEX.y += abs(sin(t * (6.0 + ph * 4.0) + ph * 6.283)) * jump * (0.3 + 0.7 * step(0.4, ph));
	VERTEX.y += abs(sin(t * (3.0 + ph * 2.0) + ph * 9.0)) * jump * 2.4;
	float po = fract(atan(w.z, w.x) * 0.159155 - t * 0.11);
	VERTEX.y += wave * 0.75 * smoothstep(0.0, 0.05, po) * smoothstep(0.13, 0.05, po);
}

void fragment() {
	ALBEDO = texture(atlas, UV).rgb;
	ROUGHNESS = 0.85;
}
