// Trains roulants (car_corners.gd) : arbres de roue, bras, ressorts, essieux et moyeux d'une voiture en un maillage.
// UV2.x = matrice du sommet (deux par roue : jambe, moyeu), UV2.y = présence : 1 roue partie, -1 roue en place, 0 toujours.
// cm = trois lignes par matrice ; 100 m ajoutés au décalage en z du moyeu : roue partie.
shader_type spatial;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec4 cm[36];

void vertex() {
	int k = int(UV2.x + 0.5) * 3;
	vec4 r2 = cm[k + 2];
	float gone = step(50.0, r2.w);
	r2.w -= gone * 100.0;
	if (UV2.y * (gone - 0.5) < 0.0) {
		VERTEX = vec3(0.0);
	} else {
		vec4 v = vec4(VERTEX, 1.0);
		VERTEX = vec3(dot(cm[k], v), dot(cm[k + 1], v), dot(r2, v));
	}
	NORMAL = normalize(vec3(dot(cm[k].xyz, NORMAL), dot(cm[k + 1].xyz, NORMAL), dot(r2.xyz, NORMAL)));
}

void fragment() {
	ALBEDO = df_out(COLOR.rgb);
	METALLIC = 0.3;
	ROUGHNESS = 0.5;
}
