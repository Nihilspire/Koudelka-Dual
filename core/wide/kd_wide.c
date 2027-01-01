/*
 * Koudelka Dual: the wide picture, for psx_gpu (gpu_neon). ADDED to pcsx_rearmed c881679 on 31 December 2026.
 * GPL v2 or later, as psx_gpu is. core/wide/patch_wide.py has it included by psx_gpu_if.c, whose egpu and psx_gpu_parse.c
 * it uses.
 *
 * In a fight the game sends its floor, its figures and its effects past both edges of the picture, and a PlayStation cuts
 * them off there. While the wide picture is on, whatever reaches past an edge is drawn once more, into a strip of
 * KD_WIDE_SIDE columns beside that edge. Each of the game's two picture buffers, (0, 0) and (320, 0) of video memory,
 * has a strip on either side; they lie in memory of our own (kd_buf). Video memory gets what it always gets, drawn by
 * the same code, so the middle of the wide picture is the 4:3 picture to the dot, and whatever the game reads back or
 * uses as a texture is the same. vout_pl.c puts strip, picture and strip together (kd_wide_picture).
 *
 * What needs more than being drawn twice:
 *  - a piece that ends exactly at both edges (the two gouraud backgrounds of a fight, a flash, a fade) goes on to the new
 *    edges as it is at the old ones: kd_band, kd_sprites;
 *  - the fight's opening lays the picture before, turned, enlarged and half see-through, over the new one. What lies beside
 *    that picture comes from its own strips: kd_before;
 *  - the windows have drawing areas of their own. Only a drawing area that is a whole picture buffer reaches the strips;
 *  - the title's painting and the one that waits for a disc are flat. They go on beside themselves, mirrored and darkened:
 *    kd_painting.
 *
 * kd_buf is laid out like video memory, 1024 x 512, the strips in its upper half: buffer f has its left one at 104 to 159 and
 * its right one at 264 to 319, both plus f * 512. Every shift is a multiple of 8, so the renderer's dither (4 x 4) falls as
 * it would in one wide picture. Beside each strip stays black, and column 160 (left) and 263 (right) take a copy of the
 * picture's own first and last column where the strips are read as a texture.
 */
#include <stdlib.h>
#include "kd_wide.h"

static u16 *kd_mem, *kd_buf;                     /* kd_buf: 16 rows to spare above and below */
static int kd_kind, kd_cols = 320, kd_wait;      /* kd_wait: TITLE, but nothing to see yet */
static u16 kd_shown[1024 * 256];                 /* the picture with its sides, as vout_pl.c hands it on */
static u32 kd_mask, kd_dirty[3];

/* the first column of a strip (side 0 left, 1 right) in kd_buf, and where the picture's own column 0 would be from there */
static int kd_strip(int f, int side) { return f * 512 + (side ? 264 : 160 - KD_WIDE_SIDE); }
static int kd_from(int f, int side) { return f * 512 + (side ? 264 - 320 : 160); }

/* the picture buffer the game draws into: 0, 1, or -1 when its drawing area isn't a whole one */
static int kd_frame(const psx_gpu_struct *psx_gpu)
{
  int x = psx_gpu->viewport_start_x;
  if (psx_gpu->viewport_start_y != 0 || psx_gpu->viewport_end_y != KD_WIDE_ROWS - 1
      || (x != 0 && x != 320) || psx_gpu->viewport_end_x != x + 319)
    return -1;
  return x != 0;
}

/* the renderer's target becomes a strip, and back. Drawing there changes no texture: what it marks as changed in the
 * texture copies is taken back, and what was brought up to date meanwhile stays so. (The marks are by 64 x 256 pages; only
 * the upper half's are let through, where the strips are. With none the renderer takes a piece for one out of sight.) */
static void kd_begin(psx_gpu_struct *psx_gpu, int f, int side)
{
  kd_mask = psx_gpu->viewport_mask;
  kd_dirty[0] = psx_gpu->dirty_textures_4bpp_mask;
  kd_dirty[1] = psx_gpu->dirty_textures_8bpp_mask;
  kd_dirty[2] = psx_gpu->dirty_textures_8bpp_alternate_mask;
  psx_gpu->viewport_mask = 0xFFFF;
  psx_gpu->vram_out_ptr = kd_buf;
  psx_gpu->viewport_start_x = kd_strip(f, side);
  psx_gpu->viewport_end_x = kd_strip(f, side) + KD_WIDE_SIDE - 1;
}

static void kd_end(psx_gpu_struct *psx_gpu, int f)
{
  psx_gpu->vram_out_ptr = psx_gpu->vram_ptr;
  psx_gpu->viewport_start_x = f * 320;
  psx_gpu->viewport_end_x = f * 320 + 319;
  psx_gpu->viewport_mask = kd_mask;
  psx_gpu->dirty_textures_4bpp_mask &= kd_dirty[0];
  psx_gpu->dirty_textures_8bpp_mask &= kd_dirty[1];
  psx_gpu->dirty_textures_8bpp_alternate_mask &= kd_dirty[2];
}

/* whether columns a to b (b not included) of the picture, 0 to 320 its own, reach into a strip */
static int kd_reaches(int a, int b, int side)
{
  return side ? b > 320 && a < 320 + KD_WIDE_SIDE : a < 0 && b > -KD_WIDE_SIDE;
}

/* a triangle, its corners as the game sent them, into the strips it reaches */
static void kd_tri(psx_gpu_struct *psx_gpu, int f, const vertex_struct *v, u32 cmd)
{
  vertex_struct w[3] __attribute__((aligned(16)));
  int x = psx_gpu->offset_x - f * 320, a = v[0].x, b = v[0].x, side, i;

  for (i = 1; i < 3; i++)
  {
    if (v[i].x < a) a = v[i].x;
    if (v[i].x > b) b = v[i].x;
  }
  for (side = 0; side < 2; side++)
  {
    if (!kd_reaches(a + x, b + x, side))
      continue;
    memcpy(w, v, sizeof(w));
    for (i = 0; i < 3; i++)
      w[i].x += kd_from(f, side) - f * 320;
    kd_begin(psx_gpu, f, side);
    do_triangle(psx_gpu, w, cmd);
    kd_end(psx_gpu, f);
  }
}

/* A quad that ends exactly at both edges goes on to the new ones as it is at the old: for each side one more of the same
 * size, in the colours and the texture column of the edge it touches. Returns 0 if it isn't such a quad. */
static int kd_band(psx_gpu_struct *psx_gpu, int f, const vertex_struct *v, u32 cmd)
{
  vertex_struct w[4] __attribute__((aligned(16)));
  int x = f * 320 - psx_gpu->offset_x, side, i, l, r;

  if (v[0].x != v[2].x || v[1].x != v[3].x || v[0].y != v[1].y || v[2].y != v[3].y)
    return 0;
  l = v[0].x == x && v[1].x == x + 320 ? 0 : v[1].x == x && v[0].x == x + 320 ? 1 : -1;
  if (l < 0)
    return 0;
  r = l ^ 1;
  for (side = 0; side < 2; side++)
  {
    for (i = 0; i < 4; i += 2)
    {
      w[i] = w[i + 1] = v[(side ? r : l) + i];
      if (side)                                  /* the texture column the last dot shows, a 320th short of the corner, rounded */
        w[i].u = w[i + 1].u = v[r + i].u + (v[l + i].u - v[r + i].u + (v[l + i].u > v[r + i].u ? 160 : -160)) / 320;
      w[i].x = x + (side ? 320 : -320);
      w[i + 1].x = x + (side ? 640 : 0);
    }
    kd_tri(psx_gpu, f, w, cmd);
    kd_tri(psx_gpu, f, w + 1, cmd);
  }
  return 1;
}

/* A quad that shows one of the two picture buffers as its texture, up to its left or right edge: the picture goes on beyond
 * that edge, so one more quad there, the same again on the other side of the edge, takes it from the strips. */
static void kd_before(psx_gpu_struct *psx_gpu, int f, const vertex_struct *v, u32 cmd)
{
  int page = psx_gpu->current_texture_page, of = page >= 5, side, i, y, c0, c1;
  u8 *texture = psx_gpu->texture_page_ptr;

  if (!(cmd & 4) || ((psx_gpu->render_state_base >> 8) & 3) < TEXTURE_MODE_16BPP || page > 9
      || (psx_gpu->texture_window_settings & 0xFFFFF))               /* kept with its command byte */
    return;
  c0 = page * 64 - of * 320 + v[0].u;            /* the picture's columns at the quad's left and right corners */
  c1 = page * 64 - of * 320 + v[1].u;
  if (v[0].u != v[2].u || v[1].u != v[3].u || c1 <= c0 || c1 - c0 > 160)
    return;
  for (side = 0; side < 2; side++)
  {
    vertex_struct w[4] __attribute__((aligned(16)));
    if (side ? c1 != 319 : c0 != 0)
      continue;
    flush_render_block_buffer(psx_gpu);
    /* the picture's last or first column beside its strip, for the dots on the edge itself */
    for (y = 0; y < KD_WIDE_ROWS; y++)
      kd_buf[y * 1024 + of * 512 + (side ? 263 : 160)] = psx_gpu->vram_ptr[y * 1024 + of * 320 + (side ? 319 : 0)];
    for (i = 0; i < 4; i += 2)
    {
      const vertex_struct *a = &v[i + side], *b = &v[i + !side];      /* the corner at the edge, and the one across */
      w[i] = w[i + 1] = *a;
      w[i + side].x = 2 * a->x - b->x;
      w[i + side].y = 2 * a->y - b->y;
      w[i].u = side ? 0 : 160 - (c1 - c0);       /* left: up to column 160, right: from column 263 on */
      w[i + 1].u = side ? c1 - c0 : 160;
    }
    psx_gpu->texture_page_ptr = (u8 *)(kd_buf + of * 512 + (side ? 263 : 0));
    kd_tri(psx_gpu, f, w, cmd);
    kd_tri(psx_gpu, f, w + 1, cmd);
    flush_render_block_buffer(psx_gpu);
    psx_gpu->texture_page_ptr = texture;
  }
}

/* The paintings of the flat screens, told by where their texture lies (RAM-MAP, "The title, the menus and the other flat
 * screens"): the title's right half, and the first and last piece of the one that waits for a disc. Each goes on beside
 * itself, its own columns mirrored at the edge and darker with every one, smoothly, down to `left` of 256 at the 53rd. They
 * are taken from the picture as soon as the piece is in it, before the words are, so they fade with it. A console's colours
 * have 32 steps, and a dark painting would lose one at the very edge: what lies between two steps is dithered. */
static const struct { u8 page, side, left; } kd_art[] = { { 13, 1, 0 }, { 18, 0, 77 }, { 20, 1, 77 } };

static void kd_painting(psx_gpu_struct *psx_gpu, int f, s32 x, s32 y, s32 w, s32 h, u32 cmd)
{
  static const u8 order[4][4] = { { 0, 8, 2, 10 }, { 12, 4, 14, 6 }, { 3, 11, 1, 9 }, { 15, 7, 13, 5 } };
  int k, i, n, side, to;

  if (y != 0 || h != KD_WIDE_ROWS || w < KD_WIDE_SIDE || cmd & 2)
    return;
  for (k = 0; k < (int)ARRAY_SIZE(kd_art); k++)
    if (kd_art[k].page == psx_gpu->current_texture_page && (kd_art[k].side ? x + w == 320 : x == 0))
      break;
  if (k == (int)ARRAY_SIZE(kd_art))
    return;
  flush_render_block_buffer(psx_gpu);
  side = kd_art[k].side;
  for (i = 0; i < KD_WIDE_SIDE; i++)
  {
    const u16 *from = psx_gpu->vram_ptr + f * 320 + (side ? 319 - i : i);
    u32 light;
    n = i < 53 ? i : 53;
    light = 256 - (256 - kd_art[k].left) * (n * n * (3 * 53 - 2 * n)) / (53 * 53 * 53);
    to = kd_strip(f, side) + (side ? i : KD_WIDE_SIDE - 1 - i);
    for (y = 0; y < KD_WIDE_ROWS; y++)
    {
      u32 c = from[y * 1024], more = order[y & 3][to & 3] * 16 + 8;
      kd_buf[y * 1024 + to] = ((c & 31) * light + more) >> 8 | (((c >> 5 & 31) * light + more) >> 8) << 5
        | (((c >> 10 & 31) * light + more) >> 8) << 10;
    }
  }
}

/* a sprite or a plain rectangle at (x, y) of video memory into the strips it reaches. A plain one from edge to edge (a fade,
 * the black one a flat screen starts with) covers them whole. */
static void kd_sprites(psx_gpu_struct *psx_gpu, s32 x, s32 y, u32 u, u32 v, s32 w, s32 h, u32 cmd, u32 color)
{
  int f = kd_frame(psx_gpu), side;

  if (f < 0 || kd_kind == KD_WIDE_BLACK)
    return;
  x -= f * 320;
  if (!(cmd & 4) && x <= 0 && x + w >= 320)
  {
    x = -KD_WIDE_SIDE;
    w = KD_WIDE_MAX;
  }
  else if (kd_kind != KD_WIDE_FIGHT)
  {
    if (cmd & 4)
      kd_painting(psx_gpu, f, x, y, w, h, cmd);
    return;
  }
  for (side = 0; side < 2; side++)
  {
    s32 w1 = w, h1 = h;
    if (!kd_reaches(x, x + w, side))
      continue;
    kd_begin(psx_gpu, f, side);
    render_sprite(psx_gpu, x + kd_from(f, side), y, u, v, &w1, &h1, cmd, color);
    kd_end(psx_gpu, f);
  }
}

/* ---- the list reader's drawing calls ----
 * gpu_parse_wide (kd_parse.c, made by patch_wide.py) is psx_gpu_parse.c's gpu_parse with these six in place of do_triangle,
 * do_quad, textured_sprite, render_sprite, render_line and do_fill. Each does first what that one does. */
static void kd_triangle(psx_gpu_struct *psx_gpu, vertex_struct *vertexes, u32 cmd)
{
  vertex_struct v[3] __attribute__((aligned(16)));
  int f = kd_kind == KD_WIDE_FIGHT ? kd_frame(psx_gpu) : -1;

  memcpy(v, vertexes, sizeof(v));                /* drawing moves them */
  do_triangle(psx_gpu, vertexes, cmd);
  if (f >= 0)
    kd_tri(psx_gpu, f, v, cmd);
}

static void kd_quad(psx_gpu_struct *psx_gpu, vertex_struct *vertexes, u32 cmd)
{
  vertex_struct v[4] __attribute__((aligned(16)));
  int f = kd_kind == KD_WIDE_FIGHT ? kd_frame(psx_gpu) : -1;

  memcpy(v, vertexes, sizeof(v));
  do_quad(psx_gpu, vertexes, cmd);
  if (f < 0 || kd_band(psx_gpu, f, v, cmd))
    return;
  kd_tri(psx_gpu, f, v, cmd);
  kd_tri(psx_gpu, f, v + 1, cmd);
  kd_before(psx_gpu, f, v, cmd);
}

static void kd_textured_sprite(psx_gpu_struct *psx_gpu, const u32 *list, s32 width, s32 height, u32 *cpu_cycles_sum,
 u32 *cpu_cycles)
{
  textured_sprite(psx_gpu, list, width, height, cpu_cycles_sum, cpu_cycles);
  kd_sprites(psx_gpu, sign_extend_11bit(list[1] + psx_gpu->offset_x), sign_extend_11bit((list[1] >> 16) + psx_gpu->offset_y),
    list[2] & 0xff, (list[2] >> 8) & 0xff, width, height, list[0] >> 24, list[0] & 0xFFFFFF);
}

static void kd_sprite(psx_gpu_struct *psx_gpu, s32 x, s32 y, u32 u, u32 v, s32 *width, s32 *height, u32 cmd, u32 color)
{
  s32 w = *width, h = *height;

  render_sprite(psx_gpu, x, y, u, v, width, height, cmd, color);
  kd_sprites(psx_gpu, x, y, u, v, w, h, cmd, color & 0xFFFFFF);
}

/* (A shaded line's colours start anew where it comes into sight, here as in the picture: the renderer steps them by the dots
 * it draws. The game's lines are all of one colour, and in windows.) */
static void kd_line(psx_gpu_struct *psx_gpu, vertex_struct *vertexes, u32 cmd, u32 color, int double_resolution)
{
  vertex_struct v[2] __attribute__((aligned(16))), w[2] __attribute__((aligned(16)));
  int f = kd_kind == KD_WIDE_FIGHT ? kd_frame(psx_gpu) : -1, side, a, b;

  memcpy(v, vertexes, sizeof(v));
  render_line(psx_gpu, vertexes, cmd, color, double_resolution);
  if (f < 0)
    return;
  a = (v[0].x < v[1].x ? v[0].x : v[1].x) - f * 320;
  b = (v[0].x < v[1].x ? v[1].x : v[0].x) - f * 320 + 1;
  for (side = 0; side < 2; side++)
  {
    if (!kd_reaches(a, b, side))
      continue;
    memcpy(w, v, sizeof(w));
    w[0].x += kd_from(f, side) - f * 320;
    w[1].x += kd_from(f, side) - f * 320;
    kd_begin(psx_gpu, f, side);
    render_line(psx_gpu, w, cmd, color, 0);
    kd_end(psx_gpu, f);
  }
}

/* a fill (it keeps to no drawing area): over a whole picture's width it fills the strips on the same rows */
static void kd_fill(psx_gpu_struct *psx_gpu, u32 x, u32 y, u32 width, u32 height, u32 color)
{
  u16 c = (color >> 3 & 0x1F) | (color >> 11 & 0x1F) << 5 | (color >> 19 & 0x1F) << 10;
  u32 f, row, i;

  do_fill(psx_gpu, x, y, width, height, color);  /* draws what was waiting, in the strips too */
  x &= ~0xF;
  width = (width + 0xF) & ~0xF;
  if (kd_kind == KD_WIDE_BLACK)
    return;
  for (f = 0; f < 2; f++)
    if (x <= f * 320 && x + width >= f * 320 + 320)
      for (row = y; row < y + height && row < KD_WIDE_ROWS; row++)
        for (i = 0; i < KD_WIDE_SIDE; i++)
          kd_buf[row * 1024 + kd_strip(f, 0) + i] = kd_buf[row * 1024 + kd_strip(f, 1) + i] = c;
}

#include "kd_parse.c"

/* ---- on and off ---- */
void kd_wide_clear(void)
{
  if (!kd_mem)
    return;
  flush_render_block_buffer(&egpu);
  memset(kd_mem, 0, 1024 * (512 + 32) * 2);
  gpu.state.fb_dirty_display_area = 1;
}

/* whether there's anything but black in the game's two picture buffers */
static int kd_lit(void)
{
  u64 v;
  int x, y;

  for (y = 0; y < KD_WIDE_ROWS; y++)
    for (x = 0; x < 640; x += 4)
    {
      memcpy(&v, gpu.vram + y * 1024 + x, sizeof(v));
      if (v & 0x7FFF7FFF7FFF7FFFull)
        return 1;
    }
  return 0;
}

/* TITLE coming after a 4:3 picture stays 4:3 itself until there's something to see. The game starts with a second of black
 * between two 4:3 pictures, its first and the opening movie, and what the app has beside them would go and come back.
 * (gpu.async: the renderer on a thread of its own, which this app never asks for; the strips aren't made for it.) */
void kd_wide_set(int kind, int columns)
{
  columns = columns > KD_WIDE_MAX ? KD_WIDE_MAX : columns & ~1;
  if (kind < KD_WIDE_OFF || kind > KD_WIDE_BLACK || columns <= 320 || !initialized || gpu.async)
    kind = KD_WIDE_OFF;
  if (kind != KD_WIDE_OFF && !kd_mem)
  {
    kd_mem = calloc(1024 * (512 + 32), 2);
    if (kd_mem)
      kd_buf = kd_mem + 1024 * 16;
    else
      kind = KD_WIDE_OFF;
  }
  if (kind == KD_WIDE_OFF)
    columns = 320;
  if (kind == kd_kind && columns == kd_cols && !kd_wait)
    return;
  if (kind != kd_kind)
  {
    kd_wide_clear();
    kd_wait = kind == KD_WIDE_TITLE && kd_kind == KD_WIDE_OFF;
  }
  kd_kind = kind;
  kd_cols = columns;
  if (kd_wait && !kd_lit())
    return;
  kd_wait = 0;
  gpu.state.fb_dirty_display_area = 1;           /* the same picture once more, in its new shape */
  gpu.state.blanked = 0;
}

static void kd_wide_copy(uint8_t *to, const uint8_t *from)
{
  int f, side, y;

  flush_render_block_buffer(&egpu);
  for (f = 0; f < 2; f++)
    for (side = 0; side < 2; side++)
      for (y = 0; y < KD_WIDE_ROWS; y++)
      {
        u16 *strip = kd_buf + y * 1024 + kd_strip(f, side);
        size_t at = (size_t)((f * 2 + side) * KD_WIDE_ROWS + y) * KD_WIDE_SIDE * 2;
        if (to)
          memcpy(to + at, strip, KD_WIDE_SIDE * 2);
        else
          memcpy(strip, from + at, KD_WIDE_SIDE * 2);
      }
}

void kd_wide_keep(uint8_t *to)
{
  if (kd_kind == KD_WIDE_OFF)
    memset(to, 0, KD_WIDE_KEPT);
  else
    kd_wide_copy(to, NULL);
}

void kd_wide_back(const uint8_t *from)
{
  if (kd_kind == KD_WIDE_OFF)
    return;
  kd_wide_copy(NULL, from);
  gpu.state.fb_dirty_display_area = 1;
}

/* ---- the picture (vout_pl.c) ----
 * Wide only while the game shows a picture of 320 x 240 in 15 bits: a movie is 24 bits and stays as it is. */
int kd_wide_columns(const struct psx_gpu *gpu)
{
  if (kd_kind == KD_WIDE_OFF || kd_wait || gpu->screen.hres != 320 || gpu->screen.vres != KD_WIDE_ROWS
      || (gpu->status & PSX_GPU_STATUS_RGB24))
    return 0;
  return kd_cols;
}

const void *kd_wide_picture(const struct psx_gpu *gpu, int src_x, int src_y, int x, int w, int h)
{
  int m = (kd_cols - 320) / 2, f = src_y ? -1 : src_x == 0 ? 0 : src_x == 320 ? 1 : -1, y;

  if (x + w > 320)
    w = 320 - x;
  for (y = 0; y < h && y < 256; y++)
  {
    u16 *d = kd_shown + y * 1024;
    memset(d, 0, kd_cols * 2);
    memcpy(d + m + x, gpu->vram + ((src_y + y) & 511) * 1024 + src_x, w * 2);
    if (f < 0 || y >= KD_WIDE_ROWS)
      continue;
    memcpy(d, kd_buf + y * 1024 + kd_strip(f, 0) + KD_WIDE_SIDE - m, m * 2);
    memcpy(d + m + 320, kd_buf + y * 1024 + kd_strip(f, 1), m * 2);
  }
  return kd_shown;
}
