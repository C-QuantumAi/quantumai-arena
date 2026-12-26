#include "sprite_lib.frag.glsl"
// QuantumAI Arena — living painting: moves the water and the sky of a stage painting and adds light beams.
// tex1 = flow map (RG way and speed, B water)   tex2 = masks (R sky, G light in the clouds)   see tools/stagefx.py
// param 0,1 light (0-1)   2 beams   3 swell in px   4,5 painting size in px   6 water speed   7 sky speed   8-10 beam colour
//       11 sway in px where tex2 is blue (leaves, crowds, hot air)   12 how fast it sways   13 beams 0 fall like sunlight, 1 shine all round
//       14 pulses of light running outwards from the light through whatever is bright   15 how fast they run (px/s)
const float VMAX = 220.0;
float T;
vec2 PX;

vec2 wayAt(vec2 uv) { return (ikemenSampleTex1(uv).rg - 0.50196) * 2.0 * VMAX; }
float hash(float n) { return fract(sin(n * 12.9898) * 43758.5453); }

// ocean wave spectrum: long swells carry short waves, each at its own deep-water speed (w = sqrt(g k))
vec3 swell(vec2 p) {
	vec3 o = vec3(0.0);
	float len = 430.0, amp = 1.0, a = 0.35;
	for (int i = 0; i < 6; i++) {
		vec2 dir = vec2(cos(a), sin(a) * 0.55);
		float k = 6.2831853 / len, w = sqrt(980.0 * k) * 0.62;
		float ph = dot(p, dir) * k - w * T + float(i) * 1.7;
		o.xy += dir.yx * vec2(0.6, 1.0) * amp * sin(ph);
		o.z += amp * cos(ph) * (430.0 / len) * 0.16;
		len *= 0.67; amp *= 0.70; a += 2.13;
	}
	return o;
}

// the picture carried along by the flow: two copies half a cycle apart, each fading out before it starts over
vec3 carried(vec2 uv, vec2 v, float period, float ph, vec3 still, int area) {
	float q = T / period + ph, a = fract(q), b = fract(q + 0.5), w = 1.0 - abs(1.0 - 2.0 * a);
	vec2 side = vec2(-v.y, v.x) / (length(v) + 1.0);
	vec2 ua = uv - (v * (a - 0.5) * period + side * (hash(floor(q)) - 0.5) * 16.0) * PX;
	vec2 ub = uv - (v * (b - 0.5) * period + side * (hash(floor(q + 0.5) + 9.0) - 0.5) * 16.0) * PX;
	float ma = area == 0 ? ikemenSampleTex1(ua).b : ikemenSampleTex2(ua).r;
	float mb = area == 0 ? ikemenSampleTex1(ub).b : ikemenSampleTex2(ub).r;
	vec3 ca = mix(still, ikemenSpriteColor(ua).rgb, smoothstep(0.45, 0.8, ma));
	vec3 cb = mix(still, ikemenSpriteColor(ub).rgb, smoothstep(0.45, 0.8, mb));
	return mix(cb, ca, w);
}

void main(void) {
	T = sTime / 60.0;
	PX = 1.0 / vec2(param[4], param[5]);
	vec2 uv = ikemenSpriteUV();
	vec4 c = ikemenSpriteColor(uv);
	vec3 f = ikemenSampleTex1(uv).rgb;
	vec3 m = ikemenSampleTex2(uv).rgb;
	vec3 col = c.rgb;
	vec2 v = (f.rg - 0.50196) * 2.0 * VMAX;
	float ph = 0.5 + 0.35 * sin(uv.x * 19.0 + uv.y * 7.0) + 0.3 * sin(uv.y * 23.0 - uv.x * 11.0);

	if (param[11] > 0.0 && m.b > 0.01) {
		vec2 p = uv / PX; float t = T * param[12];
		vec2 s = vec2(sin(t + p.y * 0.021 + 2.0 * sin(p.x * 0.013 + t * 0.31)) + 0.5 * sin(t * 1.7 + p.x * 0.052 + p.y * 0.031),
		              0.5 * sin(t * 1.3 + p.x * 0.047 + 1.7 * sin(p.y * 0.017)));
		col = ikemenSpriteColor(uv + s * param[11] * m.b * PX).rgb;
	}

	if (f.b > 0.01) {
		vec3 s = swell(uv / PX);
		vec2 u = uv + s.xy * param[3] * f.b * PX;
		vec3 still = ikemenSpriteColor(u).rgb;
		v *= param[6];
		float sp = length(v), fast = smoothstep(62.0, 105.0, sp), slow = 1.0 - smoothstep(18.0, 40.0, sp), mid = 1.0 - fast - slow;
		vec3 w = vec3(0.0);
		if (fast > 0.01) w += fast * carried(u, v, 0.75, ph * 1.3, still, 0);
		if (mid > 0.01) w += mid * carried(u, v, 1.7, ph, still, 0);
		if (slow > 0.01) w += slow * carried(u, v, 3.6, ph, still, 0);
		w *= 1.0 + s.z * 0.10;
		col = mix(col, w, smoothstep(0.0, 0.7, f.b));
	}
	if (m.r > 0.01) {
		vec3 k = carried(uv, v * param[7], 7.0, ph * 0.6, c.rgb, 1);
		col = mix(col, k, smoothstep(0.0, 0.6, m.r));
	}

	// god rays: walk towards the light and count how much of it gets through the moving clouds
	if (param[2] > 0.0) {
		vec2 L = vec2(param[0], param[1]), d = L - uv;
		float asp = param[4] / param[5], dist = length(d * vec2(asp, 1.0)), acc = 0.0;
		float jit = 0.25 + 0.5 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
		for (int i = 0; i < 10; i++) {
			vec2 q = uv + d * (float(i) + jit) / 10.0;
			acc += ikemenSampleTex2(q + vec2(sin(T * 0.21 + q.y * 9.0), 0.0) * 0.006).g * (0.4 + 0.6 * float(i) / 10.0);
		}
		bool round = param[13] > 0.5;
		float an = round ? atan(-d.x * asp, -d.y) : atan(-d.x * asp, max(-d.y, 0.0001)), sw = T * 0.05;
		// a few broad shafts that open and close as the clouds pass, not a fan of thin lines
		float beams = 0.5 + 0.5 * sin(an * (round ? 7.0 : 6.5) + 1.1 + 0.9 * sin(sw * 2.1)) * sin(an * 11.0 - sw * 3.0);
		beams = smoothstep(0.30, 0.95, beams) + 0.25 * smoothstep(0.4, 1.0, 0.5 + 0.5 * sin(an * 21.0 + sw * 4.0));
		float down = smoothstep(0.02, 0.30, dist) * (round ? 1.0 : smoothstep(1.25, 0.45, abs(an)));
		float ray = (acc / 10.0) * (0.12 + beams) * exp(-dist * 1.5) * down;
		col += (1.0 - col) * (1.0 - 0.45 * col) * ray * param[2] * vec3(param[8], param[9], param[10]);
	}
	if (param[14] > 0.0) {
		float asp = param[4] / param[5], r = length((uv - vec2(param[0], param[1])) * vec2(param[4], param[5]));
		float w = pow(0.5 + 0.5 * sin(r * 0.0105 - T * param[15] * 0.0105), 12.0) + 0.5 * pow(0.5 + 0.5 * sin(r * 0.0062 - T * param[15] * 0.0081 + 2.0), 18.0);
		float l = dot(col, vec3(0.299, 0.587, 0.114));
		col += col * w * param[14] * smoothstep(0.16, 0.62, l) * smoothstep(1500.0, 500.0, r);
	}
	FragColor = vec4(col, c.a);
}
