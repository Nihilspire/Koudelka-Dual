/* Koudelka Dual's wide picture (core/wide/kd_wide.c): what the app's native code (app/jni/psxlink.c) and the core's output
 * (core/wide/patch_wide.py's copy of gpulib/vout_pl.c) use of it.
 * ADDED to pcsx_rearmed c881679 on 31 December 2026. GPL-2.0, as the core is. */
#ifndef KD_WIDE_H
#define KD_WIDE_H
#include <stdint.h>

/* What the wide picture is made of. OFF: the core draws and shows what it does without any of this.
 * FIGHT: whatever the game draws past its edges. TITLE: black, or the painting going on beside itself. BLACK: black. */
enum { KD_WIDE_OFF, KD_WIDE_FIGHT, KD_WIDE_TITLE, KD_WIDE_BLACK };

#define KD_WIDE_SIDE 56                          /* columns kept beside each edge of the game's 320 */
#define KD_WIDE_ROWS 240
#define KD_WIDE_MAX (320 + 2 * KD_WIDE_SIDE)     /* 432: a little more than 16:9 takes (427) */
#define KD_WIDE_KEPT (4 * KD_WIDE_SIDE * KD_WIDE_ROWS * 2)

/* ---- for the app, on the emulator thread, between frames ---- */
/* before every retro_run: the kind, and how many columns to show (320 to KD_WIDE_MAX, even) */
void kd_wide_set(int kind, int columns);
/* the sides start again from black: video memory has become another moment's (a state was loaded) */
void kd_wide_clear(void);
/* REWIND: the sides as bytes, KD_WIDE_KEPT of them, and back */
void kd_wide_keep(uint8_t *to);
void kd_wide_back(const uint8_t *from);

/* ---- for vout_pl.c ---- */
struct psx_gpu;
/* the columns to show now, or 0 while the picture is the game's own 4:3 */
int kd_wide_columns(const struct psx_gpu *gpu);
/* the picture with its sides, 1024 dots a line: h lines from (src_x, src_y) of video memory, w dots of each from column x */
const void *kd_wide_picture(const struct psx_gpu *gpu, int src_x, int src_y, int x, int w, int h);

#endif
