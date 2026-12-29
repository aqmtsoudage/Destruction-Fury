// Public des tribunes (MultiMesh) : atlas Blender de 4 poses debout + 4 assises (assets/textures/crowd.png).
// Canaux de l'atlas : R = ombrage, G = masque du t-shirt, B = peau (> 0,7) ou cheveux (0,3 à 0,45).
// Le t-shirt prend la couleur de l'instance ; peau, pantalon et cheveux varient selon la place.
// jump : le public saute (uJ du jeu web : 0,035 + HYPE x 0,32) ; wave : la ola fait le tour des tribunes ;
// t : temps du public (CROWDU.uT, arrêté en pause).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D atlas : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float jump = 0.04;
uniform float wave = 0.0;
uniform float t = 0.0;
uniform float lift = 0.0;     // part de lumière propre (Skatepark : public éclairé par les écrans et les projecteurs)

varying float ph;

void vertex() {
	vec3 w = MODEL_MATRIX[3].xyz;
	ph = fract(sin(dot(w.xz, vec2(12.9898, 78.233))) * 43758.5453);
	float sy = length(MODEL_MATRIX[1].xyz);
	float stand = step(1.2, sy);
	float vv = floor(fract(ph * 7.31) * 3.999);
	UV = vec2((UV.x + vv) * 0.25, UV.y * 0.5 + 0.5 * (1.0 - stand));
	VERTEX.y += abs(sin(t * (6.0 + ph * 4.0) + ph * 6.283)) * jump * (0.3 + 0.7 * step(0.4, ph));
	float po = fract(atan(w.z, w.x) * 0.159155 - t * 0.11);
	VERTEX.y += wave * 0.45 * smoothstep(0.0, 0.05, po) * smoothstep(0.13, 0.05, po) / sy;
}

void fragment() {
	vec4 tc = texture(atlas, UV);
	// Découpe sur un pixel, répartie sur les échantillons du MSAA (a2c du jeu web) : 0,1 + 0,4 = bord à 0,5.
	ALPHA = tc.a;
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;      // sinon découpe franche au bord
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	float sk = smoothstep(0.7, 0.9, tc.b);
	float hr = clamp(smoothstep(0.3, 0.45, tc.b) - sk, 0.0, 1.0);
	vec3 pa = mix(vec3(0.04, 0.045, 0.06), vec3(0.08, 0.12, 0.24), step(0.45, fract(ph * 13.1)));
	vec3 sn = mix(vec3(0.72, 0.47, 0.33), vec3(0.2, 0.11, 0.06), fract(ph * 5.7));
	vec3 ha = mix(vec3(0.02, 0.015, 0.01), vec3(0.32, 0.2, 0.08), step(0.75, fract(ph * 3.3)));
	vec3 b = mix(pa, COLOR.rgb, tc.g);
	b = mix(b, sn, sk);
	b = mix(b, ha, hr);
	ALBEDO = df_out(b * (0.3 + 1.05 * tc.r));
	EMISSION = ALBEDO * lift;
	ROUGHNESS = 0.85;
}
