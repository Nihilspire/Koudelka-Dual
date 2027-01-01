/*
 * Koudelka Dual's native frontend (libkoudelkalink.so): a small libretro host for the bundled pcsx_rearmed core
 * (libpcsx_rearmed.so: c881679 with the changes in core/. Those of core/ws are inert: nothing here turns them on).
 * Forked from Xenogears Dual 0.51 (2026-12-09) without its analog installer, widescreen hooks and developer warp,
 * which patch Xenogears' own code.
 * Java drives the frame loop (Emu.vsync -> runFrame); this file owns:
 *   - the libretro callbacks: core options, log, video and audio hand-off buffers, input
 *   - helpers: memory card format, reading and writing files safely, Java strings
 *   - which pictures are wide (0.25): told from the running game, before every frame
 *   - REWIND's history (0.14): the last minute or so of states, each kept as its difference from the next
 *   - JNI, in this order: rewind; the wide picture; start-up and options; loading a game and the pad type; the diagnostics report; running
 *     a frame, timing, picture and sound; input; RAM for Link and the core's messages; memory card and save states;
 *     reset and GameShark codes; discs; analog mode and card status; the live memory card; unloading.
 * What it's doing is noted for a crash report (W(...), crashlog.h, 0.14).
 * It's also compiled into tests/drive.c, which drives the same functions headless.
 * Anything extra it needs from the core is exported by core/psxlink-version-script (CdromId, padToggleAnalog, ...).
 */
#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <errno.h>
#include <unistd.h>
#include <pthread.h>
#include <time.h>
#include "libretro.h"

extern int __android_log_print(int prio, const char *tag, const char *fmt, ...);
extern int __android_log_vprint(int prio, const char *tag, const char *fmt, va_list ap);
#define LOGI(...) __android_log_print(4, "KoudelkaLink", __VA_ARGS__)
#define LOGE(...) __android_log_print(6, "KoudelkaLink", __VA_ARGS__)

/* ---------- what we use from inside the core (exported by core/psxlink-version-script) ---------- */
extern char CdromId[10];
extern char CdromLabel[33];
extern int padToggleAnalog(unsigned int index);
/* the core's CPU interface (exported for us): Clear() tells the recompiler that RAM it may have compiled changed */
typedef struct { int (*Init)(); void (*Reset)(); void (*Execute)(void *); void (*ExecuteBlock)(void *, int);
                 void (*Clear)(uint32_t addr, uint32_t words); } core_cpu_t;
extern core_cpu_t *psxCpu;
/* The core marks memory cards "new" at power-on, reset and every state load. The built-in BIOS then answers the
 * game's card check with "new card" until something is written, and a save menu can take that as
 * "not formatted" (Xenogears' did) (loading still works). The card in the slot never changes behind the game's back here,
 * so the flag is cleared after every frame. */
extern unsigned char McdFlag[2];
/* the wide picture's sides (0.25) */
#include "../../core/wide/kd_wide.h"
/* RetroAchievements, softcore (ra.c, 0.49): a frame's check after each retro_run, progress beside save states */
#include "ra.h"
/* what native code is doing, for a crash report (crashlog.c, 0.14). The PC driver has none unless it asks for it. */
#if defined(__ANDROID__) || defined(KD_CRASHLOG)
#include "crashlog.h"
#else
#define W(s) ((void)0)
static inline void crashlog_frame(void) {}
#endif
/* how many GameShark codes are set (for the report) */
static int g_cheats_set = 0;

/* ---------- paths / options ---------- */
static char g_sys_dir[512] = "", g_save_dir[512] = "", g_srm_path[600] = "";
#define MAX_VARS 64
static char g_var_key[MAX_VARS][64], g_var_val[MAX_VARS][64];
static int g_var_count = 0, g_var_dirty = 0;
static pthread_mutex_t g_var_lock = PTHREAD_MUTEX_INITIALIZER;

/* ---------- video ---------- */
#define FB_MAX (2048 * 1024)
static uint16_t g_fb[FB_MAX];          /* latest frame, RGB565, tightly packed */
static int g_fb_w = 0, g_fb_h = 0, g_fb_seq = 0;
static int g_fb_wide = 0;              /* it's a wide one: its columns beside the game's 320 (0.25) */
static pthread_mutex_t g_fb_lock = PTHREAD_MUTEX_INITIALIZER;
static enum retro_pixel_format g_pixfmt = RETRO_PIXEL_FORMAT_0RGB1555;
static struct retro_system_av_info g_av;

/* ---------- the wide picture (0.25; its own section below) ---------- */
static volatile int g_wide_cols = 0;   /* the columns there's room for, 320 to KD_WIDE_MAX; 0: WIDESCREEN is off */
static int g_wide_kind = KD_WIDE_OFF, g_wide_now = 0;   /* what this frame is, and the columns it's drawn for */

/* ---------- audio ring (stereo int16 frames) ---------- */
#define AR_FRAMES 16384
static int16_t g_ar[AR_FRAMES * 2];
static volatile int g_ar_r = 0, g_ar_w = 0;
static pthread_mutex_t g_ar_lock = PTHREAD_MUTEX_INITIALIZER;

/* ---------- input ---------- */
static volatile uint32_t g_btn[2];          /* retro joypad bitmask per port */
static volatile int16_t g_axis[2][4];       /* lx, ly, rx, ry */
static volatile int g_stick_dpad = 0;       /* left stick also drives the d-pad */
static volatile int g_stick_dpad_thresh = 12000;

/* ---------- misc state ---------- */
static struct retro_disk_control_ext_callback g_disk;
static int g_disk_ext = 0, g_disk_have = 0;
static int g_loaded = 0, g_inited = 0;
static const uint8_t *g_scratch;            /* the scratchpad (SET_MEMORY_MAPS), for RetroAchievements */
static char g_msg[256];
static volatile int g_msg_seq = 0;
static int g_rw_stepping;                   /* this frame was stepped back to (REWIND held): the game gets no buttons */
static int g_rw_rest;                       /* frames still without buttons once REWIND is let go (RW_REST) */

/* ================= libretro callbacks =================
 * The core calls these: environment (settings and capabilities), log, video, audio and input. */
/* the core's last log lines, for the diagnostics report */
#define LOGRING 48
static char g_logring[LOGRING][160];
static int g_loghead = 0;
static pthread_mutex_t g_log_lock = PTHREAD_MUTEX_INITIALIZER;
static void log_cb(enum retro_log_level level, const char *fmt, ...)
{
   va_list ap; char line[160]; size_t n;
   va_start(ap, fmt);
   __android_log_vprint(level >= RETRO_LOG_ERROR ? 6 : level >= RETRO_LOG_WARN ? 5 : 4, "pcsx", fmt, ap);
   va_end(ap);
   va_start(ap, fmt); vsnprintf(line, sizeof(line), fmt, ap); va_end(ap);
   n = strlen(line); while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
   if (!n) return;
   pthread_mutex_lock(&g_log_lock);
   snprintf(g_logring[g_loghead % LOGRING], 160, "%s", line); g_loghead++;
   pthread_mutex_unlock(&g_log_lock);
}

/* a core option's value as Java set it (setVariable), or NULL for the core's default; call with g_var_lock held */
static const char *var_get(const char *key)
{
   int i;
   for (i = 0; i < g_var_count; i++)
      if (!strcmp(g_var_key[i], key)) return g_var_val[i];
   return NULL;
}

/* the environment callback: folders, pixel format, options, the disc-control interface, messages; the rest is
 * acknowledged and ignored */
static bool env_cb(unsigned cmd, void *data)
{
   switch (cmd & ~RETRO_ENVIRONMENT_EXPERIMENTAL) {
   case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: *(const char **)data = g_sys_dir; return true;
   case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:   *(const char **)data = g_save_dir; return true;
   case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: {
      enum retro_pixel_format f = *(const enum retro_pixel_format *)data;
      if (f == RETRO_PIXEL_FORMAT_RGB565 || f == RETRO_PIXEL_FORMAT_XRGB8888 || f == RETRO_PIXEL_FORMAT_0RGB1555) { g_pixfmt = f; return true; }
      return false;
   }
   case RETRO_ENVIRONMENT_GET_VARIABLE: {
      struct retro_variable *v = data; const char *val;
      pthread_mutex_lock(&g_var_lock);
      val = var_get(v->key);
      v->value = val;
      pthread_mutex_unlock(&g_var_lock);
      return val != NULL;
   }
   case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
      *(bool *)data = g_var_dirty; g_var_dirty = 0; return true;
   case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
      ((struct retro_log_callback *)data)->log = log_cb; return true;
   case RETRO_ENVIRONMENT_GET_CAN_DUPE: *(bool *)data = true; return true;
   case RETRO_ENVIRONMENT_GET_INPUT_BITMASKS: return true;
   case RETRO_ENVIRONMENT_SET_DISK_CONTROL_EXT_INTERFACE:
      memcpy(&g_disk, data, sizeof(g_disk)); g_disk_ext = 1; g_disk_have = 1; return true;
   case RETRO_ENVIRONMENT_SET_DISK_CONTROL_INTERFACE:
      if (!g_disk_ext) { memset(&g_disk, 0, sizeof(g_disk)); memcpy(&g_disk, data, sizeof(struct retro_disk_control_callback)); g_disk_have = 1; }
      return true;
   case RETRO_ENVIRONMENT_GET_DISK_CONTROL_INTERFACE_VERSION: *(unsigned *)data = 1; return true;
   case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO: memcpy(&g_av, data, sizeof(g_av)); return true;
   case RETRO_ENVIRONMENT_SET_GEOMETRY: memcpy(&g_av.geometry, data, sizeof(g_av.geometry)); return true;
   case RETRO_ENVIRONMENT_GET_MESSAGE_INTERFACE_VERSION: *(unsigned *)data = 1; return true;
   case RETRO_ENVIRONMENT_SET_MESSAGE: {
      const struct retro_message *m = data;
      if (m && m->msg) { snprintf(g_msg, sizeof(g_msg), "%s", m->msg); g_msg_seq++; }
      return true;
   }
   case RETRO_ENVIRONMENT_SET_MESSAGE_EXT: {
      const struct retro_message_ext *m = data;
      if (m && m->msg && m->target != RETRO_MESSAGE_TARGET_LOG) { snprintf(g_msg, sizeof(g_msg), "%s", m->msg); g_msg_seq++; }
      return true;
   }
   case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION: *(unsigned *)data = 0; return true;
   case RETRO_ENVIRONMENT_SET_MEMORY_MAPS & ~RETRO_ENVIRONMENT_EXPERIMENTAL: {
      /* RetroAchievements reads the scratchpad (1F800000, 1 KB) as well as main RAM: the core gives its address here
         (retro_load_game). Without the experimental bit, as the switch takes cmd (until 0.49 the list below had the
         name with the bit, which never matched). A case of its own: in that list, the cases above it fell into it with
         their own data (a crash at start, caught by the PC driver's first run, 4 Dec); tests/drive.c's ramap checks it */
      const struct retro_memory_map *mm = (const struct retro_memory_map *)data;
      unsigned i;
      g_scratch = NULL;
      if (mm) for (i = 0; i < mm->num_descriptors; i++)
         if (mm->descriptors[i].start == 0x1f800000 && mm->descriptors[i].ptr && mm->descriptors[i].len >= 0x400)
            g_scratch = (const uint8_t *)mm->descriptors[i].ptr + mm->descriptors[i].offset;
      return true;
   }
   case RETRO_ENVIRONMENT_SET_VARIABLES:
   case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY:
   case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
   case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
   case RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL:
   case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
      return true;
   }
   return false;
}

/* a new frame: converted to RGB565 into g_fb for GameView (copyFrame) */
static void video_cb(const void *data, unsigned w, unsigned h, size_t pitch)
{
   unsigned x, y;
   if (!data || w == 0 || h == 0) return;                /* dupe: keep last frame */
   if ((size_t)w * h > FB_MAX) return;
   pthread_mutex_lock(&g_fb_lock);
   if (g_pixfmt == RETRO_PIXEL_FORMAT_RGB565) {
      for (y = 0; y < h; y++)
         memcpy(g_fb + y * w, (const uint8_t *)data + y * pitch, w * 2);
   } else if (g_pixfmt == RETRO_PIXEL_FORMAT_XRGB8888) {
      for (y = 0; y < h; y++) {
         const uint32_t *s = (const uint32_t *)((const uint8_t *)data + y * pitch);
         uint16_t *d = g_fb + y * w;
         for (x = 0; x < w; x++) { uint32_t p = s[x]; d[x] = ((p >> 8) & 0xF800) | ((p >> 5) & 0x07E0) | ((p >> 3) & 0x1F); }
      }
   } else { /* 0RGB1555 */
      for (y = 0; y < h; y++) {
         const uint16_t *s = (const uint16_t *)((const uint8_t *)data + y * pitch);
         uint16_t *d = g_fb + y * w;
         for (x = 0; x < w; x++) { uint16_t p = s[x]; d[x] = ((p & 0x7FE0) << 1) | (p & 0x1F); }
      }
   }
   g_fb_w = w; g_fb_h = h; g_fb_seq++;
   g_fb_wide = g_wide_kind != KD_WIDE_OFF && w > 320 && (int)w == g_wide_now && h == KD_WIDE_ROWS ? (int)w - 320 : 0;
   pthread_mutex_unlock(&g_fb_lock);
}

/* sound into the ring buffer Emu reads with readAudio; when it's full, the oldest is dropped */
static size_t audio_batch_cb(const int16_t *data, size_t frames)
{
   size_t i;
   pthread_mutex_lock(&g_ar_lock);
   for (i = 0; i < frames; i++) {
      int nw = (g_ar_w + 1) % AR_FRAMES;
      if (nw == g_ar_r) g_ar_r = (g_ar_r + 1) % AR_FRAMES;    /* overrun: drop oldest */
      g_ar[g_ar_w * 2] = data[i * 2]; g_ar[g_ar_w * 2 + 1] = data[i * 2 + 1];
      g_ar_w = nw;
   }
   pthread_mutex_unlock(&g_ar_lock);
   return frames;
}
static void audio_cb(int16_t l, int16_t r) { int16_t s[2] = { l, r }; audio_batch_cb(s, 1); }

static void input_poll_cb(void) {}

/* input: buttons as Java set them, plus the d-pad from the left stick when "Stick also moves D-pad" is on */
static uint32_t port_mask(unsigned port)
{
   uint32_t m = g_btn[port];
   if (g_stick_dpad) {
      int t = g_stick_dpad_thresh;
      if (g_axis[port][0] < -t) m |= 1u << RETRO_DEVICE_ID_JOYPAD_LEFT;
      if (g_axis[port][0] >  t) m |= 1u << RETRO_DEVICE_ID_JOYPAD_RIGHT;
      if (g_axis[port][1] < -t) m |= 1u << RETRO_DEVICE_ID_JOYPAD_UP;
      if (g_axis[port][1] >  t) m |= 1u << RETRO_DEVICE_ID_JOYPAD_DOWN;
   }
   return m;
}

static int16_t input_state_cb(unsigned port, unsigned device, unsigned index, unsigned id)
{
   if (port > 1 || g_rw_stepping || g_rw_rest) return 0;
   switch (device & RETRO_DEVICE_MASK) {
   case RETRO_DEVICE_JOYPAD:
      if (id == RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)port_mask(port);
      return (port_mask(port) >> id) & 1;
   case RETRO_DEVICE_ANALOG:
      if (index == RETRO_DEVICE_INDEX_ANALOG_BUTTON) {
         if (id == RETRO_DEVICE_ID_JOYPAD_L2 || id == RETRO_DEVICE_ID_JOYPAD_R2)
            return ((port_mask(port) >> id) & 1) ? 0x7fff : 0;
         return 0;
      }
      if (index > 1 || id > 1) return 0;
      return g_axis[port][index * 2 + id];
   }
   return 0;
}

/* ================= helpers ================= */
#define MCD_BYTES 131072
/* a freshly formatted PS1 memory card: header frame, 15 free directory entries, 20 unused broken-sector entries */
static void format_card(uint8_t *d)
{
   unsigned off = 0, i;
   memset(d, 0, MCD_BYTES);
   d[off++] = 'M'; d[off++] = 'C'; off += 0x7d; d[off++] = 0x0e;
   for (i = 0; i < 15; i++) { d[off++] = 0xa0; off += 0x07; d[off++] = 0xff; d[off++] = 0xff; off += 0x75; d[off++] = 0xa0; }
   for (i = 0; i < 20; i++) { d[off++] = 0xff; d[off++] = 0xff; d[off++] = 0xff; d[off++] = 0xff; off += 0x04; d[off++] = 0xff; d[off++] = 0xff; off += 0x76; }
}
static int card_formatted(const uint8_t *d) { return d[0] == 'M' && d[1] == 'C'; }
/* after loadGame: 0 = card loaded, 1 = no file yet (blank card), 2 = the file was not a formatted card (set aside, blank
 * card used), and from 0.14 two that refuse the start: 3 = the card's file is there but couldn't be read (a new card would
 * have been written over it at the next save), 4 = the disc isn't Koudelka's (g_bad_id says which) */
enum { CARD_OK, CARD_NEW, CARD_INVALID, CARD_IO_ERROR, WRONG_DISC };
static int g_card_status = 0;
static char g_bad_id[10];
/* writes path.tmp and sends it to the storage, then renames it over path: a crash or a dead battery mid-write leaves the
 * old card or state, never half of one */
static int save_file(const char *path, const void *buf, size_t size)
{
   char tmp[700]; FILE *f; int ok;
   snprintf(tmp, sizeof(tmp), "%s.tmp", path);
   f = fopen(tmp, "wb");
   if (!f) return 0;
   ok = fwrite(buf, 1, size, f) == size && !ferror(f) && !fflush(f) && !fsync(fileno(f));
   if (fclose(f)) ok = 0;
   if (ok && rename(tmp, path) == 0) return 1;
   remove(tmp);
   return 0;
}

/* the card's file into the live card. Only a file that isn't there gets a new card; one that's there and can't be read
 * is left alone (CARD_IO_ERROR), and one that isn't a formatted card is set aside before a new one is written. */
static int read_card(const char *path, uint8_t *live)
{
   static uint8_t buf[MCD_BYTES];
   size_t n; int failed; char bad[700];
   FILE *f = fopen(path, "rb");
   if (!f) {
      if (errno != ENOENT) { LOGE("memory card %s: %s", path, strerror(errno)); return CARD_IO_ERROR; }
      if (!card_formatted(live)) format_card(live);
      return CARD_NEW;
   }
   n = fread(buf, 1, MCD_BYTES, f);
   failed = ferror(f);
   if (fclose(f) || failed) { LOGE("memory card %s: a read error after %zu bytes", path, n); return CARD_IO_ERROR; }
   if (n == MCD_BYTES && card_formatted(buf)) { memcpy(live, buf, MCD_BYTES); LOGI("memory card loaded: %s", path); return CARD_OK; }
   snprintf(bad, sizeof(bad), "%s.bad-%ld", path, (long)time(NULL));
   if (rename(path, bad)) { LOGE("memory card %s is not a formatted card and can't be set aside: %s", path, strerror(errno)); return CARD_IO_ERROR; }
   format_card(live);
   save_file(path, live, MCD_BYTES);
   LOGE("memory card %s was not a formatted card (%zu bytes); kept as %s, using a new formatted card", path, n, bad);
   return CARD_INVALID;
}

/* Koudelka's four USA discs. A disc with no ID of its own gets the core's stand-in (SLUS99999), so it is refused too. */
static int our_disc(const char *id)
{
   static const char *const ids[4] = { "SLUS01051", "SLUS01100", "SLUS01101", "SLUS01102" };
   int i;
   for (i = 0; i < 4; i++) if (!strncmp(id, ids[i], 9)) return i + 1;
#ifdef KD_ANY_DISC
   return 1;
#else
   return 0;
#endif
}

/* a Java string into a C buffer (cut to fit) */
static const char *jstr(JNIEnv *e, jstring s, char *out, size_t n)
{
   const char *c = (*e)->GetStringUTFChars(e, s, NULL);
   snprintf(out, n, "%s", c ? c : "");
   if (c) (*e)->ReleaseStringUTFChars(e, s, c);
   return out;
}

#define J(name) Java_com_jack_koudelka_Native_##name

/* ================= the wide picture (0.25) =================
 * The game draws a fight past both edges of its picture, and the core keeps what falls there when it's told to
 * (core/wide/kd_wide.c). Which pictures those are is read from the game before every frame (RAM-MAP "Scenes"; A is
 * [0x800AF470]): its scene at A+0x368, whether it's loading at A+0x398 (1), the story scene's number at A+0x334.
 *   2, a fight: wide from the moment it has loaded. Up to there the room it began in fades out, and that is 4:3.
 *   0, the title and what opens from it, and the screen that waits for a disc; 5, GAME OVER and THE END; 4 with number
 *   22, the credits: flat screens. Their sides are black, or their own painting's.
 * Everything else is 4:3. So is a movie, whatever the scene: the core looks at the display for that.
 * Scenes change while the picture is black. From one flat screen to the next it stays wide while the new one loads, or the
 * border would come and go round a black picture. The title after a 4:3 picture waits in the core until there's something to
 * see (kd_wide_set): at power-on a black second of its scene comes before the opening movie. */
static int wide_kind(void)
{
   const uint8_t *ram = g_loaded ? (const uint8_t *)retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM) : NULL;
   uint32_t A, scene, number, load; int kind;
   if (!ram || g_wide_now <= 320) return KD_WIDE_OFF;
   memcpy(&A, ram + 0xAF470, 4);
   if ((A >> 21) != (0x80000000u >> 21) || (A & 3) || (A & 0x1FFFFF) + 0x39C > 0x200000) return KD_WIDE_OFF;
   A &= 0x1FFFFF;
   memcpy(&number, ram + A + 0x334, 4); memcpy(&scene, ram + A + 0x368, 4); memcpy(&load, ram + A + 0x398, 4);
   kind = scene == 2 ? KD_WIDE_FIGHT : scene == 0 ? KD_WIDE_TITLE : scene == 5 || (scene == 4 && number == 22) ? KD_WIDE_BLACK : KD_WIDE_OFF;
   if (load == 1 && (kind == KD_WIDE_FIGHT || g_wide_kind == KD_WIDE_OFF)) return KD_WIDE_OFF;
   return kind;
}
static void wide_frame(void) { g_wide_now = g_wide_cols; g_wide_kind = wide_kind(); kd_wide_set(g_wide_kind, g_wide_now); }

/* ================= rewind (0.14, as Symphony of the Night Dual 0.22's) =================
 * Every g_rw_every frames the core's state is taken. The newest is kept whole (g_rw_cur); each older one as the bytes that
 * differ from the one after it: runs of (bytes the same, bytes that differ, those bytes XORed), the lengths as varints.
 * Holding REWIND puts the newest difference back into g_rw_cur, loads that and runs one frame from it for the picture, with
 * no buttons (g_rw_stepping), so letting go carries on from there. The history is dropped, oldest first, past g_rw_budget
 * bytes. A load, a reset and a new game clear it; the memory card isn't part of it. All on the emulator thread.
 * From 0.25 the wide picture's sides come after the core's part (g_rw_core bytes): they're no part of a state, and a step
 * back would show the sides of the frame it was made from.
 * The game ignores a direction pressed again within two frames of letting it go, for as long as it's held (seen in the
 * driver with no rewind at all), so a walk held through REWIND would leave the leader standing: RW_REST more frames go
 * without buttons after it's let go. */
#define RW_CAP 16384
#define RW_REST 4
static int g_rw_on, g_rw_every = 2;
static volatile int g_rw_hold;
static size_t g_rw_budget = (size_t)64 << 20, g_rw_size, g_rw_core, g_rw_bytes, g_rw_scap;
static uint8_t *g_rw_cur, *g_rw_new, *g_rw_scratch;
static struct { uint8_t *d; size_t n; } g_rw_ring[RW_CAP];
static int g_rw_first, g_rw_n, g_rw_have, g_rw_count, g_rw_last = -1;
static int g_rw_us, g_rw_us_sum, g_rw_us_n, g_rw_us_mean;

static void rw_drop_oldest(void)
{
   g_rw_bytes -= g_rw_ring[g_rw_first].n;
   free(g_rw_ring[g_rw_first].d); g_rw_ring[g_rw_first].d = NULL;
   g_rw_first = (g_rw_first + 1) % RW_CAP; g_rw_n--;
}
static void rw_clear(void)
{
   while (g_rw_n) rw_drop_oldest();
   g_rw_first = 0; g_rw_bytes = 0; g_rw_have = 0; g_rw_count = 0; g_rw_stepping = 0; g_rw_rest = 0; g_rw_last = -1;
}
static void rw_free(void)
{
   rw_clear();
   free(g_rw_cur); free(g_rw_new); free(g_rw_scratch);
   g_rw_cur = g_rw_new = g_rw_scratch = NULL; g_rw_size = g_rw_scap = 0;
}
static size_t rw_put(uint8_t *o, size_t at, size_t v) { while (v >= 128) { o[at++] = (uint8_t)(v | 128); v >>= 7; } o[at++] = (uint8_t)v; return at; }
static size_t rw_get(const uint8_t **p) { size_t v = 0; int s = 0; uint8_t b; do { b = *(*p)++; v |= (size_t)(b & 127) << s; s += 7; } while (b & 128); return v; }
/* a against b, n bytes, into g_rw_scratch: its length, or (size_t)-1 when there's no memory for it */
static size_t rw_encode(const uint8_t *a, const uint8_t *b, size_t n)
{
   size_t i = 0, o = 0;
   while (i < n) {
      size_t z = i, e, same = 0, k;
      while (z + 8 <= n) { uint64_t x, y; memcpy(&x, a + z, 8); memcpy(&y, b + z, 8); if (x != y) break; z += 8; }
      while (z < n && a[z] == b[z]) z++;
      if (z == n) break;
      for (e = z + 1; e < n; e++) { if (a[e] != b[e]) same = 0; else if (++same == 3) { e -= 2; break; } }
      if (o + 20 + (e - z) > g_rw_scap) {
         size_t c = (o + 20 + (e - z)) * 2 + 65536; uint8_t *t = realloc(g_rw_scratch, c);
         if (!t) return (size_t)-1;
         g_rw_scratch = t; g_rw_scap = c;
      }
      o = rw_put(g_rw_scratch, o, z - i); o = rw_put(g_rw_scratch, o, e - z);
      for (k = z; k < e; k++) g_rw_scratch[o++] = a[k] ^ b[k];
      i = e;
   }
   return o;
}
static void rw_apply(uint8_t *s, const uint8_t *d, size_t n)
{
   const uint8_t *p = d, *end = d + n; size_t i = 0;
   while (p < end) { size_t l, k; i += rw_get(&p); l = rw_get(&p); for (k = 0; k < l; k++) s[i + k] ^= p[k]; p += l; i += l; }
}
/* after each frame: keeps a state every g_rw_every frames */
static void rw_take(void)
{
   struct timespec t0, t1;
   if (!g_rw_on || !g_loaded) return;
   if (g_rw_stepping) { g_rw_stepping = 0; g_rw_count = 0; return; }
   if (++g_rw_count < g_rw_every) return;
   g_rw_count = 0;
   clock_gettime(CLOCK_MONOTONIC, &t0);
   if (!g_rw_size) {
      size_t n = retro_serialize_size();
      if (!n) return;
      g_rw_core = n; n += KD_WIDE_KEPT;
      g_rw_cur = malloc(n); g_rw_new = malloc(n);
      if (!g_rw_cur || !g_rw_new) { free(g_rw_cur); free(g_rw_new); g_rw_cur = g_rw_new = NULL; return; }
      g_rw_size = n; g_rw_have = 0;
   }
   if (!retro_serialize(g_rw_new, g_rw_core)) return;
   kd_wide_keep(g_rw_new + g_rw_core);
   if (g_rw_have) {
      size_t n = rw_encode(g_rw_new, g_rw_cur, g_rw_size);
      uint8_t *d = n == (size_t)-1 ? NULL : malloc(n ? n : 1);
      int at;
      if (!d) { rw_clear(); return; }
      if (n) memcpy(d, g_rw_scratch, n);
      if (g_rw_n == RW_CAP) rw_drop_oldest();
      at = (g_rw_first + g_rw_n) % RW_CAP;
      g_rw_ring[at].d = d; g_rw_ring[at].n = n; g_rw_n++; g_rw_bytes += n;
      while (g_rw_bytes > g_rw_budget && g_rw_n) rw_drop_oldest();
   }
   { uint8_t *t = g_rw_cur; g_rw_cur = g_rw_new; g_rw_new = t; }
   g_rw_have = 1;
   clock_gettime(CLOCK_MONOTONIC, &t1);
   g_rw_us = (int)((t1.tv_sec - t0.tv_sec) * 1000000 + (t1.tv_nsec - t0.tv_nsec) / 1000);
   g_rw_us_sum += g_rw_us;
   if (++g_rw_us_n == 60) { g_rw_us_mean = g_rw_us_sum / 60; g_rw_us_sum = 0; g_rw_us_n = 0; }
}
/* one step back: 1 stepped, 0 already at the oldest (loaded again, so the picture holds still), -1 nothing kept */
static int rw_step(void)
{
   int r = 0;
   if (!g_rw_on || !g_loaded || !g_rw_have) return -1;
   if (g_rw_n) {
      int at = (g_rw_first + g_rw_n - 1) % RW_CAP;
      rw_apply(g_rw_cur, g_rw_ring[at].d, g_rw_ring[at].n);
      g_rw_bytes -= g_rw_ring[at].n; free(g_rw_ring[at].d); g_rw_ring[at].d = NULL; g_rw_n--;
      r = 1;
   }
   if (!retro_unserialize(g_rw_cur, g_rw_core)) { rw_clear(); return -1; }
   wide_frame(); kd_wide_back(g_rw_cur + g_rw_core);
   g_rw_stepping = 1; g_rw_count = 0; g_rw_rest = RW_REST;
   return r;
}

/* ================= JNI (Native.java) ================= */

/* ---- rewind ----
 * rewind: on or off, a state every `every` frames, at most `mb` MB of history (Java calls it on the emulator thread).
 * rewindHold: the button is held. rewindInfo, 10 ints: states to go back through, the history in KB, a state's bytes, the
 * last take in us, 60 takes' mean, a difference's mean bytes, the budget in MB, on, the last step (1, 0, -1), 0. */
JNIEXPORT void JNICALL J(rewind)(JNIEnv *e, jclass c, jboolean on, jint every, jint mb)
{
   g_rw_every = every < 1 ? 1 : every > 4 ? 4 : every;
   g_rw_budget = (size_t)(mb < 4 ? 4 : mb > 512 ? 512 : mb) << 20;
   if (!!on != g_rw_on) { g_rw_on = !!on; rw_free(); }
   if (!on) g_rw_hold = 0;
}
JNIEXPORT void JNICALL J(rewindHold)(JNIEnv *e, jclass c, jboolean held) { g_rw_hold = held && g_rw_on; if (held) g_rw_last = 1; }
JNIEXPORT void JNICALL J(rewindInfo)(JNIEnv *e, jclass c, jintArray out)
{
   jint v[10] = { g_rw_n, (jint)(g_rw_bytes >> 10), (jint)g_rw_size, g_rw_us, g_rw_us_mean, g_rw_n ? (jint)(g_rw_bytes / (size_t)g_rw_n) : 0,
                  (jint)(g_rw_budget >> 20), g_rw_on, g_rw_last, 0 };
   jint n = (*e)->GetArrayLength(e, out);
   (*e)->SetIntArrayRegion(e, out, 0, n < 10 ? n : 10, v);
}

/* ---- the wide picture ----
 * setWide: how many of the game's columns there's room for beside each other (320 to 432, even), 0 for WIDESCREEN off. It
 * counts from the next frame on. */
JNIEXPORT void JNICALL J(setWide)(JNIEnv *e, jclass c, jint columns)
{
   g_wide_cols = columns <= 320 ? 0 : columns > KD_WIDE_MAX ? KD_WIDE_MAX : columns & ~1;
}

/* ---- start-up and core options ---- */
JNIEXPORT void JNICALL J(init)(JNIEnv *e, jclass c, jstring sys, jstring save)
{
   jstr(e, sys, g_sys_dir, sizeof(g_sys_dir));
   jstr(e, save, g_save_dir, sizeof(g_save_dir));
   if (g_inited) return;
   W("starting the core (init)");
   retro_set_environment(env_cb);
   retro_set_video_refresh(video_cb);
   retro_set_audio_sample(audio_cb);
   retro_set_audio_sample_batch(audio_batch_cb);
   retro_set_input_poll(input_poll_cb);
   retro_set_input_state(input_state_cb);
   retro_init();
   g_inited = 1;
   W("idle after the core started");
   LOGI("core initialised, sys=%s save=%s", g_sys_dir, g_save_dir);
}

JNIEXPORT void JNICALL J(setVariable)(JNIEnv *e, jclass c, jstring k, jstring v)
{
   char key[64], val[64]; int i;
   jstr(e, k, key, sizeof(key)); jstr(e, v, val, sizeof(val));
   pthread_mutex_lock(&g_var_lock);
   for (i = 0; i < g_var_count; i++) if (!strcmp(g_var_key[i], key)) break;
   if (i == g_var_count && g_var_count < MAX_VARS) g_var_count++;
   if (i < MAX_VARS) { strcpy(g_var_key[i], key); strcpy(g_var_val[i], val); g_var_dirty = 1; }
   pthread_mutex_unlock(&g_var_lock);
}

/* The core's own retro_unload_game does nothing: the disc's file stays open until the next game is loaded. On an SD card
 * that goes out that's a file still open there, and Android ends the app for it (0.19: cardsig.c, CardWatch.java). So the
 * disc is taken out of the drive first, the way a frontend does it: the place after the last disc. */
static void unload_game(void)
{
   if (g_disk_have && g_disk.set_image_index && g_disk.get_num_images) g_disk.set_image_index(g_disk.get_num_images());
   retro_unload_game();
}

/* ---- loading a game and the pad type ----
 * loadGame also loads the memory card file: a file that isn't a formatted card is kept aside as .bad-<time> and a
 * fresh card is used (cardStatus tells Java which happened). From 0.14 it refuses a disc that isn't Koudelka's before the
 * card is touched (cardStatus 4, badDisc its ID), and a card that's there but can't be read (3). */
JNIEXPORT jboolean JNICALL J(loadGame)(JNIEnv *e, jclass c, jstring jpath, jstring jsrm, jint padType)
{
   char path[600]; struct retro_game_info gi; void *sram; size_t sz;
   jstr(e, jpath, path, sizeof(path));
   jstr(e, jsrm, g_srm_path, sizeof(g_srm_path));
   memset(&gi, 0, sizeof(gi)); gi.path = path;
   g_card_status = CARD_NEW; g_bad_id[0] = 0;
   W("loading the disc (retro_load_game)");
   if (!retro_load_game(&gi)) { unload_game(); W("idle: the disc didn't load"); LOGE("load failed: %s", path); return JNI_FALSE; }
   if (!our_disc(CdromId)) {
      snprintf(g_bad_id, sizeof(g_bad_id), "%s", CdromId);
      LOGE("not a Koudelka disc: %s (%s)", CdromId, path);
      unload_game();
      g_scratch = NULL; g_card_status = WRONG_DISC;
      W("idle: the disc isn't Koudelka's");
      return JNI_FALSE;
   }
   retro_get_system_av_info(&g_av);
   /* padType: 0 = standard, 1 = analog (dual analog), 2 = DualShock */
   {
      unsigned dev = padType == 2 ? RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_ANALOG, 1)
                   : padType == 1 ? RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_ANALOG, 0)
                   : RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_JOYPAD, 0);
      retro_set_controller_port_device(0, dev);
      retro_set_controller_port_device(1, RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_JOYPAD, 0));
   }
   sram = retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
   sz = retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);
   if (sram && sz == MCD_BYTES && g_srm_path[0]) {
      W("reading the memory card");
      g_card_status = read_card(g_srm_path, sram);
      if (g_card_status == CARD_IO_ERROR) {
         unload_game();
         g_scratch = NULL;
         W("idle: the memory card couldn't be read");
         return JNI_FALSE;
      }
   }
   g_loaded = 1;
   rw_free();
   kd_wide_clear();
   kd_ra_live(1);
   W("between frames");
   LOGI("loaded %s id=%s fps=%f", path, CdromId, g_av.timing.fps);
   return JNI_TRUE;
}

/* the ID of the disc loadGame refused (cardStatus 4), or "" */
JNIEXPORT jstring JNICALL J(badDisc)(JNIEnv *e, jclass c)
{
   char id[10]; int i;
   snprintf(id, sizeof(id), "%s", g_bad_id);
   for (i = 0; id[i]; i++) if ((unsigned char)id[i] < 0x20 || (unsigned char)id[i] > 0x7e) id[i] = '?';
   return (*e)->NewStringUTF(e, id);
}

JNIEXPORT void JNICALL J(setPadType)(JNIEnv *e, jclass c, jint padType)
{
   unsigned dev = padType == 2 ? RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_ANALOG, 1)
                : padType == 1 ? RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_ANALOG, 0)
                : RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_JOYPAD, 0);
   if (g_loaded) retro_set_controller_port_device(0, dev);
}

/* ---- the diagnostics report ----
 * A plain-text report of what the emulator sees (MainActivity.diagnosticsReport), with Koudelka's root pointers
 * (RAM-MAP.md "Pointer paths"). */
JNIEXPORT jstring JNICALL J(diagnostics)(JNIEnv *e, jclass c)
{
   static char out[12000];
   size_t o = 0; int i;
   uint8_t *ram = g_loaded ? (uint8_t *)retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM) : NULL;
   uint8_t *card = g_loaded ? (uint8_t *)retro_get_memory_data(RETRO_MEMORY_SAVE_RAM) : NULL;
#define P(...) do { if (o < sizeof(out)) o += snprintf(out + o, sizeof(out) - o, __VA_ARGS__); } while (0)
   P("loaded %d  game %s  cheats %d  wide %d columns, kind %d\n", g_loaded, g_loaded ? CdromId : "-", g_cheats_set, g_wide_cols, g_wide_kind);
   if (ram) {
      /* A = [0x800AF470] (scene at A+0x368: 1 field, 2 battle), G = [0x800B4DD0] */
      uint32_t A, G, scene = 0;
      memcpy(&A, ram + 0xAF470, 4); memcpy(&G, ram + 0xB4DD0, 4);
      if ((A >> 21) == (0x80000000u >> 21) && (A & 0x1FFFFF) + 0x36C <= 0x200000) memcpy(&scene, ram + (A & 0x1FFFFF) + 0x368, 4);
      P("koudelka: A %08x scene %u G %08x\n", A, scene, G);
   }
   if (card) {
      int used = 0, x = 0;
      for (i = 0; i < 127; i++) x ^= card[i];
      P("card: status %d size %u hdr %c%c chk %02x/%02x formatted %d |", g_card_status, (unsigned)retro_get_memory_size(RETRO_MEMORY_SAVE_RAM),
        card[0] >= 32 ? card[0] : '?', card[1] >= 32 ? card[1] : '?', card[127], x, card_formatted(card));
      for (i = 1; i < 16; i++) {
         const uint8_t *d = card + i * 128;
         if ((d[0] & 0xF0) == 0x50) { used++; P(" %d:%02x %.20s", i, d[0], (const char *)d + 10); }
         else if (d[0] != 0xA0) P(" %d:%02x", i, d[0]);
      }
      P(" | used %d\n", used);
   }
   P("core log:\n");
   pthread_mutex_lock(&g_log_lock);
   for (i = g_loghead > LOGRING ? g_loghead - LOGRING : 0; i < g_loghead; i++) P("  %s\n", g_logring[i % LOGRING]);
   pthread_mutex_unlock(&g_log_lock);
#undef P
   for (i = 0; out[i]; i++) if (out[i] != '\n' && ((unsigned char)out[i] < 0x20 || (unsigned char)out[i] > 0x7e)) out[i] = '?';   /* JNI wants plain text */
   return (*e)->NewStringUTF(e, out);
}

/* ---- running a frame, timing, picture and sound ----
 * runFrame clears the cards' "new card" flag first (see McdFlag above), runs one frame, then RetroAchievements'
 * check. With REWIND held it steps back first and runs the frame from there; else the frame may be kept for it.
 * Before the frame the core is told whether it's one of the wide ones. */
JNIEXPORT void JNICALL J(runFrame)(JNIEnv *e, jclass c)
{
   if (!g_loaded) return;
   if (g_rw_hold) { W("a REWIND step (loading the state a moment back)"); g_rw_last = rw_step(); }
   McdFlag[0] &= ~8; McdFlag[1] &= ~8;
   wide_frame();
   W("running a frame (the core)");
   retro_run();
   if (g_rw_rest && !g_rw_stepping) g_rw_rest--;
   crashlog_frame();
   W("running a frame: RetroAchievements (kd_ra_frame)");
   kd_ra_frame();
   W("keeping a REWIND state (rw_take)");
   rw_take();
   W("between frames");
}

/* RetroAchievements' view of the game's memory (ra.c reads it only inside kd_ra_frame, on this thread) */
const uint8_t *kd_mem_ram(void) { return g_loaded ? (const uint8_t *)retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM) : NULL; }
const uint8_t *kd_mem_scratch(void) { return g_loaded ? g_scratch : NULL; }

JNIEXPORT jdouble JNICALL J(fps)(JNIEnv *e, jclass c) { return g_av.timing.fps > 1 ? g_av.timing.fps : 59.94; }
JNIEXPORT jdouble JNICALL J(sampleRate)(JNIEnv *e, jclass c) { return g_av.timing.sample_rate > 1 ? g_av.timing.sample_rate : 44100; }
/* the core's shape (4:3) */
JNIEXPORT jfloat JNICALL J(aspect)(JNIEnv *e, jclass c)
{
   return g_av.geometry.aspect_ratio > 0 ? g_av.geometry.aspect_ratio : 4.0f / 3.0f;
}

/* Copies the newest frame into a direct ByteBuffer if it changed since lastSeq.
 * Returns packed (w << 16 | h), or 0 if nothing new. seqOut: its number, and if there's a second place, how many of its
 * columns are beside the game's own 320 (0: an ordinary picture, 4:3 whatever its size). */
JNIEXPORT jint JNICALL J(copyFrame)(JNIEnv *e, jclass c, jobject buf, jint lastSeq, jintArray seqOut)
{
   uint16_t *dst = (*e)->GetDirectBufferAddress(e, buf);
   jlong cap = (*e)->GetDirectBufferCapacity(e, buf);
   jint r = 0, seq, wide;
   if (!dst) return 0;
   pthread_mutex_lock(&g_fb_lock);
   seq = g_fb_seq; wide = g_fb_wide;
   if (seq != lastSeq && g_fb_w && (jlong)g_fb_w * g_fb_h * 2 <= cap) {
      memcpy(dst, g_fb, (size_t)g_fb_w * g_fb_h * 2);
      r = (g_fb_w << 16) | g_fb_h;
   }
   pthread_mutex_unlock(&g_fb_lock);
   (*e)->SetIntArrayRegion(e, seqOut, 0, 1, &seq);
   if ((*e)->GetArrayLength(e, seqOut) > 1) (*e)->SetIntArrayRegion(e, seqOut, 1, 1, &wide);
   return r;
}

JNIEXPORT jint JNICALL J(readAudio)(JNIEnv *e, jclass c, jshortArray out)
{
   jint max = (*e)->GetArrayLength(e, out) / 2, n = 0;
   jshort *o = (*e)->GetShortArrayElements(e, out, NULL);
   pthread_mutex_lock(&g_ar_lock);
   while (n < max && g_ar_r != g_ar_w) {
      o[n * 2] = g_ar[g_ar_r * 2]; o[n * 2 + 1] = g_ar[g_ar_r * 2 + 1];
      g_ar_r = (g_ar_r + 1) % AR_FRAMES; n++;
   }
   pthread_mutex_unlock(&g_ar_lock);
   (*e)->ReleaseShortArrayElements(e, out, o, 0);
   return n * 2;
}

JNIEXPORT jint JNICALL J(audioQueued)(JNIEnv *e, jclass c)
{
   int w = g_ar_w, r = g_ar_r;
   return (w - r + AR_FRAMES) % AR_FRAMES;
}

/* ---- input (ports 0 and 1) ---- */
JNIEXPORT void JNICALL J(setButtons)(JNIEnv *e, jclass c, jint port, jint mask) { if (port >= 0 && port < 2) g_btn[port] = (uint32_t)mask; }
JNIEXPORT void JNICALL J(setAxes)(JNIEnv *e, jclass c, jint port, jint lx, jint ly, jint rx, jint ry)
{
   if (port < 0 || port > 1) return;
   g_axis[port][0] = lx; g_axis[port][1] = ly; g_axis[port][2] = rx; g_axis[port][3] = ry;
}
JNIEXPORT void JNICALL J(setStickDpad)(JNIEnv *e, jclass c, jboolean on, jint thresh) { g_stick_dpad = on; g_stick_dpad_thresh = thresh; }

/* ---- RAM for Link, the disc's ID, the core's messages ----
 * Link reads and writes main RAM by its PS1 address (any of the three mirrors). */
static uint8_t *ram_ptr(uint32_t addr, uint32_t len)
{
   uint8_t *ram = retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
   uint32_t a;
   if (!ram || !g_loaded) return NULL;
   /* KUSEG / KSEG0 / KSEG1 mirrors of the 2MB main RAM */
   a = addr & 0x1FFFFFFF;
   if (a >= 0x00800000) return NULL;
   a &= 0x1FFFFF;
   if (a + len > 0x200000) return NULL;
   return ram + a;
}

JNIEXPORT jbyteArray JNICALL J(readRam)(JNIEnv *e, jclass c, jint addr, jint len)
{
   uint8_t *p; jbyteArray out;
   if (len <= 0 || len > 0x200000) return NULL;
   p = ram_ptr((uint32_t)addr, (uint32_t)len);
   if (!p) return NULL;
   out = (*e)->NewByteArray(e, len);
   (*e)->SetByteArrayRegion(e, out, 0, len, (const jbyte *)p);
   return out;
}

JNIEXPORT jboolean JNICALL J(writeRam)(JNIEnv *e, jclass c, jint addr, jbyteArray data)
{
   jint len = (*e)->GetArrayLength(e, data);
   uint8_t *p = ram_ptr((uint32_t)addr, (uint32_t)len);
   if (!p) return JNI_FALSE;
   (*e)->GetByteArrayRegion(e, data, 0, len, (jbyte *)p);
   return JNI_TRUE;
}

JNIEXPORT jstring JNICALL J(gameId)(JNIEnv *e, jclass c) { return (*e)->NewStringUTF(e, CdromId); }
JNIEXPORT jstring JNICALL J(gameLabel)(JNIEnv *e, jclass c) { return (*e)->NewStringUTF(e, CdromLabel); }

/* the core's newest on-screen message, if it's newer than the one Java last saw (seq) */
JNIEXPORT jstring JNICALL J(pollMessage)(JNIEnv *e, jclass c, jintArray seqInOut)
{
   jint seq; (*e)->GetIntArrayRegion(e, seqInOut, 0, 1, &seq);
   if (seq == g_msg_seq) return NULL;
   seq = g_msg_seq; (*e)->SetIntArrayRegion(e, seqInOut, 0, 1, &seq);
   return (*e)->NewStringUTF(e, g_msg);
}

/* ---- memory card and save states ----
 * Save states are the core's own serialization; two saves at the same frame differ in one byte (a counter the core
 * bumps on every save). */
JNIEXPORT jboolean JNICALL J(saveMemcard)(JNIEnv *e, jclass c)
{
   void *sram = retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
   size_t sz = retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);
   if (!g_loaded || !sram || !sz || !g_srm_path[0]) return JNI_FALSE;
   return save_file(g_srm_path, sram, sz) ? JNI_TRUE : JNI_FALSE;
}

/* cheap change detector so Java only writes the card when it changed */
JNIEXPORT jlong JNICALL J(memcardHash)(JNIEnv *e, jclass c)
{
   const uint8_t *p = retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
   size_t sz = retro_get_memory_size(RETRO_MEMORY_SAVE_RAM), i;
   uint64_t h = 1469598103934665603ULL;
   if (!g_loaded || !p) return 0;
   for (i = 0; i < sz; i++) { h ^= p[i]; h *= 1099511628211ULL; }
   return (jlong)h;
}

JNIEXPORT jboolean JNICALL J(saveState)(JNIEnv *e, jclass c, jstring jpath)
{
   char path[600]; size_t sz; void *buf; jboolean ok = JNI_FALSE;
   if (!g_loaded) return JNI_FALSE;
   jstr(e, jpath, path, sizeof(path));
   sz = retro_serialize_size();
   if (!sz || !(buf = malloc(sz))) return JNI_FALSE;
   W("saving a state");
   if (retro_serialize(buf, sz) && save_file(path, buf, sz)) ok = JNI_TRUE;
   free(buf);
   if (ok) kd_ra_state_saved(path);   /* RetroAchievements' progress beside it, "<state>.ra" */
   W("between frames");
   return ok;
}

/* The state as bytes, so a save can be written to disk off the emulator thread (the safety save while playing):
 * serializing takes a few ms, writing 4 MB to storage much longer. NULL if there is no game or no memory. */
JNIEXPORT jbyteArray JNICALL J(stateBytes)(JNIEnv *e, jclass c)
{
   size_t sz; void *buf; jbyteArray out = NULL;
   if (!g_loaded) return NULL;
   sz = retro_serialize_size();
   if (!sz || !(buf = malloc(sz))) return NULL;
   W("saving a state (bytes for the safety save)");
   if (retro_serialize(buf, sz) && (out = (*e)->NewByteArray(e, (jsize)sz)) != NULL)
      (*e)->SetByteArrayRegion(e, out, 0, (jsize)sz, (const jbyte *)buf);
   free(buf);
   W("between frames");
   return out;
}

/* A whole state of this core, or RetroArch's own file of one (16 bytes more in front). The core trusts what it's given: a file cut short loaded
 * as far as it went and played on with nonsense, and of one that isn't a state it prints everything up to the first zero into 512 bytes
 * (LoadState's SysPrintf), which took the app down (0.14, found by tests/app). Its version the core checks itself. */
static int whole_state(const uint8_t *b, size_t n, size_t need)
{
   if (n < 64 || !memchr(b, 0, 64)) return 0;
   if (!memcmp(b, "RASTATE", 7)) { b += 16; n -= 16; }
   return n >= need && !memcmp(b, "STv4 PCSX", 9);
}

/* the same of a file, asked before a game is closed for it (MainActivity.loadInto, startFromSlot); needs no game */
JNIEXPORT jboolean JNICALL J(wholeState)(JNIEnv *e, jclass c, jstring jpath)
{
   char path[600]; uint8_t b[64]; FILE *f; long n; int ok;
   jstr(e, jpath, path, sizeof(path));
   f = fopen(path, "rb");
   if (!f) return JNI_FALSE;
   ok = fread(b, 1, sizeof(b), f) == sizeof(b) && !fseek(f, 0, SEEK_END) && (n = ftell(f)) > 0 && whole_state(b, (size_t)n, retro_serialize_size());
   fclose(f);
   return ok ? JNI_TRUE : JNI_FALSE;
}

/* loads a state (and, if it was saved on another disc, the core switches to it: by its place in the list, so the list must
 * have the discs in the places they had, MainActivity.discPlaces). Rewind starts again from here. */
JNIEXPORT jboolean JNICALL J(loadState)(JNIEnv *e, jclass c, jstring jpath)
{
   char path[600]; size_t sz; void *buf; FILE *f; long fl; jboolean ok = JNI_FALSE;
   if (!g_loaded) return JNI_FALSE;
   jstr(e, jpath, path, sizeof(path));
   f = fopen(path, "rb");
   if (!f) return JNI_FALSE;
   W("loading a state");
   fseek(f, 0, SEEK_END); fl = ftell(f); fseek(f, 0, SEEK_SET);
   sz = retro_serialize_size();
   if (fl > 0 && (size_t)fl <= sz + 4096 && (buf = calloc(1, sz > (size_t)fl ? sz : (size_t)fl))) {
      if (fread(buf, 1, fl, f) == (size_t)fl && whole_state(buf, (size_t)fl, sz) && retro_unserialize(buf, fl)) ok = JNI_TRUE;
      free(buf);
   }
   fclose(f);
   if (ok) { rw_clear(); kd_wide_clear(); kd_ra_state_loaded(path); }   /* its RetroAchievements progress, or every count starts again */
   W("between frames");
   return ok;
}

/* ---- reset and GameShark codes (mods) ---- */
JNIEXPORT void JNICALL J(reset)(JNIEnv *e, jclass c) { if (g_loaded) { W("restarting the disc (retro_reset)"); retro_reset(); rw_clear(); kd_wide_clear(); kd_ra_reset(); W("between frames"); } }

JNIEXPORT void JNICALL J(setCheat)(JNIEnv *e, jclass c, jint index, jboolean enabled, jstring code)
{
   char buf[2048];
   if (!g_loaded) return;
   jstr(e, code, buf, sizeof(buf));
   retro_cheat_set((unsigned)index, enabled, buf);
   if (index + 1 > g_cheats_set) g_cheats_set = index + 1;
}
JNIEXPORT void JNICALL J(clearCheats)(JNIEnv *e, jclass c) { if (g_loaded) retro_cheat_reset(); g_cheats_set = 0; }

/* ---- discs ----
 * The boot disc is image 0; the other disc is queued with appendDisc and swapped in with setDisc (Pause > DISC).
 * Switching clears CdromId; only a game load sets it again. */
JNIEXPORT jint JNICALL J(discCount)(JNIEnv *e, jclass c) { return g_disk_have && g_disk.get_num_images ? (jint)g_disk.get_num_images() : 0; }
JNIEXPORT jint JNICALL J(discIndex)(JNIEnv *e, jclass c) { return g_disk_have && g_disk.get_image_index ? (jint)g_disk.get_image_index() : 0; }

JNIEXPORT jboolean JNICALL J(setDisc)(JNIEnv *e, jclass c, jint idx)
{
   bool ok;
   if (!g_disk_have || !g_disk.set_eject_state || !g_disk.set_image_index) return JNI_FALSE;
   g_disk.set_eject_state(true);
   ok = g_disk.set_image_index((unsigned)idx);
   g_disk.set_eject_state(false);
   return ok ? JNI_TRUE : JNI_FALSE;
}

/* Adds a disc image (e.g. disc 2) and switches to it. */
JNIEXPORT jboolean JNICALL J(addDisc)(JNIEnv *e, jclass c, jstring jpath)
{
   char path[600]; struct retro_game_info gi; unsigned idx; bool ok;
   if (!g_disk_have || !g_disk.add_image_index || !g_disk.replace_image_index) return JNI_FALSE;
   jstr(e, jpath, path, sizeof(path));
   memset(&gi, 0, sizeof(gi)); gi.path = path;
   g_disk.set_eject_state(true);
   idx = g_disk.get_num_images();
   ok = g_disk.add_image_index() && g_disk.replace_image_index(idx, &gi) && g_disk.set_image_index(idx);
   g_disk.set_eject_state(false);
   return ok ? JNI_TRUE : JNI_FALSE;
}

/* Queues another disc image (e.g. disc 2) without inserting it. Returns its index or -1. */
JNIEXPORT jint JNICALL J(appendDisc)(JNIEnv *e, jclass c, jstring jpath)
{
   char path[600]; struct retro_game_info gi; unsigned idx;
   if (!g_disk_have || !g_disk.add_image_index || !g_disk.replace_image_index || !g_disk.get_num_images) return -1;
   jstr(e, jpath, path, sizeof(path));
   memset(&gi, 0, sizeof(gi)); gi.path = path;
   idx = g_disk.get_num_images();
   if (!g_disk.add_image_index() || !g_disk.replace_image_index(idx, &gi)) return -1;
   return (jint)idx;
}

/* ---- analog mode, card status, the live memory card ---- */
/* Puts port 1 in DualShock analog mode (on) or digital mode (tests/drive.c's "analog"). */
JNIEXPORT void JNICALL J(setAnalogMode)(JNIEnv *e, jclass c, jboolean on)
{
   int r;
   if (!g_loaded) return;
   r = padToggleAnalog(0);
   if ((r != 0) != (on != 0)) padToggleAnalog(0);
}

JNIEXPORT jint JNICALL J(cardStatus)(JNIEnv *e, jclass c) { return g_card_status; }

/* the live memory card (card 1) while a game is loaded */
JNIEXPORT jbyteArray JNICALL J(readMemcard)(JNIEnv *e, jclass c)
{
   void *sram = retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
   jbyteArray out;
   if (!g_loaded || !sram || retro_get_memory_size(RETRO_MEMORY_SAVE_RAM) != MCD_BYTES) return NULL;
   out = (*e)->NewByteArray(e, MCD_BYTES);
   (*e)->SetByteArrayRegion(e, out, 0, MCD_BYTES, (const jbyte *)sram);
   return out;
}

JNIEXPORT jboolean JNICALL J(writeMemcard)(JNIEnv *e, jclass c, jbyteArray data)
{
   void *sram = retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
   if (!g_loaded || !sram || (*e)->GetArrayLength(e, data) != MCD_BYTES) return JNI_FALSE;
   (*e)->GetByteArrayRegion(e, data, 0, MCD_BYTES, (jbyte *)sram);
   return save_file(g_srm_path, sram, MCD_BYTES) ? JNI_TRUE : JNI_FALSE;
}

/* ---- unloading: save the card, then unload the disc ---- */
JNIEXPORT void JNICALL J(unload)(JNIEnv *e, jclass c)
{
   if (!g_loaded) return;
   W("saving the memory card (unload)");
   J(saveMemcard)(e, c);
   kd_ra_live(0);
   rw_free();
   W("unloading the disc");
   unload_game();
   g_loaded = 0;
   g_scratch = NULL;
   W("idle, no disc");
}
