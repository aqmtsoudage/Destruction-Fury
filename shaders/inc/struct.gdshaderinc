// Outils communs aux charpentes et au béton des arènes à gradins (bloc « acier / tôle / béton » de docs/index.html).
// Les images struct_* sont lues sans conversion (comme en r128) : st_lin les passe en linéaire.
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;

vec3 st_lin(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, vec3(lessThanEqual(c, vec3(0.04045))));
}

// Salissure large selon la position (SALE du web).
vec3 st_sale(vec3 c, vec3 w) {
	vec3 mc = texture(macro_tex, w.xz / 48.0 + w.y * vec2(0.031, 0.023)).rgb;
	return c * (0.74 + 0.52 * mc.r) * mix(vec3(1.0), vec3(0.8, 0.66, 0.52), smoothstep(0.45, 0.8, mc.b) * 0.7);
}

// La même sans les plaques nettes, qui se liraient en damier sous les toits.
vec3 st_sale_doux(vec3 c, vec3 w) {
	vec3 mc = texture(macro_tex, w.xz / 48.0 + w.y * vec2(0.031, 0.023)).rgb;
	return c * (0.82 + 0.36 * mc.r) * vec3(0.95, 0.92, 0.88);
}

// Carte de normales sans tangentes de maillage : repère tiré des dérivées (uv : u à droite, v vers le haut de l'image).
// Le signe du déterminant le rend indépendant du sens de dFdy.
vec3 st_normale(vec3 n, vec3 p, vec2 uv, vec3 m) {
	vec3 px = dFdx(p);
	vec3 py = dFdy(p);
	vec2 ux = dFdx(uv);
	vec2 uy = dFdy(uv);
	vec3 r1 = cross(py, n);
	vec3 r2 = cross(n, px);
	float s = sign(dot(px, r1));
	vec3 t = (r1 * ux.x + r2 * uy.x) * s;
	vec3 b = (r1 * ux.y + r2 * uy.y) * s;
	float k = inversesqrt(max(max(dot(t, t), dot(b, b)), 1e-20));
	return normalize(t * (m.x * k) + b * (m.y * k) + n * m.z);
}
