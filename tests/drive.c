/* Line-command driver around jni/psxlink.c for headless tests with the real game (Koudelka Dual; from Xenogears Dual 0.51's). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <jni.h>
int __android_log_vprint(int p, const char *t, const char *f, va_list ap){ if (getenv("VERBOSE")) { fprintf(stderr,"[%s] ",t); vfprintf(stderr,f,ap); fputc('\n',stderr);} return 0; }
int __android_log_print(int p, const char *t, const char *f, ...){ va_list ap; va_start(ap,f); __android_log_vprint(p,t,f,ap); va_end(ap); return 0; }
#include "../app/jni/psxlink.c"
typedef struct { int len; void *data; } Arr;
typedef struct { void *p; jlong cap; } Buf;
static const char* JNICALL gsu(JNIEnv*e,jstring s,jboolean*c){ return (const char*)s; }
static void JNICALL rsu(JNIEnv*e,jstring s,const char*c){}
static void* JNICALL gdba(JNIEnv*e,jobject b){ return ((Buf*)b)->p; }
static jlong JNICALL gdbc(JNIEnv*e,jobject b){ return ((Buf*)b)->cap; }
static void JNICALL siar(JNIEnv*e,jintArray a,jsize s,jsize n,const jint*v){ memcpy((jint*)((Arr*)a)->data+s,v,n*4); }
static void JNICALL giar(JNIEnv*e,jintArray a,jsize s,jsize n,jint*v){ memcpy(v,(jint*)((Arr*)a)->data+s,n*4); }
static jsize JNICALL gal(JNIEnv*e,jarray a){ return ((Arr*)a)->len; }
static jshort* JNICALL gsae(JNIEnv*e,jshortArray a,jboolean*c){ return ((Arr*)a)->data; }
static void JNICALL rsae(JNIEnv*e,jshortArray a,jshort*p,jint m){}
static jbyteArray JNICALL nba(JNIEnv*e,jsize n){ static Arr a; static char buf[1<<23]; if(n>(jsize)sizeof buf)return NULL; a.len=n; a.data=buf; return (jbyteArray)&a; }   /* 8 MB: a save state is ~4.4 MB */
static void JNICALL sbar(JNIEnv*e,jbyteArray a,jsize s,jsize n,const jbyte*v){ memcpy((jbyte*)((Arr*)a)->data+s,v,n); }
static void JNICALL gbar(JNIEnv*e,jbyteArray a,jsize s,jsize n,jbyte*v){ memcpy(v,(jbyte*)((Arr*)a)->data+s,n); }
static jstring JNICALL nsu(JNIEnv*e,const char*s){ static char b[16384]; snprintf(b,sizeof b,"%s",s); return (jstring)b; }
static uint16_t fb[2048*1024]; static short au[16384]; static FILE *pcm;
/* REWIND's own check (0.14): a hash of each state as it was taken, held against the one put together again on the way back */
static uint64_t rwh[RW_CAP + 2]; static int rwh_n, rwh_back, rwh_bad;
static uint64_t rw_hash(void) { uint64_t h = 1469598103934665603ULL, v; for (size_t i = 0; i + 8 <= g_rw_size; i += 8) { memcpy(&v, g_rw_cur + i, 8); h = (h ^ v) * 1099511628211ULL; h ^= h >> 29; } return h; }
static void rw_watch(int stepped) {
   if (!g_rw_on || !g_rw_have) { rwh_n = 0; return; }
   if (stepped) { if (g_rw_last < 0) return; if (g_rw_last == 1 && rwh_n > 1) rwh_n--; rwh_back++; if (rw_hash() != rwh[rwh_n - 1]) rwh_bad++; return; }
   if (g_rw_count) return;
   if (rwh_n > g_rw_n + 1 || rwh_n == RW_CAP + 2) { int cut = rwh_n - g_rw_n; if (cut < 1) cut = 1; memmove(rwh, rwh + cut, (size_t)(rwh_n - cut) * sizeof *rwh); rwh_n -= cut; }
   rwh[rwh_n++] = rw_hash();
}
int main(void) {
   struct JNINativeInterface_ fn; memset(&fn,0,sizeof fn);
   fn.GetStringUTFChars=gsu; fn.ReleaseStringUTFChars=rsu; fn.GetDirectBufferAddress=gdba; fn.GetDirectBufferCapacity=gdbc;
   fn.SetIntArrayRegion=siar; fn.GetIntArrayRegion=giar; fn.GetArrayLength=gal; fn.GetShortArrayElements=gsae;
   fn.ReleaseShortArrayElements=rsae; fn.NewByteArray=nba; fn.SetByteArrayRegion=sbar; fn.GetByteArrayRegion=gbar; fn.NewStringUTF=nsu;
   const struct JNINativeInterface_ *envp=&fn; JNIEnv *e=(JNIEnv*)&envp; jclass c=NULL;
   char line[8192], a1[4096], a2[4096]; Buf b={fb,sizeof fb}; jint seqv=0; Arr seq={1,&seqv}; Arr aa={16384,au};
   setvbuf(stdout,NULL,_IOLBF,0);
   while (fgets(line,sizeof line,stdin)) {
      char cmd[32]={0}; long x=0,y=0,z=0,w=0; a1[0]=a2[0]=0;
      sscanf(line,"%31s",cmd);
      if (!strcmp(cmd,"init")) { sscanf(line,"%*s %s %s",a1,a2); J(init)(e,c,(jstring)a1,(jstring)a2); puts("ok"); }
      else if (!strcmp(cmd,"var")) { sscanf(line,"%*s %s %s",a1,a2); J(setVariable)(e,c,(jstring)a1,(jstring)a2); puts("ok"); }
      else if (!strcmp(cmd,"load")) { sscanf(line,"%*s %s %s %ld",a1,a2,&x); printf("%d %s\n", J(loadGame)(e,c,(jstring)a1,(jstring)a2,(jint)x), CdromId); }
      else if (!strcmp(cmd,"run")) { sscanf(line,"%*s %ld",&x); for(long i=0;i<x;i++){ int held=g_rw_hold; J(runFrame)(e,c); rw_watch(held); int k=J(readAudio)(e,c,(jshortArray)&aa); if(pcm) fwrite(au,2,k,pcm);} if(pcm) fflush(pcm); puts("ok"); }
      /* pcm FILE: the sound of every run from here on, as raw 16-bit stereo; pcm - ends it */
      else if (!strcmp(cmd,"pcm")) { sscanf(line,"%*s %s",a1); if(pcm) fclose(pcm); pcm=strcmp(a1,"-")?fopen(a1,"wb"):NULL; puts("ok"); }
      /* rewind ON EVERY MB, rwhold 0/1, rwinfo (rewindInfo's ten numbers), rwcheck (states put together again, and how many weren't the one taken) */
      else if (!strcmp(cmd,"rewind")) { sscanf(line,"%*s %ld %ld %ld",&x,&y,&z); J(rewind)(e,c,(jboolean)x,(jint)y,(jint)z); rwh_n = 0; puts("ok"); }
      else if (!strcmp(cmd,"rwhold")) { sscanf(line,"%*s %ld",&x); J(rewindHold)(e,c,(jboolean)x); puts("ok"); }
      else if (!strcmp(cmd,"rwinfo")) { static jint ri[10]; static Arr ra_; ra_.data=ri; ra_.len=10; J(rewindInfo)(e,c,(jintArray)&ra_); for(int i=0;i<10;i++) printf("%d ",ri[i]); puts(""); }
      else if (!strcmp(cmd,"rwcheck")) { printf("%d %d\n", rwh_back, rwh_bad); rwh_back = rwh_bad = 0; }
      /* pace N: runs N frames (4000 at most); prints how many showed a new picture, the longest run of the same one, and each frame (1 new, 0 the same) */
      else if (!strcmp(cmd,"pace")) { sscanf(line,"%*s %ld",&x); static uint64_t last; static char each[4001]; int fresh=0,still=0,most=0; if(x>4000)x=4000; for(long i=0;i<x;i++){ J(runFrame)(e,c); J(readAudio)(e,c,(jshortArray)&aa); uint64_t h=1469598103934665603ULL,v; int n=g_fb_w*g_fb_h/4; for(int k=0;k<n;k++){ memcpy(&v,g_fb+k*4,8); h=(h^v)*1099511628211ULL; h^=h>>29; } each[i]=h!=last?'1':'0'; if(h!=last){fresh++;still=0;} else if(++still>most) most=still; last=h; } each[x<0?0:x]=0; printf("%d %d %s\n",fresh,most,each); }
      /* the ID of the disc a load refused (cardstatus 4), or - */
      else if (!strcmp(cmd,"baddisc")) { const char *r=(const char*)J(badDisc)(e,c); puts(r[0]?r:"-"); }
      /* ramhash: main RAM's hash, for comparing two runs */
      else if (!strcmp(cmd,"ramhash")) { const uint8_t *r=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM); uint64_t h=1469598103934665603ULL; for(int i=0;i<0x200000;i++) h=(h^r[i])*1099511628211ULL; printf("%016llx\n",(unsigned long long)h); }
      else if (!strcmp(cmd,"btn")) { sscanf(line,"%*s %lx",&x); J(setButtons)(e,c,0,(jint)x); puts("ok"); }
      else if (!strcmp(cmd,"axes")) { sscanf(line,"%*s %ld %ld %ld %ld",&x,&y,&z,&w); J(setAxes)(e,c,0,x,y,z,w); puts("ok"); }
      else if (!strcmp(cmd,"analog")) { sscanf(line,"%*s %ld",&x); J(setAnalogMode)(e,c,(jboolean)x); puts("ok"); }
      else if (!strcmp(cmd,"stickdpad")) { sscanf(line,"%*s %ld",&x); J(setStickDpad)(e,c,(jboolean)x,13000); puts("ok"); }
      else if (!strcmp(cmd,"cheat")) { char *p=strchr(line,' '); p=p?p+1:line; long en=0; int i=0; sscanf(p,"%d %ld %[^\n]",&i,&en,a1); J(setCheat)(e,c,i,(jboolean)en,(jstring)a1); puts("ok"); }
      else if (!strcmp(cmd,"diag")) { const char *r=(const char*)J(diagnostics)(e,c); fputs(r,stdout); puts("<<end>>"); }
      else if (!strcmp(cmd,"aspect")) { printf("%.4f\n",J(aspect)(e,c)); }
      else if (!strcmp(cmd,"clearcheats")) { J(clearCheats)(e,c); puts("ok"); }
      else if (!strcmp(cmd,"read")) { sscanf(line,"%*s %lx %ld",&x,&y); Arr *r=(Arr*)J(readRam)(e,c,(jint)x,(jint)y); if(!r){puts("-1");continue;} for(int i=0;i<y;i++) printf("%02x",((unsigned char*)r->data)[i]); puts(""); }
      else if (!strcmp(cmd,"save")) { sscanf(line,"%*s %s",a1); printf("%d\n",J(saveState)(e,c,(jstring)a1)); }
      else if (!strcmp(cmd,"loadstate")) { sscanf(line,"%*s %s",a1); printf("%d\n",J(loadState)(e,c,(jstring)a1)); }
      else if (!strcmp(cmd,"shot")) { sscanf(line,"%*s %s",a1); jint wh=J(copyFrame)(e,c,(jobject)&b,-1,(jintArray)&seq); int W=wh>>16,H=wh&0xffff; FILE*f=fopen(a1,"wb"); fprintf(f,"P6 %d %d 255\n",W,H);
           for(int i=0;i<W*H;i++){unsigned p=fb[i]; unsigned char px[3]={(p>>11)<<3,((p>>5)&63)<<2,(p&31)<<3}; fwrite(px,1,3,f);} fclose(f); printf("%d %d\n",W,H); }
      else if (!strcmp(cmd,"cardstatus")) { printf("%d\n", J(cardStatus)(e,c)); }
      else if (!strcmp(cmd,"savecard")) { printf("%d\n", J(saveMemcard)(e,c)); }
      /* discs, as the app's launcher (appendDisc) and pause menu (setDisc) use them */
      else if (!strcmp(cmd,"appenddisc")) { sscanf(line,"%*s %s",a1); printf("%d\n", J(appendDisc)(e,c,(jstring)a1)); }
      else if (!strcmp(cmd,"setdisc")) { sscanf(line,"%*s %ld",&x); printf("%d\n", J(setDisc)(e,c,(jint)x)); }
      else if (!strcmp(cmd,"discs")) { printf("%d %d\n", J(discIndex)(e,c), J(discCount)(e,c)); }
      else if (!strcmp(cmd,"reset")) { J(reset)(e,c); puts("ok"); }
      else if (!strcmp(cmd,"gameid")) { puts(CdromId); }
      /* RetroAchievements' view of memory (0.49): main RAM is the core's, the scratchpad came through SET_MEMORY_MAPS;
         prints whether each is there, whether RAM is the core's own, and how many of the scratchpad's bytes aren't 0 */
      else if (!strcmp(cmd,"ramap")) { const uint8_t *r = kd_mem_ram(), *s = kd_mem_scratch(); int nz = 0;
           if (s) for (int i = 0; i < 0x400; i++) nz += s[i] != 0;
           printf("ram %d (%d) scratch %d nonzero %d\n", r != NULL, r == retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM), s != NULL, nz); }
      /* dumpram writes the 2 MB of main RAM (RAM-MAP.md's checks read it) */
      /* pokefile ADDR FILE [OFF LEN]: write a file (or part of it) into main RAM at ADDR, as a save load would */
      else if (!strcmp(cmd,"pokefile")) { long off=0,len=-1; sscanf(line,"%*s %lx %s %lx %lx",&x,a1,&off,&len); uint8_t *r=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM); FILE*f=fopen(a1,"rb"); if(!f||!r){puts("-1");if(f)fclose(f);continue;}
         fseek(f,0,SEEK_END); long n=ftell(f); if(len<0||off+len>n) len=n-off; fseek(f,off,SEEK_SET); long a=x&0x1FFFFF; if(a+len>0x200000) len=0x200000-a; long got=len>0?(long)fread(r+a,1,len,f):0; fclose(f); printf("%ld\n",got); }
      /* poke ADDR HEX: write bytes given as hex */
      else if (!strcmp(cmd,"poke")) { sscanf(line,"%*s %lx %4095s",&x,a1); uint8_t *r=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM); long a=x&0x1FFFFF,n=0; for(char*p=a1;p[0]&&p[1]&&a+n<0x200000;p+=2){unsigned v;sscanf(p,"%2x",&v);r[a+n++]=v;} printf("%ld\n",n); }
      else if (!strcmp(cmd,"dumpram")) { sscanf(line,"%*s %s",a1); uint8_t *r=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM); FILE*f=fopen(a1,"wb"); fwrite(r,1,0x200000,f); fclose(f); puts("ok"); }
      /* stateBytes, as the safety save uses it: written to a file here so it can be loaded back with loadstate */
      else if (!strcmp(cmd,"statebytes")) { sscanf(line,"%*s %s",a1); Arr *r=(Arr*)J(stateBytes)(e,c); if(!r){puts("-1");continue;} FILE*f=fopen(a1,"wb"); fwrite(r->data,1,r->len,f); fclose(f); printf("%d\n",r->len); }
      else if (!strcmp(cmd,"wide")) { x=-1; sscanf(line,"%*s %ld",&x); if(x>=0) J(setWide)(e,c,(jint)x); printf("%d %d %d\n", g_wide_cols, g_wide_kind, g_fb_wide); }   /* wide [COLUMNS]: room, kind, columns beside the last picture */
      else if (!strcmp(cmd,"quit")) { J(unload)(e,c); puts("bye"); break; }
      else puts("?");
   }
   return 0;
}
