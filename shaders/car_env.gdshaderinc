// Faux reflets de l'environnement pour la carrosserie, les vitres et les chromes quand le moteur
// n'en donne pas : en rendu Compatibilité (navigateur, téléphone) il n'y a pas de sonde de reflets
// (voir scripts/core/reflections.gd). Le cube des reflets « Simples » (bande précalculée de l'arène
// et du moment, Backdrop.arena_cube) est lu ici directement ; la couleur obtenue s'ajoute à
// EMISSION, pondérée par Fresnel, la brillance de la surface et l'occlusion de la caisse.
// env_k = 0 coupe tout (Forward+ et Mobile : la sonde s'en charge).
#include "res://shaders/inc/rendu.gdshaderinc"

uniform samplerCube env_cube : filter_linear_mipmap;
uniform float env_k = 0.0;
global uniform vec3 df_env;      // lumière du ciel de l'instant / celle de la bande (nuages, soir, éclair : Weather._set_hemi)

// Force du reflet des vitres (celle du vernis vient de la finition, env_fin.x). Le cube tient la lumière de l'arène (racine carrée de la lumière / 4,
// tools/gen_cenv_web.js), pas des couleurs affichées : plus besoin de la multiplier par 4.
// Sous 1 : en rasant, un toit ou une vitre pris de derrière reflète l'horizon, et la couleur de la voiture doit rester lisible.
const float ENV_GAIN = 0.65;

// Couleur linéaire de l'environnement dans la direction réfléchie par la normale n (espace vue) ;
// bias flou le reflet (rugosité, de 0 à 5 niveaux de mipmap). Niveau imposé (textureLod) : la pente du
// reflet à l'angle rasant faisait choisir au GPU des niveaux trop petits, d'où un semis de points clairs.
vec3 car_env(vec3 n, vec3 view, mat4 inv_view, float bias) {
	vec3 r = reflect(-normalize(view), n);
	vec3 c = textureLod(env_cube, (inv_view * vec4(r, 0.0)).xyz, bias).rgb;
	return c * c * 4.0 * df_env;
}

// Ajoute le reflet r (linéaire) à une émission. La Compatibilité attend EMISSION en sRGB : ajouté tel quel, un reflet de 0,05 y tombait à 0,004.
vec3 car_add(vec3 em, vec3 r) {
	return df_out(df_in(em) + r);
}

// Facteur de lumière appliqué à une couleur que la Compatibilité garde en sRGB.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
#define df_k(k) pow(k, 0.4545)
#else
#define df_k(k) (k)
#endif

// Fresnel de Schlick (f0 : réflectance de face).
float car_fresnel(vec3 n, vec3 view, float f0) {
	float x = 1.0 - clamp(dot(n, normalize(view)), 0.0, 1.0);
	float x2 = x * x;
	return f0 + (1.0 - f0) * x2 * x2 * x;
}
