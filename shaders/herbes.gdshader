// Banque d'herbes (scripts/arena/herbes.gd) : cartes découpées dans l'atlas commun. Pied à la couleur du sol peint, vent par
// rafales qui traversent la nappe (pied fixe), lumière à travers la feuille à contre-jour. Même matière que HERBES dans
// docs/index.html.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx, skip_vertex_transform, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D sol_col : source_color, filter_linear, repeat_disable;      // peinture du sol (GroundMarks)
uniform vec2 g_origin;
uniform vec2 g_size;
uniform float haut = 1.0;          // hauteur de la plante (m), balancement et transparence (extras du .glb)
uniform float vent = 1.0;
uniform float trans = 1.0;
uniform vec3 clarte = vec3(1.0);   // Pacific Fury : soleil plus rasant
uniform vec4 tapis = vec4(0.0);    // couleur linéaire du pied à la place de celle du sol peint (a : part)
uniform float wind = 0.3;
uniform float soleil = 1.0;        // 0 la nuit, moins sous les nuages
uniform vec3 key_dir = vec3(0.0, 1.0, 0.0);      // vers le soleil (Weather)

// Pelouse : usée par les roues comme les touffes du Stade et de la Clairière (mêmes paliers que grass_tuft.gdshader).
uniform bool use_on = false;
uniform sampler2D rut_tex : filter_linear, repeat_disable, hint_default_black;       // profondeur d'ornière (1 = 255 mm)
uniform sampler2D flat_mask : filter_nearest, repeat_disable, hint_default_black;    // terre retournée

varying vec3 v_n;
varying flat vec3 v_use;
varying vec3 v_pos;
varying float v_h;                 // hauteur dans la plante (0 : pied, 1 : pointe)
varying float v_pied;              // part de la couleur du sol
varying flat vec3 v_sol;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	mat3 m = mat3(MODEL_MATRIX);
	vec3 q = VERTEX;
	v_use = vec3(1.0);
	if (use_on) {
		v_use *= 0.82 + 0.36 * fract(o.x * 7.13 + o.z * 3.71);      // d'une touffe à l'autre
		vec2 u = (o.xz + g_origin) / g_size;
		vec2 du = vec2(0.21) / g_size;
		float dp = 0.255 * max(textureLod(rut_tex, u, 0.0).r, max(textureLod(rut_tex, u + du, 0.0).r, textureLod(rut_tex, u - du, 0.0).r));
		int n_use = dp > 0.016 ? 3 : dp > 0.01 ? 2 : dp > 0.003 || textureLod(flat_mask, u, 0.0).r > 0.5 ? 1 : 0;
		if (n_use > 0 && clamp(u, 0.0, 1.0) == u) {
			float tw = n_use == 1 ? 0.98 : n_use == 2 ? 0.82 : 0.55;
			q *= vec3(tw, n_use == 1 ? 0.6 : n_use == 2 ? 0.4 : 0.22, tw);
			float ti = n_use == 1 ? 0.06 : n_use == 2 ? 0.1 : 0.12;
			q.yz = vec2(q.y * cos(ti) - q.z * sin(ti), q.y * sin(ti) + q.z * cos(ti));
			o.y -= 0.012 * float(n_use);
			v_use *= n_use == 1 ? vec3(0.93, 0.86, 0.66) : n_use == 2 ? vec3(0.98, 0.82, 0.55) : vec3(1.0, 0.78, 0.5);
		}
	}
	float debout = max(normalize(m[1]).y, 0.0);
	float ech = length(m[0]);
	v_h = clamp(VERTEX.y / haut, 0.0, 1.0);
	v_sol = mix(df_in(textureLod(sol_col, (o.xz + g_origin) / g_size, 0.0).rgb), tapis.rgb, tapis.a);
	v_pied = 1.0 - smoothstep(0.0, min(0.17, haut * 0.45), VERTEX.y * ech);
	float ph = dot(o.xz, vec2(1.7, 2.3));
	float raf = max(sin(dot(o.xz, vec2(0.19, 0.11)) - TIME * (1.1 + wind) + sin(o.z * 0.13 + o.x * 0.07) * 1.4), 0.0);
	raf *= raf;
	float k = v_h * v_h * vent * haut * debout;
	float bx = k * (raf * (0.08 + wind * 0.24) + sin(TIME * 1.9 + ph) * (0.014 + wind * 0.035))
		+ sin(TIME * 6.0 + ph + VERTEX.x * 23.0 + VERTEX.y * 11.0) * v_h * vent * (0.002 + wind * 0.008) * debout;
	float bz = k * (-raf * (0.03 + wind * 0.09) + cos(TIME * 1.4 + ph * 1.7) * (0.012 + wind * 0.03));
	vec3 w = o + m * q + vec3(bx, -(bx * bx + bz * bz) / max(haut, 0.1) * 0.8, bz);
	// Plant couché : éclairé comme debout.
	vec3 n = debout < 0.7 ? vec3(0.0, 1.0, 0.0) : normalize(m * NORMAL);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	v_pos = w;
	v_n = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	NORMAL = v_n;
}

void fragment() {
	vec4 t = texture(atlas, UV);
	vec3 c = mix(df_in(t.rgb) * clarte, v_sol, v_pied * 0.75);
	float tr = max(dot(normalize(v_pos - CAMERA_POSITION_WORLD), key_dir), 0.0);
	c *= mix(0.78, 1.08, smoothstep(0.0, 0.5, v_h)) * (1.0 + tr * tr * v_h * trans * soleil * vec3(0.75, 0.8, 0.3));
	ALBEDO = df_out(c * v_use);
	// Découpe sur un pixel (a2c du jeu web) ; de loin, l'opacité est relevée : les brins fins disparaissaient.
	vec2 e = fwidth(UV) * vec2(textureSize(atlas, 0));
	ALPHA = min(t.a * (1.0 + 0.45 * clamp(log2(max(max(e.x, e.y), 1.0)), 0.0, 5.0)), 1.0);
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 0.9;
	SPECULAR = 0.08;
	METALLIC = 0.0;
	NORMAL = normalize(v_n);
}
