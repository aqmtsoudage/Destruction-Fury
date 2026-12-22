// Faux reflets de l'environnement pour la carrosserie, les vitres et les chromes quand le moteur
// n'en donne pas : en rendu Compatibilité (navigateur, téléphone) il n'y a pas de sonde de reflets
// (voir scripts/core/reflections.gd). Le cube des reflets « Simples » (ciel et nuages de la photo
// qui domine, sol, ou cube peint du Dôme) est lu ici directement ; la couleur obtenue s'ajoute à
// EMISSION, pondérée par Fresnel, la brillance de la surface et l'occlusion de la caisse.
// env_k = 0 coupe tout (Forward+ et Mobile : la sonde s'en charge).
uniform samplerCube env_cube : filter_linear_mipmap;
uniform float env_k = 0.0;

// Gain du reflet du vernis et des vitres : le cube est en couleurs affichées (au plus 1), alors que
// la lumière directe sur la tôle dépasse 1 : sans gain le reflet du ciel resterait invisible.
const float ENV_GAIN = 4.0;

// Couleur linéaire de l'environnement dans la direction réfléchie par la normale n (espace vue) ;
// bias flou le reflet (rugosité, de 0 à 5 niveaux de mipmap). Niveau imposé (textureLod) : la pente du
// reflet à l'angle rasant faisait choisir au GPU des niveaux trop petits, d'où un semis de points clairs.
vec3 car_env(vec3 n, vec3 view, mat4 inv_view, float bias) {
	vec3 r = reflect(-normalize(view), n);
	vec3 c = textureLod(env_cube, (inv_view * vec4(r, 0.0)).xyz, bias).rgb;
	// sRGB -> linéaire (approximation polynomiale)
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

// Fresnel de Schlick (f0 : réflectance de face).
float car_fresnel(vec3 n, vec3 view, float f0) {
	float x = 1.0 - clamp(dot(n, normalize(view)), 0.0, 1.0);
	float x2 = x * x;
	return f0 + (1.0 - f0) * x2 * x2 * x;
}
