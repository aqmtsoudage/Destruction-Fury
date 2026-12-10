// Boue, paille et confettis : éclat plein à 9 sommets (texChunk du jeu web),
// mélange normal, couleur de la particule. Forme tirée au hasard selon la graine.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

varying float seed;
varying float fade;

float h1(float n) {
	return fract(sin(n) * 43758.5453);
}

void vertex() {
	float sz = INSTANCE_CUSTOM.z;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * sz, INV_VIEW_MATRIX[1] * sz, INV_VIEW_MATRIX[2] * sz, MODEL_MATRIX[3]);
	seed = INSTANCE_CUSTOM.x;
	fade = smoothstep(0.9, 3.2, -(MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).z);
}

void fragment() {
	// Polygone de 9 sommets de rayon 18 à 28 px sur 64 (0,28 à 0,44 de la taille).
	vec2 q = (UV - 0.5) * 64.0;
	float a = atan(q.y, q.x);
	if (a < 0.0) {
		a += 6.2831853;
	}
	float s = a / 6.2831853 * 9.0;
	float i0 = floor(s);
	float f = s - i0;
	float r0 = 18.0 + h1(seed * 91.7 + i0) * 10.0;
	float r1 = 18.0 + h1(seed * 91.7 + mod(i0 + 1.0, 9.0)) * 10.0;
	// Rayon du bord entre deux sommets (corde du polygone).
	float a0 = i0 / 9.0 * 6.2831853;
	float a1 = (i0 + 1.0) / 9.0 * 6.2831853;
	vec2 p0 = vec2(cos(a0), sin(a0)) * r0;
	vec2 p1 = vec2(cos(a1), sin(a1)) * r1;
	vec2 e = p1 - p0;
	float side = e.x * (q.y - p0.y) - e.y * (q.x - p0.x);
	float al = COLOR.a * fade;
	if (side < 0.0 || al < 0.01) {
		discard;
	}
	ALBEDO = COLOR.rgb;
	ALPHA = al;
}
