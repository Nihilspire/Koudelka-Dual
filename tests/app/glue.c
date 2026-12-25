/* tests/app: what libkoudelkalink.so asks of Android on the PC. Its log goes to stderr with KD_LOG set. crashlog.c stays out: its signal handlers
 * would take the PC's Java down (it has its own use for SIGSEGV); tests/crash covers it. */
#include <jni.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include "psxlink.c"            /* the app's, whole: what it keeps for the core is read below (build.sh leaves it off its own list) */

int __android_log_vprint(int prio, const char *tag, const char *fmt, va_list ap) {
    if (!getenv("KD_LOG") && prio < 6) return 0;
    char b[2048];
    vsnprintf(b, sizeof b, fmt, ap);
    fprintf(stderr, "[%s] %s\n", tag, b);
    return 0;
}
int __android_log_print(int prio, const char *tag, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    __android_log_vprint(prio, tag, fmt, ap);
    va_end(ap);
    return 0;
}
/* what the game's first pad is told now: its buttons, then the two sticks */
JNIEXPORT jintArray JNICALL Java_fake_Server_pad(JNIEnv *e, jclass c) {
    jint v[5] = { (jint)g_btn[0], g_axis[0][0], g_axis[0][1], g_axis[0][2], g_axis[0][3] };
    jintArray a = (*e)->NewIntArray(e, 5);
    (void)c;
    (*e)->SetIntArrayRegion(e, a, 0, 5, v);
    return a;
}
JNIEXPORT void JNICALL Java_com_jack_koudelka_Native_crashInstall(JNIEnv *e, jclass c, jstring path) { (void)e; (void)c; (void)path; }
