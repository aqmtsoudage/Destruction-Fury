// Zone industrielle (tools/gen_zone_indus.py), mêmes calculs que le matériau « zindus » de docs/index.html.
// COLOR.rgb : teinte × occlusion / 2,5 ; COLOR.a : soleil du jour ; CUSTOM0 : lumière des lampes, cuite par sommet.

uniform sampler2D couleur : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_disable;      // x, y du relief ; bleu : rugosité
uniform sampler2D lumieres : filter_linear_mipmap_anisotropic, repeat_disable;    // fenêtres et lampes, la nuit
uniform float nuit : hint_range(0.0, 1.0) = 0.0;
#ifdef LOIN
uniform vec3 brume_couleur : source_color = vec3(0.118, 0.137, 0.227);
#endif

varying vec3 lueur;

void vertex() {
	lueur = CUSTOM0.rgb;
}

void fragment() {
	vec4 c = texture(couleur, UV);
	vec3 base = c.rgb * COLOR.rgb * 2.5 * mix(mix(0.5, 1.0, COLOR.a), 1.0, nuit);
	ALBEDO = base;
#ifdef DECOUPE
	// seules les grilles et les échelles sont percées : les surfaces pleines restent sans test alpha
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
#endif
	vec4 zn = texture(relief, UV);
	ROUGHNESS = zn.b;
	METALLIC = 0.12;
	// relief : repère tangent tiré des dérivées d'écran (perturbNormal2Arb de three), sans tangentes dans le maillage
	vec3 m = vec3(zn.xy * 2.0 - 1.0, 0.0);
	m.z = sqrt(max(0.0, 1.0 - dot(m.xy, m.xy)));
	vec3 q0 = dFdx(VERTEX);
	vec3 q1 = dFdy(VERTEX);
	vec2 s0 = dFdx(UV);
	vec2 s1 = dFdy(UV);
	vec3 n = normalize(NORMAL);
	vec3 q1p = cross(q1, n);
	vec3 q0p = cross(n, q0);
	vec3 t = q1p * s0.x + q0p * s1.x;
	vec3 b = q1p * s0.y + q0p * s1.y;
	float d = max(dot(t, t), dot(b, b));
	if (d > 0.0) {
		float k = sign(dot(cross(q0, q1), n)) / sqrt(d);      // le sens de l'axe y d'écran dépend du rendu
		NORMAL = normalize(t * (m.x * k) + b * (m.y * k) + n * m.z);
	}
	vec3 e = texture(lumieres, UV).rgb;
	EMISSION = nuit * (e * e * 2.4 + lueur * base * 3.2);
#ifdef LOIN
	// Casse auto : brume limitée à 55 %, pour que les silhouettes se lisent sur le ciel.
	FOG = vec4(brume_couleur, 0.55);
#endif
}
