/* The wide picture's sides (core/wide/kd_wide.c), asked of the renderer itself. Linked with the PC core's own GPU objects (run.sh).
 *
 * Every piece is drawn twice: into one of the game's two picture buffers, whose sides the code under test makes, and into a
 * drawing area 432 columns wide in the lower half of video memory, where the renderer needs no help: that one is the truth.
 * Left side, picture and right side have to be what stands there. Colours and textures are smooth, so that rounding at another
 * place of video memory is a step or two of 32 and never another colour.
 *
 * Then what has no such truth: pieces from edge to edge, the flat screens, the kinds, on and off, REWIND's copy, and that video
 * memory is the same with the wide picture as without it. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "gpu.h"
#include "../../frontend/plugin_lib.h"
#include "kd_wide.h"

/* what the GPU's objects want from the rest of the core; its own thread is never started here */
void SysPrintf(const char *f, ...) { (void)f; }
int pcsxr_sthread_core_count(void) { return 1; }
void *pcsxr_sthread_create(void *f, int id) { (void)f; (void)id; return NULL; }
void sthread_join(void *t) { (void)t; }
void *slock_new(void) { return NULL; } void slock_free(void *l) { (void)l; } void slock_lock(void *l) { (void)l; } void slock_unlock(void *l) { (void)l; }
void *scond_new(void) { return NULL; } void scond_free(void *c) { (void)c; } void scond_signal(void *c) { (void)c; } void scond_wait(void *c, void *l) { (void)c; (void)l; }

long GPUinit(void); void GPUwriteStatus(uint32_t); void GPUwriteDataMem(uint32_t *, int); long GPUopen(unsigned long *, char *, char *);
void GPUrearmedCallbacks(const struct rearmed_cbs *); void GPUvBlank(int, int);
extern struct psx_gpu gpu;

static int ran, failed;
static void check(const char *what, int good) { ran++; if (!good) failed++; printf("%s %s\n", good ? "PASS" : "FAIL", what); fflush(stdout); }

/* ---- the frontend's side ---- */
static unsigned frame_, hcnt_;
static uint16_t shown[512 * 1024];
static int shown_w, shown_h, shown_x, shown_24, mode_w, mode_h, flips;
static void *mem(unsigned int n) { return calloc(1, n); }
static void unmem(void *p, unsigned int n) { (void)n; free(p); }
static void mode(int w, int h, int rw, int rh, int bpp) { (void)rw; (void)rh; (void)bpp; mode_w = w; mode_h = h; }
static int opened(void) { return 0; }
static void closed(void) {}
static void flip(const void *v, int ofs, int b24, int x, int y, int w, int h, int dims)
{
   int i; (void)dims; (void)y;
   flips++; shown_w = w; shown_h = h; shown_x = x; shown_24 = b24;
   if (v) for (i = 0; i < h && i < 512; i++) memcpy(shown + i * 1024, (const uint8_t *)v + ofs + i * 2048, w * 2 > 2048 ? 2048 : w * 2);
   else memset(shown, 0, sizeof(shown));
}

/* ---- what goes to the chip ---- */
static uint32_t rnd_ = 12345;
static int rnd(int a, int b) { rnd_ = rnd_ * 1103515245u + 12345; return a + (int)((rnd_ >> 8) % (uint32_t)(b - a + 1)); }
static uint32_t list[64]; static int n_;
static void put(uint32_t w) { list[n_++] = w; }
static void go(void) { GPUwriteDataMem(list, n_); n_ = 0; }
static uint32_t xy(int x, int y) { return ((uint32_t)y << 16) | ((uint32_t)x & 0xFFFF); }
static void area(int x0, int y0, int x1, int y1, int ox, int oy)
{
   put(0xE3000000 | (uint32_t)y0 << 10 | (uint32_t)x0); put(0xE4000000 | (uint32_t)y1 << 10 | (uint32_t)x1); put(0xE5000000 | ((uint32_t)oy & 0x7FF) << 11 | ((uint32_t)ox & 0x7FF)); go();
}
static int tx(int f) { return f ? 464 : 16; }                              /* where the truth of buffer f begins; 16 columns beside each stay black */
static void to_picture(int f) { area(f * 320, 0, f * 320 + 319, 239, f * 320, 0); }
static void to_truth(int f) { area(tx(f), 256, tx(f) + 431, 495, tx(f) + 56, 256); }
static void fill(int x, int y, int w, int h, uint32_t c) { put(0x02000000 | c); put(xy(x, y)); put(xy(w, h)); go(); }
static void upload(int x, int y, int w, int h, const uint16_t *p)
{
   int i; uint32_t *b = malloc(w * h * 2 + 16); b[0] = 0xA0000000; b[1] = xy(x, y); b[2] = xy(w, h);
   for (i = 0; i < w * h / 2; i++) b[3 + i] = p[i * 2] | (uint32_t)p[i * 2 + 1] << 16;
   GPUwriteDataMem(b, 3 + w * h / 2); free(b);
}
static uint16_t at(int x, int y) { return gpu.vram[y * 1024 + x]; }

/* smooth textures: 15 bits at (640, 0), 8 bits at (896, 0), 4 bits at (960, 0); their palettes on lines 250 and 251 from 640 on */
static int tri(int x, int top) { int p = top * 2; x %= p; if (x < 0) x += p; return x <= top ? x : p - x; }
static void textures(int turn)
{
   static uint16_t a[256 * 256]; int x, y;
   for (y = 0; y < 240; y++) for (x = 0; x < 256; x++) a[y * 256 + x] = tri((x + turn * 90) / 5, 31) | tri((y + turn * 40) / 5, 31) << 5 | tri((x + y) / 9, 31) << 10 | (((x / 40 + y / 40) & 3) == 0 ? 0 : 0x8000);
   upload(640, 0, 256, 240, a);
   for (y = 0; y < 240; y++) for (x = 0; x < 64; x++) a[y * 64 + x] = tri(x * 2 + y + turn * 100, 255) | tri(x * 2 + 1 + y + turn * 100, 255) << 8;
   upload(896, 0, 64, 240, a);
   for (y = 0; y < 240; y++) for (x = 0; x < 64; x++) { int k; uint16_t v = 0; for (k = 0; k < 4; k++) v |= tri((x * 4 + k + y + turn * 9) / 6, 15) << k * 4; a[y * 64 + x] = v; }
   upload(960, 0, 64, 240, a);
   for (x = 0; x < 256; x++) a[x] = (x >> 3) | (31 - (x >> 3)) << 5 | tri(x / 8 + 9 * turn, 31) << 10 | 0x8000;
   upload(640, 250, 256, 1, a);
   for (x = 0; x < 16; x++) a[x] = (x * 2) | (31 - x * 2) << 5 | (x + 8) << 10 | (x & 4 ? 0x8000 : 0);
   upload(640, 251, 16, 1, a);
}
static uint32_t page_of(int kind) { return kind == 0 ? 15 : kind == 1 ? 14 | 1 << 7 : 10 | 2 << 7; }     /* 4, 8, 15 bits */
static uint32_t clut_of(int kind) { return kind == 0 ? 251 << 6 | 40 : 250 << 6 | 40; }

/* ---- holding one against the other ---- */
struct off { int most, more, mask; double mean; int at_x, at_y; };
static uint8_t kept[KD_WIDE_KEPT];
static int step_off(uint16_t a, uint16_t b) { int m = 0, s; for (s = 0; s < 15; s += 5) { int d = abs((a >> s & 31) - (b >> s & 31)); if (d > m) m = d; } return m; }
static struct off against(int f, int from, int to, int limit)
{
   struct off o = { 0 }; int x, y; long sum = 0, n = 0; const uint16_t *k = (const uint16_t *)kept;
   kd_wide_keep(kept); renderer_flush_queues();
   for (y = 0; y < 240; y++) for (x = from; x < to; x++) {
      uint16_t a = x < 0 ? k[((f * 2) * 240 + y) * 56 + x + 56] : x >= 320 ? k[((f * 2 + 1) * 240 + y) * 56 + x - 320] : at(f * 320 + x, y), b = at(tx(f) + 56 + x, 256 + y);
      int d = step_off(a, b);
      if (d > o.most) { o.most = d; o.at_x = x; o.at_y = y; }
      o.more += d > limit; o.mask += (a ^ b) >> 15; sum += d; n++;
   }
   o.mean = (double)sum / n; return o;
}
static void tell(const char *what, struct off o, int most, int more, double mean)
{
   int good = o.most <= most && o.more <= more && o.mean <= mean;
   if (!good) printf("     most %d steps (at %d, %d), beyond the limit %d dots, mean %.3f, mask bits %d\n", o.most, o.at_x, o.at_y, o.more, o.mean, o.mask);
   check(what, good);
}
static void clean(void) { int f; for (f = 0; f < 2; f++) { fill(f * 320, 0, 320, 240, 0); } fill(0, 256, 1008, 256, 0); renderer_flush_queues(); }

/* ---- pieces by chance ---- */
enum { TRI, QUAD, SPRITE, LINE, SHADED_LINE };
static uint32_t color(void) { return (uint32_t)rnd(0, 255) | (uint32_t)rnd(0, 255) << 8 | (uint32_t)rnd(0, 255) << 16; }
static int piece[64], piece_n;
static void make(int what)
{
   int i, semi = rnd(0, 1), tex = rnd(0, 1), raw = rnd(0, 3) == 0, kind = rnd(0, 2), abr = rnd(0, 3), cx = rnd(0, 1) ? rnd(-90, 20) : rnd(300, 410), cy = rnd(-20, 260), r = rnd(4, 150); uint32_t c = color();
   n_ = 0;
   if (what == TRI || what == QUAD) {
      int nv = what == QUAD ? 4 : 3, gour = rnd(0, 1); uint32_t cmd = 0x20 | (what == QUAD) << 3 | gour << 4 | tex << 2 | semi << 1 | (tex && raw), u0 = rnd(0, 120), v0 = rnd(0, 120);
      for (i = 0; i < nv; i++) {
         int dx = i & 1 ? r : -r, dy = i & 2 ? r : -r;
         if (i == 0) put(cmd << 24 | c); else if (gour) put(color());
         put(xy(cx + dx + rnd(-r / 2, r / 2), cy + dy + rnd(-r / 2, r / 2)));
         if (tex) put((u0 + (i & 1 ? 100 : 0)) | (v0 + (i & 2 ? 100 : 0)) << 8 | (i == 0 ? clut_of(kind) << 16 : i == 1 ? (page_of(kind) | abr << 5) << 16 : 0));
      }
      if (!tex) { memmove(list + 1, list, n_ * 4); n_++; list[0] = 0xE1000200 | abr << 5; }
   } else if (what == SPRITE) {
      int size = rnd(0, 3); uint32_t cmd = 0x60 | size << 3 | tex << 2 | semi << 1 | (tex && raw);
      put(0xE1000200 | page_of(kind) | abr << 5); put(cmd << 24 | c); put(xy(rnd(0, 1) ? rnd(-70, 30) : rnd(290, 390), rnd(-20, 250)));
      if (tex) put((uint32_t)rnd(0, 60) | rnd(0, 60) << 8 | clut_of(kind) << 16);
      if (!size) put(xy(rnd(1, 180), rnd(1, 150)));
   } else {
      int gour = what == SHADED_LINE, many = rnd(0, 1),                       /* a shaded one's colours start anew where it comes into sight: the renderer's own way */
           k = many ? rnd(2, 5) : 2; uint32_t cmd = 0x40 | gour << 4 | many << 3 | semi << 1;
      put(0xE1000200 | abr << 5);
      for (i = 0; i < k; i++) { if (i == 0) put(cmd << 24 | c); else if (gour) put(color()); put(xy(cx + rnd(-r, r), cy + rnd(-r, r))); }
      if (many) put(0x55555555);
   }
   piece_n = n_; memcpy(piece, list, n_ * 4); n_ = 0;
}
static void again(void) { memcpy(list, piece, piece_n * 4); n_ = piece_n; go(); }
static void both(int f) { to_picture(f); again(); to_truth(f); again(); }

static void chance(const char *what, int kind, int rounds, int pieces, int most, double mean, uint32_t window, uint32_t maskbits)
{
   int k, i; struct off worst = { 0 }; double sum = 0; int lit = 0; char t[200];
   for (k = 0; k < rounds; k++) {
      int f = k & 1; struct off a, b;
      clean(); textures(k % 3); put(0xE2000000 | window); put(0xE6000000); go();
      put(0xE6000000 | maskbits); go();
      for (i = 0; i < pieces; i++) { make(kind); both(f); }
      put(0xE6000000); put(0xE2000000); go();
      a = against(f, -56, 0, most); b = against(f, 320, 376, most);
      if (a.most > worst.most) worst = a; if (b.most > worst.most) worst = b;
      if (a.more + b.more > worst.more) worst.more = a.more + b.more;
      if (maskbits && a.mask + b.mask > worst.mask) worst.mask = a.mask + b.mask;
      sum += a.mean + b.mean;
      for (i = 0; i < 240; i++) lit += at(tx(f) + 20, 256 + i) % 32768 != 0 || at(tx(f) + 400, 256 + i) % 32768 != 0;
      { struct off m = against(f, 0, 320, 31); if (m.mean > 1) { worst.most = 99; } }        /* the truth is the same picture at all */
   }
   worst.mean = sum / (2 * rounds);
   sprintf(t, "%s: %d pieces by chance, both sides as in one wide picture (something in %d rows)", what, rounds * pieces, lit);
   tell(t, worst, most, 0, mean); if (!lit) check("   ...and something was drawn there", 0);
}

/* the picture-before pieces of a fight's opening, as the game sends them: buffer `of` turned and laid half see-through over buffer f */
static void before(int f, int of, int ax, int ay, int dx, int dy, int ex, int ey, uint32_t c)
{
   /* corners: (ax, ay) the upper left; (dx, dy) to the picture's middle column 160, (ex, ey) down the left side; the right half goes on by 159 columns */
   int side, b[4][2], px, i, j; uint32_t page;
   int rx = dx - dx / 160, ry = dy;                                         /* close to 159 columns; the test's numbers make it exact */
   for (side = 0; side < 2; side++) {
      int x0 = ax + side * dx, y0 = ay + side * dy, wx = side ? rx : dx, wy = side ? ry : dy; uint32_t u0 = side ? 32 : 0, u1 = side ? 191 : 160;
      b[0][0] = x0; b[0][1] = y0; b[1][0] = x0 + wx; b[1][1] = y0 + wy; b[2][0] = x0 + ex; b[2][1] = y0 + ey; b[3][0] = x0 + wx + ex; b[3][1] = y0 + wy + ey;
      page = of * 5 + side * 2;
      to_picture(f); put(0x2E000000 | c); for (i = 0; i < 4; i++) { put(xy(b[i][0], b[i][1])); put((i & 1 ? u1 : u0) | (i & 2 ? 239 : 0) << 8 | (i == 1 ? (page | 2 << 7) << 16 : 0)); } go();
      /* the truth: the same piece from the wide one, and the one beyond the edge, 64 columns to the left (two fifths), 106 to the right (two thirds) */
      to_truth(f);
      for (j = 0; j < 2; j++) {
         int q[4][2], ua, ub;
         memcpy(q, b, sizeof(q));
         if (j == 0) { px = tx(of) + 56 + (side ? 160 : 0); ua = 0; ub = side ? 159 : 160; }
         else if (!side) { for (i = 0; i < 4; i += 2) { q[i + 1][0] = b[i][0]; q[i + 1][1] = b[i][1]; q[i][0] = b[i][0] - wx * 2 / 5; q[i][1] = b[i][1] - wy * 2 / 5; } px = tx(of) + 56 - 64; ua = 0; ub = 64; }
         else { for (i = 0; i < 4; i += 2) { q[i][0] = b[i + 1][0]; q[i][1] = b[i + 1][1]; q[i + 1][0] = b[i + 1][0] + wx * 2 / 3; q[i + 1][1] = b[i + 1][1] + wy * 2 / 3; } px = tx(of) + 56 + 319; ua = 0; ub = 106; }
         page = px / 64 | 1 << 4; ua += px % 64; ub += px % 64;
         put(0x2E000000 | c); for (i = 0; i < 4; i++) { put(xy(q[i][0], q[i][1])); put((i & 1 ? ub : ua) | (i & 2 ? 239 : 0) << 8 | (i == 1 ? (page | 2 << 7) << 16 : 0)); } go();
      }
   }
}

static uint32_t sum_vram(void) { uint32_t h = 2166136261u; int i; renderer_flush_queues(); for (i = 0; i < 1024 * 512; i++) h = (h ^ gpu.vram[i]) * 16777619u; return h; }
static void show(int f) { int i; GPUwriteStatus(0x05000000 | (uint32_t)f * 320); for (i = 0; i < 3; i++) { frame_++; GPUvBlank(1, 0); GPUvBlank(0, 0); } }
static int dark(const uint16_t *p, int w, int h, int line) { int x, y; for (y = 0; y < h; y++) for (x = 0; x < w; x++) if (p[y * line + x] & 0x7FFF) return 0; return 1; }
static const uint16_t *strip(int f, int side) { kd_wide_keep(kept); return (const uint16_t *)kept + (f * 2 + side) * 240 * 56; }

int main(void)
{
   static struct rearmed_cbs cbs; static uint16_t a[65536]; int i, x, y, k, f; uint32_t h0, h1;
   memset(&cbs, 0, sizeof(cbs)); cbs.pl_vout_open = opened; cbs.pl_vout_close = closed; cbs.pl_vout_set_mode = mode; cbs.pl_vout_flip = flip; cbs.mmap = mem; cbs.munmap = unmem;
   cbs.gpu_frame_count = &frame_; cbs.gpu_hcnt = &hcnt_; cbs.dithering = 1;
   kd_wide_set(KD_WIDE_FIGHT, 428); check("before the chip is there, nothing happens", kd_wide_columns(&gpu) == 0);
   GPUrearmedCallbacks(&cbs); GPUinit(); GPUrearmedCallbacks(&cbs); GPUopen(NULL, NULL, NULL);
   GPUwriteStatus(0x00000000); GPUwriteStatus(0x08000001); GPUwriteStatus(0x06C60260); GPUwriteStatus(0x07040010); GPUwriteStatus(0x03000000);      /* 320 x 240, 15 bits, on */

   show(0); check("and what was asked for then isn't kept: 320 columns", shown_w == 320 && mode_w == 320);
   memset(kept, 0x55, sizeof(kept)); kd_wide_back(kept); kd_wide_clear(); kd_wide_keep(kept); check("never on yet: REWIND's copy is black, and nothing breaks", dark((uint16_t *)kept, 224, 240, 56));
   gpu.async = (void *)&gpu; kd_wide_set(KD_WIDE_FIGHT, 428); gpu.async = NULL; show(0); check("not with the renderer on a thread of its own", shown_w == 320 && mode_w == 320);

   /* off: an ordinary picture */
   kd_wide_set(KD_WIDE_OFF, 428); fill(0, 0, 320, 240, 0x40); show(0);
   check("off: 320 columns are shown", shown_w == 320 && shown_h == 240 && mode_w == 320);
   kd_wide_set(KD_WIDE_FIGHT, 320); show(0); check("no room beside the picture: 320 columns", shown_w == 320 && mode_w == 320);

   /* on: its shape, and a fill over the whole width */
   kd_wide_set(KD_WIDE_FIGHT, 428); show(0); check("on: 428 columns are shown, and the same mode is set", shown_w == 428 && shown_h == 240 && mode_w == 428 && shown_x == 0);
   check("the picture stands in the middle, black beside it", at(0, 0) && shown[54] == at(0, 0) && shown[53] == 0 && shown[54 + 319] == at(319, 0) && shown[54 + 320] == 0);
   fill(0, 0, 320, 240, 0x80); show(0); check("a fill of the whole width reaches the sides", (shown[0] & 31) == 16 && (shown[427] & 31) == 16 && (shown[239 * 1024] & 31) == 16);
   fill(0, 0, 160, 240, 0xF8); show(0); check("a fill of half the width doesn't", (shown[0] & 31) == 16 && (shown[54] & 31) == 31);
   fill(320, 20, 320, 50, 0xF8); kd_wide_keep(kept); check("a fill of some rows, in the other buffer: those rows", (strip(1, 0)[19 * 56] & 31) == 0 && (strip(1, 0)[20 * 56] & 31) == 31 && (strip(1, 1)[69 * 56 + 55] & 31) == 31 && (strip(1, 1)[70 * 56] & 31) == 0 && (strip(0, 1)[30 * 56] & 31) == 16);
   kd_wide_set(KD_WIDE_FIGHT, 361); show(0); check("361 columns are made 360", shown_w == 360 && mode_w == 360 && (shown[20] & 31) == 31 && (shown[19] & 31) == 16);
   kd_wide_set(KD_WIDE_FIGHT, 900); show(0); check("more than the sides have: 432", shown_w == 432);
   kd_wide_set(KD_WIDE_FIGHT, 428);

   /* by chance */
   chance("triangles", TRI, 24, 30, 4, .25, 0, 0); chance("quads", QUAD, 24, 30, 4, .25, 0, 0); chance("sprites and rectangles", SPRITE, 24, 30, 1, .02, 0, 0); chance("lines", LINE, 24, 40, 1, .02, 0, 0);
   chance("quads through a texture window", QUAD, 8, 20, 8, .35, 0x3 | 0x2 << 5 | 1 << 10, 0);
   chance("rectangles that set the mask bit and go round it", SPRITE, 8, 30, 1, .02, 0, 3); chance("quads that set the mask bit and go round it", QUAD, 8, 20, 31, .4, 0, 3);

   /* a texture changed between two pieces: the sides get the new one, and the picture after them too */
   clean(); textures(0);
   for (k = 0, i = 0; k < 6; k++) { struct off o; textures(k % 3); make(QUAD); while (!(piece[0] >> 24 & 4) || (piece[0] >> 24 & 0xE0) != 0x20) make(QUAD); both(k & 1); o = against(k & 1, -56, 376, 4); i += o.more; }
   check("textures that change while the sides are drawn", i == 0);

   /* windows: a drawing area of their own never reaches the sides */
   clean(); area(8, 167, 84, 226, 0, 0); put(0x60FFFFFF); put(xy(-100, 0)); put(xy(600, 240)); go(); check("a window's drawing area keeps out of the sides", dark(strip(0, 0), 112, 240, 56) && (at(10, 170) & 31) == 31);
   area(0, 0, 319, 255, 0, 0); put(0x60FFFFFF); put(xy(-100, 0)); put(xy(600, 240)); go(); check("nor does one that isn't a whole picture", dark(strip(0, 0), 112, 240, 56));
   {  static const int W[][4] = { { 0, 0, 159, 239 }, { 160, 0, 319, 239 }, { 0, 10, 319, 239 }, { 0, 0, 319, 229 }, { 0, 0, 639, 239 }, { 320, 0, 600, 239 }, { 16, 0, 335, 239 } };
      for (k = 0, i = 0; i < 7; i++) { area(W[i][0], W[i][1], W[i][2], W[i][3], 0, 0); put(0x60FFFFFF); put(xy(-100, 0)); put(xy(900, 240)); go(); put(0x28FFFFFF); put(xy(-90, -10)); put(xy(800, 0)); put(xy(-90, 200)); put(xy(800, 230)); go(); k += !dark(strip(0, 0), 224, 240, 56); }
      check("   ...by any of its four edges", k == 0); clean(); }

   /* from edge to edge */
   for (f = 0; f < 2; f++) for (k = 0; k < 2; k++) {
      int l = k ? 320 : 0, r = k ? 0 : 320; static const uint32_t C[4] = { 0x602010, 0x104080, 0x0810F0, 0xE06020 }; char t[120]; struct off o;
      clean(); to_picture(f); put(0x38000000 | C[0]); put(xy(l, 0)); put(C[1]); put(xy(r, 0)); put(C[2]); put(xy(l, 150)); put(C[3]); put(xy(r, 150)); go();
      to_truth(f); put(0x38000000 | C[0]); put(xy(l, 0)); put(C[1]); put(xy(r, 0)); put(C[2]); put(xy(l, 150)); put(C[3]); put(xy(r, 150)); go();
      for (i = 0; i < 2; i++) { int e = i ? r : l, out = e ? 376 : -56; put(0x38000000 | C[i]); put(xy(e, 0)); put(C[i]); put(xy(out, 0)); put(C[i + 2]); put(xy(e, 150)); put(C[i + 2]); put(xy(out, 150)); go(); }
      o = against(f, -56, 376, 1); sprintf(t, "a shaded background goes on in its edges' colours (buffer %d%s)", f, k ? ", sent from right to left" : ""); tell(t, o, 1, 0, .6);
   }
   for (k = 0; k < 4; k++) {
      struct off o; char t[120]; clean(); textures(0); for (i = 0; i < 20; i++) { make(QUAD); both(0); }
      to_picture(0); put(0xE1000000 | k << 5); put(0x62404040); put(xy(0, 0)); put(xy(320, 240)); go(); to_truth(0); put(0xE1000000 | k << 5); put(0x62404040); put(xy(-56, 0)); put(xy(432, 240)); go();
      o = against(0, -56, 376, 4); sprintf(t, "a fade over the whole picture, blending %d", k); tell(t, o, 4, 0, .25);
   }
   { struct off o; clean(); textures(0); to_picture(0); put(0x2E808080); put(xy(0, 0)); put(32 | 16 << 8 | clut_of(1) << 16); put(xy(320, 0)); put(46 | 16 << 8 | (page_of(1) | 1 << 5) << 16); put(xy(0, 240)); put(32 | 30 << 8); put(xy(320, 240)); put(46 | 30 << 8); go();
     to_truth(0); for (k = 0; k < 3; k++) { int x0 = k == 0 ? -56 : k == 1 ? 0 : 320, x1 = k == 0 ? 0 : k == 1 ? 320 : 376, u0 = k == 2 ? 45 : 32, u1 = k == 0 ? 32 : k == 1 ? 46 : 45;
        put(0x2E808080); put(xy(x0, 0)); put(u0 | 16 << 8 | clut_of(1) << 16); put(xy(x1, 0)); put(u1 | 16 << 8 | (page_of(1) | 1 << 5) << 16); put(xy(x0, 240)); put(u0 | 30 << 8); put(xy(x1, 240)); put(u1 | 30 << 8); go(); }
     o = against(0, -56, 376, 2); tell("a flash stretched over the whole picture goes on in the columns at its edges", o, 2, 0, .2);
     {  static const int U[][2] = { { 32, 46 }, { 46, 32 }, { 64, 78 }, { 0, 200 }, { 200, 0 }, { 0, 255 }, { 255, 0 }, { 7, 7 } };      /* each column of this texture has a colour of its own */
        for (y = 0; y < 240; y++) for (x = 0; x < 128; x++) a[y * 128 + x] = (x * 2) | (x * 2 + 1) << 8;
        upload(896, 0, 128, 240, a); for (x = 0; x < 256; x++) a[x] = (x & 31) | (x >> 5) << 5 | 0x8000; upload(640, 250, 256, 1, a);
        for (k = 0, f = 0; f < 32; f++) { const int *u = U[f / 4]; int l = f & 2 ? 320 : 0, r = 320 - l, g = (f & 1) * 320; fill(0, 0, 640, 240, 0); to_picture(f & 1);
           put(0x2D808080); put(xy(l, 0)); put(u[0] | 16 << 8 | clut_of(1) << 16); put(xy(r, 0)); put(u[1] | 16 << 8 | page_of(1) << 16); put(xy(l, 240)); put(u[0] | 30 << 8); put(xy(r, 240)); put(u[1] | 30 << 8); go(); renderer_flush_queues();
           for (i = 0; i < 2; i++) { const uint16_t *s = strip(f & 1, i); for (y = 0; y < 240; y++) for (x = 0; x < 56; x++) { int z = s[y * 56 + x] != at(g + (i ? 319 : 0), y); if (z && !k) printf("     columns %d to %d%s, side %d, row %d: %04x for %04x\n", u[0], u[1], l ? ", from right to left" : "", i, y, s[y * 56 + x], at(g + (i ? 319 : 0), y)); k += z; } }
           k += !(at(g + 160, 120) & 0x7FFF); }
        check("   ...the very ones that the picture shows there, whatever their width", k == 0); } }

   /* a fight's opening: the picture before, turned and enlarged over the new one */
   {  static const int T[][6] = { { -60, -115, 234, 27, -45, 390 }, { 5, -30, 165, 15, -28, 237 }, { -15, -57, 180, 21, -33, 285 }, { -27, -70, 195, 21, -36, 309 }, { 0, 0, 165, 0, 0, 240 } };
      for (k = 0; k < (int)(sizeof(T) / sizeof(T[0])); k++) for (f = 0; f < 2; f++) {
         struct off o; char t[120]; int dx = T[k][2], dy = T[k][3]; if (dx % 15) dx -= dx % 15; if (dy % 15) dy -= dy % 15;
         clean(); textures(0); rnd_ = 99 + k; for (i = 0; i < 30; i++) { make(i & 1 ? QUAD : TRI); both(!f); both(f); }
         before(f, !f, T[k][0], T[k][1], dx, dy, T[k][4], T[k][5], 0xB0B0B0);
         for (i = 0; i < 2; i++) { o = against(f, i ? 320 : -56, i ? 376 : 0, 9); sprintf(t, "the picture before over the new one, way %d into buffer %d: its %s side comes along", k, f, i ? "right" : "left"); tell(t, o, 31, 250, .6); }
      }
   }

   {  static const int T[][6] = { { 5, -30, 165, 15, -28, 237 }, { -23, -40, 180, 15, 28, 237 }, { 30, 0, 135, 0, 0, 240 } }; int most = 0;
      for (k = 0; k < 3; k++) for (f = 0; f < 2; f++) { struct off o; clean(); fill((!f) * 320, 0, 320, 240, 0xF8F8F8); fill(tx(!f), 256, 432, 240, 0xF8F8F8); before(f, !f, T[k][0], T[k][1], T[k][2], T[k][3], T[k][4], T[k][5], 0x808080);
         for (i = 0; i < 2; i++) { o = against(f, i ? 320 : -56, i ? 376 : 0, 9); if (o.more > most) most = o.more; } }
      if (getenv("WIDE_SAY") || most > 40) printf("     %d dots at the most\n", most);
      check("a white one: no line of dots is left out where its own edge was", most <= 40); }

   /* the flat screens */
   clean(); for (y = 0; y < 240; y++) for (x = 0; x < 64; x++) a[y * 64 + x] = (x * 2 + 64 + y / 4) % 256 | ((x * 2 + 65 + y / 4) % 256) << 8;
   for (i = 0; i < 256; i++) a[240 * 64 + i] = (i >> 3) | (i >> 3) << 5 | (i >> 4) << 10 | 0x8000;
   upload(640, 250, 256, 1, a + 240 * 64);
   {  static const struct { int page, x, w, side; double far; const char *name; } A[] = { { 13, 160, 160, 1, 0, "the title's right half" }, { 18, 0, 128, 0, .3, "the disc screen's left piece" }, { 20, 256, 64, 1, .3, "the disc screen's right piece" } };
      for (k = 0; k < 3; k++) for (f = 0; f < 2; f++) for (i = 0; i < 2; i++) {
         int px = (A[k].page & 15) * 64, py = A[k].page >> 4 ? 256 : 0, worst = 0; double sum = 0, want = 0; const uint16_t *s; char t[160];
         kd_wide_set(KD_WIDE_TITLE, 428); fill(0, 0, 640, 240, 0); upload(px, py, 64, 240, a); upload(px + 64 > 960 ? 960 : px + 64, py, 64, 240, a);
         to_picture(f); put(0xE1000080 | A[k].page); put(0x64000000 | (i ? 0x404040 : 0x808080)); put(xy(A[k].x, 0)); put(250 << 22 | 40 << 16); put(xy(A[k].w, 240)); go(); renderer_flush_queues();
         s = strip(f, A[k].side);
         for (y = 0; y < 240; y++) for (x = 0; x < 53; x++) { double q = x / 53., light = 1 - (q * q * (3 - 2 * q)) * (1 - A[k].far), v = (at(f * 320 + (A[k].side ? 319 - x : x), y) & 31) * light; int got = s[y * 56 + (A[k].side ? x : 55 - x)] & 31; if (abs(got - (int)(v + .5)) > worst) worst = abs(got - (int)(v + .5)); sum += got; want += v; }
         sprintf(t, "%s goes on beside itself, mirrored and darker (buffer %d, %s)", A[k].name, f, i ? "half faded" : "full"); if (worst > 1 || sum < want * .985 || sum > want * 1.015 || want < 1000) printf("     most %d steps, light %.0f for %.0f\n", worst, sum, want);
         check(t, worst <= 1 && sum > want * .985 && sum < want * 1.015 && want > 1000);
         check("   ...on that side alone", dark(strip(f, !A[k].side), 56, 240, 56) && dark(strip(!f, 0), 112, 240, 56));
         put(0x64000000 | 0xFFFFFF); put(xy(100, 100)); put(250 << 22 | 40 << 16); put(xy(200, 16)); go(); s = strip(f, A[k].side); for (y = 100, x = 0; x < 56; x++) worst += abs((s[y * 56 + x] & 31) - (s[(y - 4) * 56 + x] & 31)) > 3;
         check("   ...and words over it stay out of it", worst <= 1);
      }
   }
   kd_wide_set(KD_WIDE_TITLE, 428); clean(); textures(0); to_picture(0); for (i = 0; i < 60; i++) { make(i % 4); if ((piece[0] >> 24 & 0xE0) == 0xE0 && (piece[1] >> 24 & 0xE0) == 0x60 && !(piece[1] >> 24 & 4)) continue; again(); }
   check("a flat screen's other pieces stay in the picture", dark(strip(0, 0), 112, 240, 56));
   put(0xE1000020); put(0x62404040); put(xy(0, 0)); put(xy(320, 240)); go(); check("its fade covers the sides too", (strip(0, 0)[0] & 31) == 8 && (strip(0, 1)[239 * 56 + 55] & 31) == 8);
   kd_wide_set(KD_WIDE_BLACK, 428); to_picture(1); put(0x60FFFFFF); put(xy(-60, 0)); put(xy(500, 240)); go(); fill(0, 0, 640, 240, 0x8080);
   for (i = 0; i < 40; i++) { make(i % 4); again(); }
   check("the kind with black sides: nothing gets there", dark(strip(0, 0), 224, 240, 56)); show(1); check("   ...and the picture is there, 428 wide", shown_w == 428 && shown[54 + 30] == at(350, 0) && at(350, 0) && !shown[20]);

   /* the same video memory with and without */
   for (k = 0; k < 2; k++) {
      kd_wide_set(k ? KD_WIDE_FIGHT : KD_WIDE_OFF, 428); rnd_ = 4711; fill(0, 0, 640, 240, 0); fill(0, 256, 1008, 256, 0);
      for (i = 0; i < 900; i++) { if (i % 90 == 0) textures(i / 90 % 3); if (i % 40 == 0) to_picture(i / 40 & 1); if (i % 130 == 129) area(rnd(0, 200), rnd(0, 100), rnd(210, 639), rnd(110, 239), rnd(-20, 300), rnd(-20, 20)); if (i % 50 == 7) { put(0x80000000); put(xy(rnd(0, 300), rnd(0, 100))); put(xy(rnd(300, 600), rnd(0, 100))); put(xy(rnd(1, 90), rnd(1, 90))); go(); } make(rnd(0, 4)); again(); }
      if (k) h1 = sum_vram(); else h0 = sum_vram();
   }
   check("900 pieces by chance leave the same video memory with the wide picture as without", h0 == h1);

   /* kinds, REWIND's copy, a clear, other modes */
   kd_wide_set(KD_WIDE_FIGHT, 428); fill(0, 0, 640, 240, 0x80); kd_wide_keep(kept); { static uint8_t mine[KD_WIDE_KEPT]; memcpy(mine, kept, sizeof(mine)); fill(0, 0, 640, 240, 0); check("a fill takes the sides' old colour away", dark(strip(0, 0), 224, 240, 56)); kd_wide_back(mine); check("REWIND's copy puts it back", !memcmp(mine, (kd_wide_keep(kept), kept), sizeof(mine)) && (mine[0] & 31) == 16); show(0); check("   ...and it's shown", (shown[0] & 31) == 16 && at(0, 0) == 0);
      fill(0, 0, 640, 240, 0); show(0); for (i = 0; i < 2; i++) { frame_++; GPUvBlank(1, 0); GPUvBlank(0, 0); } k = flips; kd_wide_back(mine); for (i = 0; i < 2; i++) { frame_++; GPUvBlank(1, 0); GPUvBlank(0, 0); } check("   ...though the game draws nothing meanwhile", flips > k && (shown[0] & 31) == 16); }
   kd_wide_clear(); show(0); check("a state that's loaded starts with black sides", dark(strip(0, 0), 224, 240, 56) && !(shown[0] & 31));
   fill(0, 0, 640, 240, 0x80); kd_wide_set(KD_WIDE_TITLE, 428); check("so does another kind of screen", dark(strip(0, 0), 224, 240, 56));
   kd_wide_set(KD_WIDE_FIGHT, 428); fill(0, 0, 640, 240, 0x80); kd_wide_set(KD_WIDE_FIGHT, 360); check("another width keeps them", (strip(0, 0)[0] & 31) == 16); kd_wide_set(KD_WIDE_FIGHT, 428);
   GPUwriteStatus(0x08000011); show(0); check("24 bits (a movie): the picture is the game's own, 320 wide", shown_w == 320 && shown_24 && mode_w == 320);
   GPUwriteStatus(0x08000001); show(0); check("   ...and wide again after it", shown_w == 428 && !shown_24 && mode_w == 428);
   GPUwriteStatus(0x08000000); show(0); check("256 columns: the game's own", shown_w == 256 && mode_w == 256);
   GPUwriteStatus(0x08000003); show(0); check("640 columns: the game's own", shown_w == 640 && mode_w == 640);
   GPUwriteStatus(0x08000001); GPUwriteStatus(0x07030010 + 0x2000); show(0); check("fewer rows than 240 on screen: still the same shape, nothing broken", shown_w == 428 || shown_w == 320); GPUwriteStatus(0x07040010);
   GPUwriteStatus(0x05000000 | 100); for (i = 0; i < 2; i++) { frame_++; GPUvBlank(1, 0); GPUvBlank(0, 0); } check("a picture shown from elsewhere in video memory: black beside it", shown_w == 428 && !(shown[0] & 0x7FFF) && !(shown[427] & 0x7FFF));
   GPUwriteStatus(0x03000001); show(0); GPUwriteStatus(0x03000000); show(0); check("the display off and on again", shown_w == 428 && shown[54] == at(0, 0));
   /* the title after a 4:3 picture: 4:3 itself until there is something to see */
   kd_wide_set(KD_WIDE_OFF, 428); fill(0, 0, 640, 240, 0); put(0xE6000001); go(); for (f = 0; f < 2; f++) { to_picture(f); put(0x60000000); put(xy(0, 0)); put(xy(320, 240)); go(); } put(0xE6000000); go(); renderer_flush_queues();
   kd_wide_set(KD_WIDE_TITLE, 428); show(0); check("the title while both buffers are black (their mask bits set): still 320 columns", at(5, 5) == 0x8000 && shown_w == 320 && mode_w == 320);
   for (i = 0; i < 3; i++) { kd_wide_set(KD_WIDE_TITLE, 428); show(i & 1); } check("   ...for as long as they are", shown_w == 320 && mode_w == 320);
   kd_wide_keep(kept); fill(624, 239, 16, 1, 0x08); show(0); check("   ...told before a frame, not in the middle of one", shown_w == 320);
   kd_wide_set(KD_WIDE_TITLE, 428); show(0); check("   ...and wide with the first dot to see, in the buffer that isn't shown as well", shown_w == 428 && mode_w == 428);
   fill(0, 0, 640, 240, 0); kd_wide_set(KD_WIDE_TITLE, 428); show(0); check("   ...and it stays so when all is black again", shown_w == 428);
   kd_wide_set(KD_WIDE_BLACK, 428); show(0); i = shown_w; kd_wide_set(KD_WIDE_TITLE, 428); show(0); check("from one wide screen to the next nothing waits", i == 428 && shown_w == 428);
   kd_wide_set(KD_WIDE_OFF, 428); kd_wide_set(KD_WIDE_TITLE, 428); kd_wide_set(KD_WIDE_FIGHT, 428); show(0); i = shown_w; kd_wide_set(KD_WIDE_OFF, 428); kd_wide_set(KD_WIDE_BLACK, 428); show(0); check("nor do the other kinds, after a 4:3 picture or a title that waited", i == 428 && shown_w == 428);
   kd_wide_set(KD_WIDE_OFF, 428); kd_wide_set(KD_WIDE_TITLE, 428); kd_wide_set(KD_WIDE_OFF, 428); fill(0, 0, 320, 240, 0x80); kd_wide_set(KD_WIDE_OFF, 428); show(0); check("a title that waited and went leaves nothing behind", shown_w == 320 && mode_w == 320);
   kd_wide_set(KD_WIDE_FIGHT, 428);
   kd_wide_set(KD_WIDE_OFF, 428); show(0); check("off again: 320 columns, the picture at its left edge", shown_w == 320 && mode_w == 320 && shown[0] == at(0, 0)); kd_wide_keep(kept); check("off, REWIND's copy is black", dark((uint16_t *)kept, 224, 240, 56));
   printf("%d of %d\n", ran - failed, ran); return failed != 0;
}
