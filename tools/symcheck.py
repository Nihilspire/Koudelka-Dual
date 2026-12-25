#!/usr/bin/env python3
"""0.14: checks a native library against what an Android device really has (Dual Playbook 08, "Symbol checks"; Secret of Mana Dual's
tools/symcheck.py). A symbol that isn't there stops the app at its start, and only a device would show it. app/build_jni.sh runs it.
- its NEEDED libraries are ones Android gives to apps, or the core beside it;
- every undefined symbol is exported by bionic (libc, libm, libdl: the map files in third_party/bionic), liblog or the core, and by the lowest
  Android the app installs on (minSdkVersion);
- every native method in Native.java has its Java_ symbol.
    python3 tools/symcheck.py ROOT LIBRARY.so [Native.java]
"""
import os, re, subprocess, sys
root, so, java = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None
B = os.path.join(root, 'third_party/bionic')
MIN = int(re.search(r'minSdkVersion="(\d+)"', open(os.path.join(root, 'app/AndroidManifest.xml')).read()).group(1))
API = {'LIBC': 1, 'LIBC_N': 24, 'LIBC_O': 26, 'LIBC_P': 28, 'LIBC_Q': 29, 'LIBC_R': 30, 'LIBC_S': 31, 'LIBC_T': 33, 'LIBC_U': 34, 'LIBC_V': 35}
avail = {}
for mp in ('libc/libc.map.txt', 'libm/libm.map.txt', 'libdl/libdl.map.txt'):
    block = 'LIBC'
    for line in open(os.path.join(B, mp)):
        m = re.match(r'\s*(LIB\w+)\s*\{', line)
        if m: block = m.group(1); continue
        m = re.match(r'\s*([A-Za-z_]\w*)\s*;(.*)', line)
        if not m or m.group(1) in ('global', 'local'): continue
        name, rest = m.group(1), m.group(2)
        tags = re.sub(r'introduced-\w+=\d+', '', rest)          # "introduced-arm=21" gives arm32's level, not "arm only"
        if re.search(r'\b(arm|x86|x86_64|riscv64)\b', tags) and not re.search(r'\barm64\b', tags): continue
        intro = re.search(r'introduced-arm64=(\d+)', rest) or re.search(r'introduced=(\d+)', rest)
        lvl = int(intro.group(1)) if intro else API.get(re.sub(r'_PRIVATE|_PLATFORM', '', block), 1)
        if 'platform-only' in rest or block.endswith('PRIVATE') or block.endswith('PLATFORM'): continue
        avail[name] = min(avail.get(name, 99), lvl)
LOG = {'__android_log_write', '__android_log_print', '__android_log_vprint', '__android_log_buf_write', '__android_log_assert'}
def run(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def names(f, which): return sorted(set(l.split()[-1].split('@')[0] for l in run('llvm-nm', '-D', which, f).split('\n') if l.strip()))
bad = []
needed = re.findall(r'\(NEEDED\)\s+Shared library: \[(.+?)\]', run('llvm-readelf', '-d', so))
other = [n for n in needed if n not in ('libc.so', 'libm.so', 'libdl.so', 'liblog.so', 'libandroid.so')]
own = set()
for n in other:
    f = os.path.join(os.path.dirname(so), n)
    if os.path.exists(f): own |= set(names(f, '--defined-only'))
    else: bad.append('needs %s, which no device has' % n)
undef = names(so, '--undefined-only'); weak = set(l.split()[-1].split('@')[0] for l in run('llvm-nm', '-D', '--undefined-only', so).split('\n') if re.search(r'\s[wv]\s', l))
need = [(avail.get(s), s) for s in undef if s not in LOG and s not in own]
for lvl, s in need:
    if s in weak: continue
    if lvl is None: bad.append('%s: not in Android' % s)
    elif lvl > MIN: bad.append('%s: only from API %d, and the app installs from %d' % (s, lvl, MIN))
if java:
    want = set('Java_com_jack_koudelka_Native_' + n for n in re.findall(r'native\s+[\w\[\]]+\s+(\w+)\s*\(', open(java, encoding='utf-8').read()))
    have = set(s for s in names(so, '--defined-only') if s.startswith('Java_'))
    bad += ['%s has no function' % s for s in sorted(want - have)]
    print('%d native methods' % len(want), end=', ')
print('%s: %d symbols from outside, newest API needed %d%s' % (os.path.basename(so), len(undef), max([l for l, s in need if l] or [0]), '' if not bad else ' FAIL'))
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
