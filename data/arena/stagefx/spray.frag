#include "sprite_lib.frag.glsl"
// QuantumAI Arena — spray: droplets thrown up where water breaks. Each flies its own arc (throw, gravity, wind, drag).
// tex1 = where it breaks, one texel per spot: RG place, B power   param 0,1 painting size  2 spots  3 wind px/s  4-6 colour  7 gravity
float hash(float n) { return fract(sin(n) * 43758.5453); }
void main(void) {
	float T = sTime / 60.0;
	vec2 S = vec2(param[0], param[1]), P = ikemenSpriteUV() * S;
	float sum = 0.0;
	int n = int(param[2]);
	for (int e = 0; e < n; e++) {
		vec3 s = ikemenSampleTex1(vec2((float(e) + 0.5) / 16.0, 0.5)).rgb;
		vec2 o = s.rg * S; float pw = s.b;
		vec2 far = abs(P - o - vec2(40.0, -70.0)) / (60.0 + 200.0 * pw);
		if (far.x > 1.0 || far.y > 1.0) continue;
		float gb = float(e) * 2.4;
		// the soft burst of mist under the droplets
		for (int k = 0; k < 2; k++) {
			float q = T / 1.7 + float(k) * 0.5 + hash(float(e) * 5.1), a = fract(q), up = 0.55 + 0.45 * sin((T - a * 1.7) * 1.9 + gb);
			vec2 x = (P - o - vec2(param[3] * a * 0.8 + (hash(floor(q) + gb) - 0.5) * 60.0, -95.0 * a * pw * (0.4 + up))) / (vec2(62.0, 46.0) * (0.45 + a) * (0.5 + pw));
			sum += 0.16 * up * exp(-dot(x, x) * 1.5) * smoothstep(0.0, 0.2, a) * (1.0 - a) * (0.75 + 0.25 * sin(P.x * 0.11 + P.y * 0.07 + a * 9.0));
		}
		for (int j = 0; j < 14; j++) {
			float id = float(e) * 37.0 + float(j) * 3.7 + 1.0, r0 = hash(id), life = 0.9 + 0.8 * r0;
			float q = T / life + r0 * 7.0, a = fract(q), t = a * life;
			vec3 r = fract(sin(vec3(1.0, 1.7, 2.3) * (id + floor(q) * 17.31)) * 43758.5453);     // new throw every life
			float gust = 0.55 + 0.45 * sin((T - t) * 1.9 + gb);                                   // the sea breaks in bursts
			float v0 = (110.0 + 250.0 * r.y) * pw * (0.5 + gust), an = (r.x - 0.5) * 1.5;
			vec2 v = vec2(an, an * an * 0.5 - 1.0) * v0;
			vec2 x = P - o - vec2((r.z - 0.5) * 130.0 * pw, 0.0) - v * t * (1.0 - 0.22 * t) - vec2(param[3], param[7]) * 0.5 * t * t;
			if (dot(x, x) > 400.0) continue;
			vec2 u = (v * (1.0 - 0.44 * t) + vec2(param[3], param[7]) * t) * 0.030;               // blurred along its path
			float sz = mix(0.7, 1.9, fract(r.z * 7.0)) * (1.0 - 0.4 * a), d = length(x + u * clamp(-dot(x, u) / max(dot(u, u), 0.001), 0.0, 1.0));
			sum += (smoothstep(sz + 1.2, sz - 0.6, d) + 0.10 * exp(-d * d / (sz * sz * 8.0))) * 0.62 * smoothstep(1.0, 0.45, a) * (0.35 + 0.65 * gust);
		}
	}
	float k = clamp(sum, 0.0, 1.0) * alpha;
	FragColor = vec4(vec3(param[4], param[5], param[6]) * k, k);
}
