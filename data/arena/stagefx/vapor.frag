#include "sprite_lib.frag.glsl"
// QuantumAI Arena — ray-marched vapor: walks through a slab of moving cloud noise, lit from one side.
// tex1 = noise   param 0 width/height  1 density  2,3 light (0-1)  4 drift  5 middle  6 half height  7 size  8-10 colour  11 shade  12 use tex2 blue as what stands in front  13 glow: 0 covers what is behind it, 1 only adds its own light
vec2 fold(vec2 p) { return abs(fract(p * 0.5) * 2.0 - 1.0); }      // mirrored tiling: no seams
float T;
float cloud(vec3 p, bool fine) {
	float d = param[4] * T;
	float a = ikemenSampleTex1(fold(p.xy * vec2(0.55, 1.1) + vec2(-d, p.z * 0.9))).r;
	float b = ikemenSampleTex1(fold(p.xy * vec2(1.7, 2.9) + vec2(-d * 1.9 + p.z * 1.7, T * 0.006))).g;
	if (!fine) return a * 0.62 + b * 0.38;
	float e = ikemenSampleTex1(fold(p.xy * vec2(4.6, 7.0) + vec2(-d * 3.1, p.z * 2.3 - T * 0.013))).b;
	return a * 0.55 + b * 0.30 + e * 0.15;
}
void main(void) {
	T = sTime / 60.0;
	vec2 uv = ikemenSpriteUV();
	float y = (uv.y - param[5]) / param[6], shape = exp(-y * y * 1.6);
	if (shape < 0.02) { FragColor = vec4(0.0); return; }
	vec3 p = vec3(uv.x * param[0], uv.y, 0.0) * param[7];
	vec3 L = normalize(vec3((param[2] - uv.x) * param[0], param[3] - uv.y, -0.35)) * 0.10;
	float through = 1.0, light = 0.0;
	for (int i = 0; i < 6; i++) {
		p.z = (float(i) + 0.5) / 6.0;
		float d = smoothstep(0.50, 0.92, cloud(p, true) * (0.72 + 0.28 * shape)) * shape * param[1];
		if (d > 0.003) {
			float sh = smoothstep(0.42, 0.95, cloud(p + L, false));
			float a = 1.0 - exp(-d * 0.72);
			light += through * a * mix(param[11], 1.0, exp(-sh * 2.2));
			through *= 1.0 - a;
		}
	}
	// things that stand in front of this vapor (tex2 blue), if the stage says so
	float front = param[12] > 0.5 ? 1.0 - ikemenSampleTex2(uv).b : 1.0;
	float al = (1.0 - through) * alpha * front;
	FragColor = vec4(vec3(param[8], param[9], param[10]) * light * alpha * front * mult + add * al, al * (1.0 - param[13]));
}
