// Corps de car_socket.gdshader (un logement) et de car_socket_lot.gdshader (LOT : tous ceux d'une voiture en un seul dessin).
// Lot : UV2.y = rang + 1 ; réglages dans ls (CarLot, 5 vecteurs par logement) : 3 lignes de sa matrice dans le repère de la
// caisse, hs et fz, puis depth, seed, rnd et 1 pour un feu arrière.
#ifdef LOT
uniform vec4 ls[120];
uniform vec3 refl_h : source_color = vec3(0.55, 0.55, 0.56);
uniform vec3 lens_h : source_color = vec3(0.75, 0.78, 0.8);
uniform vec3 refl_t : source_color = vec3(0.45, 0.1, 0.08);
uniform vec3 lens_t : source_color = vec3(0.6, 0.06, 0.05);
varying flat vec4 v_hs;
varying flat vec4 v_op;
#else
uniform vec3 hs = vec3(0.085, 0.065, 0.025);
uniform float fz = 1.0;
uniform bool rnd = false;
uniform float depth = 0.13;
uniform vec3 refl : source_color = vec3(0.55, 0.55, 0.56);
uniform vec3 lens : source_color = vec3(0.75, 0.78, 0.8);
uniform float seed = 0.0;
#endif

varying vec3 opos;
varying vec3 onrm;
varying vec3 ocam;

float hh(float n, float sd) {
	return fract(sin(n * 12.9898 + sd * 78.233) * 43758.5453);
}

void vertex() {
	opos = VERTEX;
	onrm = NORMAL;
#ifdef LOT
	int li = int(UV2.y - 0.5) * 5;
	vec4 r0 = ls[li];
	vec4 r1 = ls[li + 1];
	vec4 r2 = ls[li + 2];
	v_hs = ls[li + 3];
	v_op = ls[li + 4];
	if (dot(r0, r0) + dot(r1, r1) == 0.0) {
		VERTEX = vec3(0.0);                    // logement parti ou caché
		ocam = vec3(0.0);
	} else {
		mat4 pm = transpose(mat4(r0, r1, r2, vec4(0.0, 0.0, 0.0, 1.0)));
		ocam = (inverse(MODEL_MATRIX * pm) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
		VERTEX = (pm * vec4(VERTEX, 1.0)).xyz;
		NORMAL = mat3(pm) * NORMAL;
	}
#else
	ocam = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
#endif
}

void fragment() {
#ifdef LOT
	vec3 hs = v_hs.xyz;
	float fz = v_hs.w;
	float depth = v_op.x;
	float seed = v_op.y;
	bool rnd = v_op.z > 0.5;
	vec3 refl = v_op.w > 0.5 ? refl_t : refl_h;
	vec3 lens = v_op.w > 0.5 ? lens_t : lens_h;
#endif
	vec3 c = vec3(0.018, 0.017, 0.016);
	float rg = 0.75;
	float mt = 0.0;
	vec3 ro = opos;
	vec3 rd = normalize(opos - ocam);
	if (onrm.z * fz > 0.55 && rd.z * fz < -0.01) {
		// Ouverture : coordonnées de -1 à 1 sur la face avant.
		vec2 uv = ro.xy / hs.xy;
		float e = rnd ? length(uv) : max(abs(uv.x), abs(uv.y));
		float ang = atan(uv.y, uv.x);
		float zf = fz * hs.z;
		float zb = fz * (hs.z - depth);
		float tb = (zb - ro.z) / rd.z;
		float t = tb;
		bool wall = false;
		vec2 hw = hs.xy * 0.9;
		if (rnd) {
			float rr = min(hw.x, hw.y);
			float a = dot(rd.xy, rd.xy);
			float b = dot(ro.xy, rd.xy);
			float cc = dot(ro.xy, ro.xy) - rr * rr;
			float di = b * b - a * cc;
			if (a > 1e-6 && di > 0.0) {
				float tw = (-b + sqrt(di)) / a;
				if (tw > 0.0 && tw < t) {
					t = tw;
					wall = true;
				}
			}
		} else {
			float tx = abs(rd.x) > 1e-5 ? (sign(rd.x) * hw.x - ro.x) / rd.x : 1e3;
			float ty = abs(rd.y) > 1e-5 ? (sign(rd.y) * hw.y - ro.y) / rd.y : 1e3;
			float tw = min(tx, ty);
			if (tw > 0.0 && tw < t) {
				t = tw;
				wall = true;
			}
		}
		vec3 h = ro + rd * t;
		float dz = clamp(abs(h.z - zf) / depth, 0.0, 1.0);
		if (wall) {
			// Parois : plastique noir, un peu de reflet du réflecteur près du fond.
			c = mix(vec3(0.05, 0.048, 0.046), refl * 0.18, dz * 0.6);
		} else {
			// Fond : réflecteur cabossé (cuvette chromée sombre), douille au centre.
			vec2 b2 = h.xy / hw;
			float r = length(b2);
			float dent = 0.7 + 0.3 * sin(atan(b2.y, b2.x) * 5.0 + seed * 3.0) * sin(r * 9.0 + seed);
			c = refl * mix(0.55, 0.12, clamp(r, 0.0, 1.0)) * dent;
			mt = 0.6;
			rg = 0.4;
			if (r < 0.32) {
				c = mix(vec3(0.03), vec3(0.22, 0.2, 0.17), smoothstep(0.2, 0.3, r));
				mt = 0.3;
			}
		}
		c *= mix(1.0, 0.3, dz);
		// Éclats de verre restés sur le bord de l'ouverture.
		float sh = 0.8 + 0.17 * hh(floor((ang + 3.1416) * 2.2), seed) + 0.05 * sin(ang * 23.0 + seed);
		if (e > sh) {
			c = lens * 0.55;
			rg = 0.08;
			mt = 0.15;
		}
	}
	ALBEDO = c;
	ROUGHNESS = rg;
	METALLIC = mt;
}
