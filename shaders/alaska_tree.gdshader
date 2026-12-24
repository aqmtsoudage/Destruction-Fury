// Sapins proches de l'arène Alaska (instances, scripts/arena/alaska_decor.gd) : couleur par sommet (vert sombre,
// neige sur les branches), lumière du moteur (Lune, projecteurs, phares), branches que le vent fait à peine bouger.
// Même mouvement que AKT dans docs/index.html.
shader_type spatial;
render_mode cull_back, diffuse_lambert_wrap, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"

global uniform vec4 df_sky;

uniform float sway = 1.0;                     // 0 en Low : pas de mouvement
uniform float snow_k = 0.32;                  // même facteur que le sol (shaders/ground_snow.gdshader)
uniform float fresh = 0.0;                    // neige fraîche (Weather.snow) : les branches blanchissent

vec3 srgb_lin(vec3 c) {
	return mix(pow(c * 0.9478672986 + 0.0521327014, vec3(2.4)), c * 0.0773993808, vec3(lessThanEqual(c, vec3(0.04045))));
}

void vertex() {
	if (sway > 0.0) {
		vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float r = length(VERTEX.xz);
		float ph = o.x * 0.37 + o.z * 0.23 + VERTEX.y * 0.5;
		float k = sway * r * 0.014 * smoothstep(1.0, 6.0, VERTEX.y + 2.0);
		VERTEX.y += sin(TIME * 1.3 + ph + r * 1.7) * k;
		VERTEX.xz += vec2(sin(TIME * 0.8 + ph), cos(TIME * 0.67 + ph * 1.3)) * k * 0.6 + vec2(sin(TIME * 0.5 + o.x * 0.1), 0.0) * VERTEX.y * 0.0016 * sway;
	}
}

void fragment() {
	ALBEDO = df_out(srgb_lin(mix(COLOR.rgb, vec3(0.89, 0.91, 0.96), fresh * 0.5)) * snow_k);
	ROUGHNESS = 1.0;                         // diffus enveloppant : la neige des branches reste claire à contre-jour
	SPECULAR = 0.2;
	// Lumière du ciel traversant les branches : un fond bleuté, en couleur affichée.
	EMISSION = df_out(df_untonemap(COLOR.rgb * vec3(0.07, 0.09, 0.14), df_sky.w));
}
