// Miroirs de la vue cockpit (scripts/vehicle/car_mirrors.gd ; même calcul que ckMiroir dans docs/index.html).
// Une petite image de ce qu'il y a derrière (tex) est relue selon la direction que le miroir renvoie vers l'œil : l'image
// reste calée sur le décor entre deux rafraîchissements. nrm : normale d'un miroir réglé par son pilote, dans le repère de la
// pièce ; bomb : courbure (1/rayon) en largeur et en hauteur autour du centre ctr. to_cam : monde vers caméra du miroir, tn :
// tangentes de ses demi-champs. L'image reçue est déjà passée par le tonemap : df_untonemap la rend telle quelle à l'écran.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;

#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"

global uniform vec4 df_sky;
uniform sampler2D tex : filter_linear, repeat_disable;
uniform vec3 ctr;
uniform vec3 nrm;
uniform vec2 bomb;
uniform mat3 to_cam;
uniform vec2 tn = vec2(1.0);
uniform float ok = 0.0;

varying vec3 wp;
varying vec3 wn;

void vertex() {
	mat3 m = mat3(MODEL_MATRIX);
	wn = normalize(m * nrm) + m * vec3((VERTEX.xy - ctr.xy) * bomb, 0.0);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 d = to_cam * reflect(normalize(wp - CAMERA_POSITION_WORLD), normalize(wn));
	vec3 c = vec3(0.12, 0.13, 0.14);
	if (ok > 0.5 && d.z < 0.0) {
		vec2 uv = clamp(d.xy / (-d.z * tn) * 0.5 + 0.5, vec2(0.002), vec2(0.998));
		c = texture(tex, vec2(uv.x, 1.0 - uv.y)).rgb * vec3(0.86, 0.9, 0.91);
	}
	ALBEDO = df_out(df_untonemap(min(c, vec3(0.95)), df_sky.w));
}
