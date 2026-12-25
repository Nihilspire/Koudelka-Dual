/* The memory card's and the states' file writes when the storage lets them down (psxlink.c's save_file and read_card, 0.14):
 * a write, a flush, a sync, a close or a rename that fails must leave the old file whole and nothing half made beside it,
 * and a card that can't be read to its end must never be replaced by a new one. tests/card/run.sh builds and runs it. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <errno.h>
#include <unistd.h>
#include <sys/stat.h>
#include <dirent.h>
#include <time.h>
#include <jni.h>
int __android_log_vprint(int p, const char *t, const char *f, va_list ap) { return 0; }
int __android_log_print(int p, const char *t, const char *f, ...) { return 0; }

/* psxlink.c's own calls go through these: the one named in `broken` fails */
static const char *broken = "";
static int calls_sync;
static size_t t_fwrite(const void *b, size_t s, size_t n, FILE *f) { if (!strcmp(broken, "write")) { errno = ENOSPC; return fwrite(b, s, n / 2, f); } return fwrite(b, s, n, f); }
static int t_fflush(FILE *f) { if (!strcmp(broken, "flush")) { errno = ENOSPC; return EOF; } return fflush(f); }
static int t_fsync(int fd) { calls_sync++; if (!strcmp(broken, "sync")) { errno = EIO; return -1; } return fsync(fd); }
static int t_fclose(FILE *f) { int r = fclose(f); if (!strcmp(broken, "close")) { errno = EIO; return EOF; } return r; }
static int t_rename(const char *a, const char *b) { if (!strcmp(broken, "rename")) { errno = EACCES; return -1; } return rename(a, b); }
static size_t t_fread(void *b, size_t s, size_t n, FILE *f) { return !strcmp(broken, "read") ? fread(b, s, n / 3, f) : fread(b, s, n, f); }
static int t_ferror(FILE *f) { return !strcmp(broken, "read") ? 1 : ferror(f); }
#define fwrite t_fwrite
#define fflush t_fflush
#define fsync t_fsync
#define fclose t_fclose
#define rename t_rename
#define fread t_fread
#undef ferror
#define ferror t_ferror
#include "../../app/jni/psxlink.c"
#undef fwrite
#undef fflush
#undef fsync
#undef fclose
#undef rename
#undef fread
#undef ferror

static int ok, no;
static void check(const char *n, int c) { if (c) ok++; else no++; printf("%s %s\n", c ? "PASS" : "FAIL", n); }
static char dir[] = "/tmp/kd-cardtest-XXXXXX";
static uint8_t card[MCD_BYTES], other[MCD_BYTES], got[MCD_BYTES + 8], live[MCD_BYTES];
static long slurp(const char *p, uint8_t *b, size_t n) { FILE *f = fopen(p, "rb"); long r; if (!f) return -1; r = (long)fread(b, 1, n, f); fclose(f); return r; }
static int files(void) { int n = 0; DIR *d = opendir(dir); struct dirent *e; while ((e = readdir(d))) if (e->d_name[0] != '.') n++; closedir(d); return n; }
static int has(const char *p, const uint8_t *b) { return slurp(p, got, sizeof got) == MCD_BYTES && !memcmp(got, b, MCD_BYTES); }

int main(void)
{
   static const char *const ways[] = { "write", "flush", "sync", "close", "rename" };
   char p[128], q[128], t[160]; int i, st; FILE *f;
   if (!mkdtemp(dir)) return 2;
   snprintf(p, sizeof p, "%s/card.srm", dir); snprintf(q, sizeof q, "%s/new.srm", dir);
   format_card(card); for (i = 8192; i < MCD_BYTES; i++) card[i] = (uint8_t)(i * 7);
   memcpy(other, card, sizeof other); for (i = 8192; i < MCD_BYTES; i++) other[i] ^= 0x5A;

   check("a card is written whole", save_file(p, card, MCD_BYTES) && has(p, card) && files() == 1);
   check("and sent to the storage before it takes the old one's place", calls_sync == 1);
   for (i = 0; i < 5; i++) {
      int r, n;
      broken = ways[i];
      r = save_file(p, other, MCD_BYTES); n = save_file(q, other, MCD_BYTES);
      broken = "";
      snprintf(t, sizeof t, "a %s that fails: it says so, the old card stays whole, nothing half made is left", ways[i]);
      check(t, !r && has(p, card) && files() == 1);
      snprintf(t, sizeof t, "a %s that fails with no old card: no card appears", ways[i]);
      check(t, !n && access(q, F_OK));
   }
   check("after all that it writes again", save_file(p, other, MCD_BYTES) && has(p, other) && files() == 1);
   check("a folder that isn't there: it says so", !save_file("/tmp/kd-no-such-folder/x/card.srm", card, MCD_BYTES));

   memset(live, 0, sizeof live);
   check("a card is read", read_card(p, live) == CARD_OK && !memcmp(live, other, MCD_BYTES));
   memset(live, 0x33, sizeof live); broken = "read"; st = read_card(p, live); broken = "";
   check("a read that breaks off: refused, the file as it was, nothing set aside, the live card untouched",
         st == CARD_IO_ERROR && has(p, other) && files() == 1 && live[0] == 0x33 && live[MCD_BYTES - 1] == 0x33);
   broken = "close"; st = read_card(p, live); broken = "";
   check("a close that fails after a read counts as a failed read", st == CARD_IO_ERROR && has(p, other) && files() == 1);
   f = fopen(p, "wb"); fwrite(card, 1, 5000, f); fclose(f);
   broken = "rename"; st = read_card(p, live); broken = "";
   check("half a card that can't be set aside: refused, and not written over", st == CARD_IO_ERROR && slurp(p, got, sizeof got) == 5000 && files() == 1);
   st = read_card(p, live);
   check("half a card that can: set aside, a new one in its place", st == CARD_INVALID && files() == 2 && card_formatted(live) && has(p, live));
   memset(live, 0, sizeof live);
   check("no file: a new card in memory, no file made", read_card(q, live) == CARD_NEW && card_formatted(live) && access(q, F_OK));
   { int free_ = 0, sum = 1, k, x; for (k = 1; k < 16; k++) if (live[k * 128] == 0xA0) free_++;
     for (k = 0; k < 16; k++) { for (x = 0, i = 0; i < 127; i++) x ^= live[k * 128 + i]; if (x != live[k * 128 + 127]) sum = 0; }
     check("the new card: 15 free blocks and every frame's checksum right", free_ == 15 && sum); }

   snprintf(t, sizeof t, "rm -r '%s'", dir); if (system(t)) puts("the test's folder stays");
   printf("%s: %d passed, %d failed\n", no ? "FAIL" : "ALL PASS", ok, no);
   return no != 0;
}
