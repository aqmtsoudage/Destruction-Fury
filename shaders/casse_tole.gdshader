shader_type spatial;
render_mode diffuse_lambert, cull_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
// Épaves de la Casse auto à partir de Standard (Low garde casse_wet.gdshader) : peinture qui part en écailles sur un
// liseré d'apprêt, rouille en plaques plus épaisse en bas de caisse, sur les arêtes et dans les plis, coulures,
// vitres sombres, creux assombris. Posé par la position, sans UV. Mêmes calculs que toleM dans docs/index.html.
// Image (tools/gen_casse_tole.py) : R champ d'écaillage, V ton de la rouille, B coulures.
// CUSTOM0 (CasseEpaves) : distances aux arêtes vives et matière (0 peinture, 1 bas de caisse, 2 vitre).
// INSTANCE_CUSTOM : sous une autre épave, graine, usure de cette voiture, assombrissement.
// `rempart` : la lumière de la météo unique sans aucune lampe (braise du couchant sur les arêtes hautes, lueur de
// l'atelier sur les épaves proches, pied sombre et mouillé, second plan dans la brume).

uniform sampler2D tole_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool rempart = false;
// Casse auto : dessus de la piste, lueur de l'atelier (juste derrière sa façade), brume (couleur de Weather).
const float BANK = 1.4;
const vec3 LUEUR = vec3(69.0, 4.4, 0.0);
const vec3 BRUME = vec3(0.0129, 0.0171, 0.0423);

varying vec3 vtp;
varying vec3 vtn;
varying vec3 vte;
varying vec3 vrw;
varying vec3 vtk;
varying vec2 vtw;

void vertex() {
	vec3 sc = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	float seed = INSTANCE_CUSTOM.y;
	vte = CUSTOM0.xyz;
	vtp = VERTEX * vec3(1.0, sc.y, 1.0) + vec3(seed * 7.31, 0.0, seed * 3.17);
	vtk = vec3(CUSTOM0.w, INSTANCE_CUSTOM.x, VERTEX.y * sc.y);
	vrw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Rempart : les épaves basculent, la face vue de dessus se juge dans le monde.
	vtn = rempart ? normalize(mat3(MODEL_MATRIX) * NORMAL) : NORMAL;
	vtw = INSTANCE_CUSTOM.zw;
}

// L'image se lit comme dans le jeu web : haut de l'image en haut de la tôle.
vec3 tole(vec2 p) {
	return texture(tole_tex, vec2(p.x, 1.0 - p.y)).rgb;
}

void fragment() {
	vec3 an = abs(normalize(vtn));
	float side = 1.0 - step(0.6, an.y), y = vtk.z;
	vec2 u = side < 0.5 ? vtp.xz : (an.x > an.z ? vtp.zy : vtp.xy);
	vec3 s = tole(u * 0.625), z = tole(vec2(u.x * 0.19 + u.y * 0.06, u.y * 0.19 - u.x * 0.06) + 0.37);
	vec3 c = COLOR.rgb;
	vec3 qe = vte;
	float bas = 1.0 - smoothstep(0.05, 0.36, y);
	float ar = 1.0 - smoothstep(0.0, 0.085, min(qe.x, min(qe.y, qe.z)) + (s.g - 0.42) * 0.14);
	float w = clamp(vtw.x + 0.24 * bas + 0.3 * ar + (z.r - 0.5) * 0.34, 0.0, 0.82);
	float f = fwidth(s.r) + 0.006;
	float nu = 1.0 - smoothstep(w - f, w + f, s.r);
	float g = clamp(s.g + (z.g - 0.45) * 0.4, 0.0, 1.0);
	vec3 ro = g < 0.5 ? mix(vec3(0.02, 0.012, 0.009), vec3(0.14, 0.052, 0.02), g * 2.0) : mix(vec3(0.14, 0.052, 0.02), vec3(0.46, 0.165, 0.03), g * 2.0 - 1.0);
	float tr = 0.5, th = 0.0;
	if (vtk.x < 0.5) {
		float ap = 1.0 - smoothstep(w + 0.06 - f, w + 0.06 + f, s.r) - nu;
		float ha = 1.0 - smoothstep(w, w + 0.3, s.r);
		float co = side * s.b * smoothstep(0.06, 0.4, w + z.b * 0.3);
		float lu = dot(c, vec3(0.3, 0.59, 0.11));
		// peinture passée et farineuse sur les dessus, film de route en bas
		c = mix(c, vec3(lu * 1.15 + 0.03), 0.14 + (1.0 - side) * 0.45 * z.g) * (0.74 + 0.34 * z.g + 0.18 * s.g);
		c = mix(c, vec3(0.075, 0.05, 0.033), bas * 0.4);
		c = mix(c, c * vec3(0.72, 0.42, 0.24) + vec3(0.05, 0.014, 0.0), ha * ha * 0.85);
		c = mix(c, vec3(0.19, 0.062, 0.016), co * 0.85);
		c = mix(c, vec3(0.33, 0.29, 0.22), ap * 0.85);
		c = mix(c, ro, nu);
		tr = mix(0.38, 0.9, max(nu, co * 0.7));
		th = (1.0 - nu) * 0.0025 + nu * s.g * 0.007;
	} else if (vtk.x < 1.5) {
		c = mix(vec3(0.014, 0.013, 0.013) * (0.6 + 0.9 * s.g), ro * 0.6, nu * 0.8);
		tr = 0.72;
		th = s.g * 0.003;
	} else {
		float fe = (1.0 - smoothstep(0.001, 0.009, abs(z.r - 0.5))) * step(0.5, z.g);
		c = mix(vec3(0.005, 0.006, 0.007), vec3(0.055, 0.048, 0.038), smoothstep(0.45, 1.0, s.r) * 0.5 + bas * 0.3) + fe * 0.2;
		tr = 0.13;
	}
	float ta = mix(0.22, 1.0, smoothstep(0.0, 0.23, y)) * (1.0 - 0.6 * vtk.y * smoothstep(0.6, 0.8, y)) * vtw.y;
	c *= ta;
	// petit relief par les dérivées, effacé au loin
	vec3 n = normalize(NORMAL), sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float det = dot(sx, r1), fd = 1.0 - smoothstep(4.0, 18.0, length(VERTEX));
	n = normalize(abs(det) * n - sign(det) * (dFdx(th) * r1 + dFdy(th) * r2) * fd);
	NORMAL = n;
	ALBEDO = df_out(c);
	ROUGHNESS = tr;
	METALLIC = 0.0;
	// appoint de ciel de nuit, propre aux épaves : la lumière de l'arène ne change pas
	vec3 nw = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 e = c * vec3(0.3, 0.38, 0.62) * (0.22 + 0.78 * max(nw.y, 0.0)) * ta;
	if (vtk.x > 1.5) {
		vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, n), 0.0)).xyz;
		float fr = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 3.0);
		e += mix(vec3(0.13, 0.062, 0.032), vec3(0.028, 0.036, 0.052), smoothstep(0.0, 0.45, r.y)) * (0.25 + 0.75 * fr) * ta;
	}
	if (rempart) {
		float pied = 1.0 - smoothstep(0.2, 1.7, vrw.y - BANK);
		c *= 1.0 - 0.5 * pied;
		e *= 1.0 - 0.5 * pied;
		ROUGHNESS = mix(tr, 0.24, pied * 0.65);
		// lumière du ciel de la piste, braise du couchant sur les arêtes hautes, lueur de l'atelier sur les épaves proches
		vec3 ct = normalize(vec3(-vrw.x, 8.0, -vrw.z));
		e += c * vec3(0.3, 0.27, 0.33) * max(dot(nw, ct), 0.0) * vtw.y;
		float cr = smoothstep(2.2, 5.6, vrw.y - BANK), li = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 2.0);
		e += vec3(1.0, 0.4, 0.13) * cr * (0.05 * max(dot(nw, vec3(-0.78, 0.6, 0.18)), 0.0) + 0.07 * li * max(nw.y, 0.0)) * vtw.y;
		vec3 al = LUEUR - vrw;
		float da = length(al);
		e += c * vec3(1.0, 0.6, 0.28) * (0.25 + 0.75 * max(dot(nw, al / da), 0.0)) * 1.5 * pow(max(1.0 - da / 34.0, 0.0), 1.5);
		// second plan : un voile de brume en plus
		float brume = 0.44 * (1.0 - step(0.56, vtw.y));
		c *= 1.0 - brume;
		e = mix(e, BRUME, brume);
		ALBEDO = df_out(c);
	}
	EMISSION = df_out(e);
}
