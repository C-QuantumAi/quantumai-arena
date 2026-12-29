// The number-crunching of palette8.py: nearest colour, weighted k-means, light error diffusion.
#include <stdlib.h>
#include <string.h>
#include <math.h>

static int near2(const float *v, const float *P, int n, int d, float *d1, float *d2) {
	int b = 0; float a = 1e30f, s2 = 1e30f;
	for (int j = 0; j < n; j++) {
		float s = 0; for (int c = 0; c < d; c++) { float z = v[c] - P[j * d + c]; s += z * z; }
		if (s < a) { s2 = a; a = s; b = j; } else if (s < s2) s2 = s;
	}
	*d1 = a; *d2 = s2; return b;
}

// nearest palette entry for each of n colours
void nearest(const float *x, int n, const float *P, int k, int d, int *out) {
	float a, b; for (int i = 0; i < n; i++) out[i] = near2(x + (size_t)i * d, P, k, d, &a, &b);
}

// c: k starting colours in, the final ones out. After the plain rounds, `moves` times the entry that is missed least
// goes to the colour that is served worst: that is how a small purple stone gets its own purple.
void kmeans(const float *x, const float *w, int n, float *c, int k, int d, int rounds, int moves) {
	double *s = malloc(sizeof(double) * k * d), *m = malloc(sizeof(double) * k), *loss = malloc(sizeof(double) * k);
	for (int r = 0; r < rounds + moves; r++) {
		memset(s, 0, sizeof(double) * k * d); memset(m, 0, sizeof(double) * k); memset(loss, 0, sizeof(double) * k);
		int worst = -1; double wv = 0;
		for (int i = 0; i < n; i++) {
			const float *v = x + (size_t)i * d; float a, b; int j = near2(v, c, k, d, &a, &b);
			m[j] += w[i]; for (int q = 0; q < d; q++) s[j * d + q] += (double)w[i] * v[q];
			loss[j] += (double)w[i] * (b - a); double e = (double)a * a * sqrt(w[i]); if (e > wv) { wv = e; worst = i; }
		}
		for (int j = 0; j < k; j++) if (m[j] > 0) for (int q = 0; q < d; q++) c[j * d + q] = (float)(s[j * d + q] / m[j]);
		if (r >= rounds - 3 && r < rounds + moves - 3 && worst >= 0) {
			int v = 0; for (int j = 1; j < k; j++) if (loss[j] < loss[v]) v = j;
			memcpy(c + v * d, x + (size_t)worst * d, sizeof(float) * d);
		}
	}
	free(s); free(m); free(loss);
}

// error diffusion (Floyd-Steinberg, snaking) inside the mask only; part: how much of the error is passed on
void diffuse(const float *L, const unsigned char *m, int h, int w, const float *P, int n, float part, float cap, unsigned char *out) {
	float *e = calloc((size_t)(w + 2) * 6, 4), t1, t2;
	for (int y = 0; y < h; y++) {
		float *a = e + (y & 1) * (w + 2) * 3, *b = e + (1 - (y & 1)) * (w + 2) * 3; memset(b, 0, sizeof(float) * (w + 2) * 3);
		int d = (y & 1) ? -1 : 1;
		for (int t = 0; t < w; t++) {
			int x = d > 0 ? t : w - 1 - t; size_t q = (size_t)y * w + x; if (!m[q]) continue;
			float v[3]; for (int c = 0; c < 3; c++) v[c] = L[q * 3 + c] + a[(x + 1) * 3 + c];
			int j = near2(v, P, n, 3, &t1, &t2); out[q] = (unsigned char)j;
			for (int c = 0; c < 3; c++) {
				float r = (v[c] - P[j * 3 + c]) * part; r = r > cap ? cap : r < -cap ? -cap : r;
				a[(x + 1 + d) * 3 + c] += r * 7 / 16; b[(x + 1 - d) * 3 + c] += r * 3 / 16; b[(x + 1) * 3 + c] += r * 5 / 16; b[(x + 1 + d) * 3 + c] += r / 16;
			}
		}
	}
	free(e);
}
