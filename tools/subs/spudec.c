/* spudec BASE OUT.wav   BASE.l and BASE.r, the sound chip's ADPCM (films.js takes them out of a story scene), as a stereo WAV at 44,100 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define RATE 44100

/* one side: blocks of 16 bytes, 28 samples each */
static int16_t *side(const char *base, const char *ext, long *n) {
  static const int F[5][2] = {{0, 0}, {60, 0}, {115, -52}, {98, -55}, {122, -60}};
  char name[600];
  snprintf(name, sizeof name, "%s.%s", base, ext);
  FILE *f = fopen(name, "rb");
  if (!f) { perror(name); exit(1); }
  fseek(f, 0, SEEK_END);
  long size = ftell(f), blocks = size / 16;
  rewind(f);
  uint8_t *b = malloc(size + 1);
  if (fread(b, 1, size, f) != (size_t)size) { perror(name); exit(1); }
  fclose(f);
  int16_t *o = malloc(blocks * 28 * 2 + 2);
  int s1 = 0, s2 = 0;
  for (long i = 0; i < blocks; i++) {
    const uint8_t *p = b + i * 16;
    int shift = p[0] & 15, filter = p[0] >> 4;
    if (shift > 12) shift = 9;
    if (filter > 4) filter = 0;
    for (int j = 0; j < 28; j++) {
      int v = (int16_t)(((p[2 + j / 2] >> (j & 1 ? 4 : 0)) & 15) << 12) >> shift;
      v += (s1 * F[filter][0] + s2 * F[filter][1] + 32) >> 6;
      v = v > 32767 ? 32767 : v < -32768 ? -32768 : v;
      s2 = s1;
      s1 = v;
      o[i * 28 + j] = v;
    }
  }
  free(b);
  *n = blocks * 28;
  return o;
}

static void put(FILE *f, uint32_t v, int bytes) { for (int i = 0; i < bytes; i++) fputc(v >> 8 * i & 255, f); }

int main(int c, char **v) {
  if (c != 3) { puts("spudec BASE OUT.wav"); return 2; }
  long nl, nr;
  int16_t *l = side(v[1], "l", &nl), *r = side(v[1], "r", &nr);
  long n = nl < nr ? nl : nr;
  FILE *f = fopen(v[2], "wb");
  if (!f) { perror(v[2]); return 1; }
  fputs("RIFF", f); put(f, 36 + n * 4, 4); fputs("WAVEfmt ", f); put(f, 16, 4); put(f, 1, 2); put(f, 2, 2);
  put(f, RATE, 4); put(f, RATE * 4, 4); put(f, 4, 2); put(f, 16, 2); fputs("data", f); put(f, n * 4, 4);
  for (long i = 0; i < n; i++) { put(f, (uint16_t)l[i], 2); put(f, (uint16_t)r[i], 2); }
  if (fclose(f)) { perror(v[2]); return 1; }
  printf("%s: %.1f s\n", v[2], (double)n / RATE);
  return 0;
}
