// Maïs du Champ de maïs (scripts/arena/corn.gd) : couleur par sommet, normales tournées vers le ciel (les deux
// faces d'une feuille reçoivent la même lumière), pied sombre, rafales qui couchent les cimes par vagues et
// montrent le dessous pâle des feuilles. INSTANCE_CUSTOM : r couché par une voiture, g teinte, b plant sec (lisière).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/front.gdshaderinc"

varying vec3 v_tint;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float lay = INSTANCE_CUSTOM.r;
	float y = max(VERTEX.y - o.y, 0.0), k = y * y * (1.0 - lay);
	float g = df_front.w * front_gust(o.xz), ph = o.x * 0.35 + o.z * 0.21;
	VERTEX.xz += df_front2.xy * k * (0.02 * df_front.w + 0.085 * g);
	VERTEX.x += sin(TIME * 1.7 + ph) * k * 0.011;
	VERTEX.z += cos(TIME * 1.4 + ph) * k * 0.008;
	VERTEX.y -= k * 0.035 * g;
	vec3 dry = vec3(dot(COLOR.rgb, vec3(0.5))) * vec3(1.75, 1.3, 0.72);
	v_tint = mix(COLOR.rgb, dry, INSTANCE_CUSTOM.b) * (0.8 + 0.4 * INSTANCE_CUSTOM.g);
	v_tint *= mix(1.0, 0.72, lay) * (1.0 + 0.55 * g * smoothstep(0.9, 2.0, y));
	v_tint *= vec3(1.10, 0.97, 0.78) * front_light(o.xz);       // fin d'été : le vert tire sur la paille
}

void fragment() {
	ALBEDO = df_out(v_tint);
	ROUGHNESS = 0.9;
	SPECULAR = 0.0;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;       // le moteur a retourné la normale de la face arrière : on garde celle du sommet
	}
}
