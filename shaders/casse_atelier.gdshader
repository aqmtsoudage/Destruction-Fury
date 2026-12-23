shader_type spatial;
render_mode diffuse_lambert;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/casse_wet.gdshaderinc"
// Atelier de la Casse auto (scripts/arena/casse_night.gd) : un seul maillage, un seul dessin.
//   COLOR.rgb : couleur (racine carrée du linéaire) ; COLOR.a : lumière des lampes fixes, calculée une fois au
//   chargement (racine carrée, sur 8) ; UV : matière (0 à 2 : casse_wet.gdshaderinc, 3 : tôle ondulée) et rugosité ;
//   UV2 : métal et variation de teinte.
// La lampe principale ne garde ici que son reflet sur les surfaces mouillées.

uniform sampler2D roof_a : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roof_n : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec3 lamp_col = vec3(1.0, 0.55, 0.2);      // teinte des lampes (linéaire)
uniform vec3 lamp_pos = vec3(60.0, 7.4, 0.5);
uniform float floor_y = 1.4;

varying vec3 wp;
varying vec3 wn;
varying flat vec4 mat;

void vertex() {
	wp = VERTEX;                      // maillage construit en coordonnées du monde
	wn = NORMAL;
	mat = vec4(UV, UV2);
}

void fragment() {
	vec3 an = abs(wn);
	bool side = an.y <= 0.6;
	vec2 uv;
	vec3 tx, ty;                      // axes de la face : droite et haut
	if (!side) {
		uv = wp.xz; tx = vec3(1.0, 0.0, 0.0); ty = vec3(0.0, 0.0, -1.0);
	} else if (an.x > an.z) {
		uv = wp.zy; tx = vec3(0.0, 0.0, 1.0); ty = vec3(0.0, 1.0, 0.0);
	} else {
		uv = wp.xy; tx = vec3(1.0, 0.0, 0.0); ty = vec3(0.0, 1.0, 0.0);
	}
	vec3 c = COLOR.rgb * COLOR.rgb;
	float lit = COLOR.a * COLOR.a * 8.0;
	float r = mat.y, m = mat.z;
	vec2 b;
	if (mat.x > 2.5) {
		vec2 q = vec2(uv.x, side ? -uv.y : uv.y) * 0.3;
		c *= df_in(texture(roof_a, q).rgb);
		b = (texture(roof_n, q).rg * 2.0 - 1.0) * 1.6;
	} else {
		b = matiere(int(mat.x + 0.5), uv, side, wp.y - floor_y, mat.w, c, r, m);
	}
	c = clamp(c, 0.0, 1.0);
	vec3 n = normalize(wn + tx * b.x + ty * b.y);
	// Reflet de la lampe d'atelier : large sur le terne, serré sur le mouillé.
	vec3 l = lamp_pos - wp, v = normalize(CAMERA_POSITION_WORLD - wp);
	float d2 = dot(l, l), a2 = r * r * r * r;
	vec3 hv = normalize(l * inversesqrt(d2) + v);
	float nh = max(dot(n, hv), 0.0), q2 = nh * nh * (a2 - 1.0) + 1.0;
	vec3 sp = mix(vec3(0.04), c, m) * (a2 / (q2 * q2) * 4.0 / (6.0 + d2)) * step(0.0, dot(wn, l));
	ALBEDO = df_out(c);
	ROUGHNESS = r;
	METALLIC = m;
	EMISSION = df_out(lamp_col * (c * (1.0 - m) * lit + min(sp, vec3(4.0))));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
