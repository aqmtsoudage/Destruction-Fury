// Inverse de la chaîne d'affichage de Godot (tonemap ACES avec tonemap_white = 14,2611, puis
// conversion sRGB approchée du moteur). Avec exposition 1, cet ACES est exactement celui de
// three.js r128 avec toneMappingExposure 1,08 (voir main.gd, _build_environment).
// Le jeu web dessine certains objets sans tonemap (ciel, pluie, faisceaux des projecteurs) :
// leur couleur est la valeur sRGB affichée. df_untonemap(d, e) donne la valeur linéaire à écrire
// pour qu'un pixel s'affiche avec la couleur sRGB d, e étant l'exposition de l'Environment.

vec3 df_untonemap(vec3 d, float e) {
	d = clamp(d, vec3(0.0), vec3(1.0));
	// sRGB approché de Godot : 1,055·x^(1/2,4) − 0,055.
	vec3 l = pow((d + 0.055) / 1.055, vec3(2.4));
	// Inverse de la matrice de sortie de l'ACES.
	vec3 y = vec3(dot(vec3(0.64303825, 0.31118675, 0.04577546), l),
			dot(vec3(0.05926869, 0.93143649, 0.00929492), l),
			dot(vec3(0.0059619, 0.06392902, 0.93011838), l));
	y = clamp(y, vec3(0.0), vec3(0.999));
	// Inverse de la courbe RRT + ODT : (x(x+A)−B) / (x(Cx+D)+E) = y.
	vec3 qa = 1.0 - y * 0.983729;
	vec3 qb = 0.0245786 - y * 0.432951;
	vec3 qc = -(0.000090537 + y * 0.238081);
	vec3 x = (-qb + sqrt(qb * qb - 4.0 * qa * qc)) / (2.0 * qa);
	// Inverse de la matrice d'entrée (et du facteur 1,8 de Godot).
	vec3 c = vec3(dot(vec3(1.76474097, -0.67577768, -0.08896329), x),
			dot(vec3(-0.14702785, 1.16025151, -0.01322366), x),
			dot(vec3(-0.03633683, -0.16243644, 1.19877327), x));
	return max(c, vec3(0.0)) / (1.8 * e);
}
