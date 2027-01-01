#!/bin/bash
# all.sh [PATTERN]: every test there is, or only the calls whose names match PATTERN (grep -E: all.sh '^rig:old', all.sh 'link_party|:link$').
#   cd ~/.cache/koudelka-dual-build && bash tests/all.sh        after tools/build_wsl.sh, which brings that copy up to date (not while this runs)
# One queue for all kinds, JOBS (5) at a time, the long ones first: 13 to 15 minutes. A call waits while less than FREE (1600) MB of memory is left, since
# WSL's /tmp lives in it too and Linux ends processes when it is full. What goes by the clock comes last, by itself. The outputs and progress.log, a line for
# each call, are in OUT (~/.cache/kd-all). At the end: each call that isn't a clean pass, with its lines. Run such a one again by its name before believing it:
# on a full PC the timed checks fail. For "old" and "oldkit": tests/app/old.sh with the older versions' source zips first, and again when the rig's Java changed.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
export KDROOT=$PWD PYTHONDONTWRITEBYTECODE=1 OUT=${OUT:-$HOME/.cache/kd-all} FREE=${FREE:-1600}; mkdir -p "$OUT"; rm -f "$OUT"/*.txt "$OUT"/*.log; T0=$(date +%s)
free_mb(){ awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
file(){ echo "$OUT/$(echo "$1" | tr '/:,. ' '_____').txt"; }
run(){                                                                       # KIND:NAME[:ARGUMENTS, with commas]
  j=$1; F=$(file "$j"); n=0; while [ "$(free_mb)" -lt "$FREE" ] && [ $n -lt 150 ]; do sleep 2; n=$((n+1)); done
  t0=$(date +%s); k=${j%%:*}; x=${j#*:}; a=${x#*:}; [ "$a" = "$x" ] && a=; x=${x%%:*}; a=${a//,/ }
  case $k in
    rig) timeout 290 python3 tests/app/app_test.py $x $a;;                   # the real app
    bios) KD_BIOS=1 timeout 290 python3 tests/app/app_test.py $x $a;;        # the same with a PlayStation's BIOS file
    py) timeout 290 python3 tests/scripts/$x.py $a;;                         # the pages, and the driver (kd_)
    sh) timeout 290 bash tests/$x $a;;
    node) timeout 290 node tests/$x $a;;
  esac > "$F" 2>&1; e=$?; case $k in rig|bios) p=$(grep -c '^PASS' "$F");; *) p=$(grep -ciE '\bPASS|^ok' "$F");; esac
  echo "$j: $p pass, $(grep -cE '^FAIL|^not ok|Traceback' "$F") fail, exit $e, $(($(date +%s)-t0)) s$([ $n -gt 0 ] && echo ", $((2*n)) s waited for memory")" >> "$OUT/progress.log"; }
export -f run file free_mb

LIST="py:link_tour_test py:link_names_test py:link_end_test:rules,duo-bottom,duo-top,duo-panel py:link_story_test:words,duo-bottom,duo-top,duo-panel py:link_story_test:words,thor-bottom,thor-top,least
py:link_story_test:words,surface-half,konkr-panel,portrait py:link_items_test py:link_party_test py:link_end_test:thor-bottom,thor-top,thor-panel,konkr-panel,pocket-s-panel rig:story rig:cardread
py:link_end_test:surface-half,portrait,4x3-panel,least OLD py:menu_tour_test bios:story py:look_pages_test:portrait,konkr-panel,duo-panel py:menu_pick_test:looks rig:discs py:link_story_test:words,thor-panel,4x3-panel,pocket-s-panel py:link_story_test
py:menu_layout_test:duo-top,duo-bottom,thor-top,thor-bottom,konkr,pocket-s py:menu_layout_test:4x3,phone,portrait,wide,square py:look_pages_test:duo-top,duo-bottom,thor-bottom,pocket-s-panel rig:cardpull rig:life py:link_kit_test rig:link
node:guide/play_test.js rig:pickcopy py:menu_pages_test rig:cardout sh:ra/jvm/jvm.sh rig:nobios py:menu_pick_test:search,said bios:link py:link_page_test rig:cardstay py:link_story_test:rules bios:discs rig:musicdisc
py:menu_pick_test:pointer,card rig:states py:link_quiet_test bios:states py:menu_scene_test rig:launch rig:oldkit:0.9 rig:oldkit:0.23 rig:border rig:borderfit rig:borderart rig:wide rig:widemore rig:widefit rig:subs rig:subsown rig:subsmine rig:subsfit:0,3 rig:subsfit:1,3 rig:subsfit:2,3 rig:subsscene rig:subsscene2 py:kd_wide_test:fight,hires py:kd_wide_test:title,over,rule py:kd_wide_test:disc,same py:kd_wide_test:rewind py:menu_pick_test:picker,copy py:link_story_test:map rig:music rig:cardmenu py:kd_save_test:builtin
py:kd_save_test:file py:link_map_test rig:cardout2 py:kd_spells_test:3 rig:pickno rig:settings rig:badstate bios:badstate node:kit/kdmap_test.js py:kd_music_test rig:codes rig:end bios:end bios:codes rig:continue
node:kit/foes_test.js:all py:link_story_test:lives rig:two rig:one rig:speed bios:two rig:pickplace rig:musicbad py:menu_touch_test rig:touch py:menu_states_test rig:pick rig:card node:kit/kdart_test.js bios:card
bios:musicbad rig:dates rig:pad rig:find rig:findmore py:menu_discs_test sh:look/run.sh py:menu_ra_test rig:crash rig:findbig py:kd_rewind_test:field rig:permit py:kd_state_disc_test node:kit/kdmusic_test.js
sh:crash/run.sh py:state_bytes_test py:kd_rewind_test:battle py:kd_rewind_test:movie py:kd_rewind_test:limits py:kd_card_test sh:emu/run.sh sh:card/run.sh sh:cards/run.sh sh:codes/run.sh sh:combos/run.sh
sh:disc_file/run.sh sh:disc_find/run.sh sh:doc_path/run.sh sh:keys/run.sh sh:konami/run.sh sh:layout/run.sh sh:save/run.sh sh:slot_files/run.sh sh:touch_pad/run.sh sh:border/run.sh sh:wide/run.sh sh:subs/run.sh node:kit/vram_check.js node:kit/menu_movie_check.js
node:guide/guide_test.js node:ra/rahash_test.js"
LAST="rig:play rig:ra py:menu_kit_test"
OLD=$(ls "${KD_OLD:-$HOME/.cache/kd-old}" 2>/dev/null | sort -V | xargs -n 2 | sed 's/^/rig:old:/; s/ /,/' | tr '\n' ' '); LIST=$(echo ${LIST/ OLD / $OLD})

bash tests/app/build.sh > "$OUT/rig.log" 2>&1 || { echo "THE RIG WASN'T BUILT"; tail -20 "$OUT/rig.log"; exit 1; }
bash tests/build_drivers.sh > "$OUT/drivers.log" 2>&1 || { echo "THE DRIVERS WEREN'T BUILT"; tail -20 "$OUT/drivers.log"; exit 1; }
{ python3 tests/app/app_test.py | sed 's/^groups: //' | tr ' ' '\n' | sed 's/^/rig:/'; (cd tests; ls scripts/*_test.py | sed 's/^scripts\//py:/; s/\.py$//'; ls */run.sh */*/jvm.sh | sed 's/^/sh:/'; ls */*_test.js */*_check.js | sed 's/^/node:/'); } |
  while read -r t; do case " $LIST $LAST rig:kit " in *" $t "*|*" $t:"*) ;; *) echo "NOT IN THE LIST: $t";; esac; done
python3 - tests/app/*.py tests/scripts/*.py <<'E'
import ast, sys                                                              # a helper with the name of an older one takes its place without a word
for f in sys.argv[1:]:
    seen = {}
    for n in ast.parse(open(f, encoding='utf-8').read()).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            if n.name in seen: print('DEFINED TWICE: %s in %s, lines %d and %d' % (n.name, f, seen[n.name], n.lineno))
            seen[n.name] = n.lineno
E
pick(){ echo $1 | tr ' ' '\n' | grep -E -- "${PATTERN:-.}"; }; PATTERN=$1
( m=99999; while sleep 2; do f=$(free_mb); [ "$f" -lt $m ] && { m=$f; echo "$m MB free at the least, $(($(date +%s)-T0)) s in" > "$OUT/memory.log"; }; done ) & W=$!; trap 'kill $W 2>/dev/null' EXIT
[ -z "$PATTERN" ] || [ ! -d "$HOME/.cache/kd-app/kit" ] && run rig:kit                                                # the pictures the others use
echo "$(pick "$LIST $LAST" | wc -l) calls, ${JOBS:-5} at a time, from $(($(date +%s)-T0)) s on"; pick "$LIST" | xargs -r -P "${JOBS:-5}" -I{} bash -c 'run "{}"'
echo "the queue is through at $(($(date +%s)-T0)) s"; for j in $(pick "$LAST"); do run "$j"; done; echo "done at $(($(date +%s)-T0)) s; $(cat "$OUT/memory.log" 2>/dev/null)"
echo "--- not a clean pass:"; grep -vE ', 0 fail, exit 0,' "$OUT/progress.log" | while IFS= read -r l; do echo "$l"; grep -vE '^PASS|^ok|^ALL PASS|^[0-9]+ s$' "$(file "$(echo "$l" | sed -E 's/: [0-9]+ pass,.*//')")" | cut -c1-500 | head -14; done
grep -lE '^SKIP' "$OUT"/*.txt | sed 's/^/something skipped in /'
s(){ grep -E "$1" "$OUT/progress.log" | sed -E 's/.*: ([0-9]+) pass,.*/\1/' | paste -sd+ | bc; }
echo "--- the rig: $(s '^rig:') checks in $(grep '^rig:' "$OUT/progress.log" | cut -d: -f2 | sort -u | wc -l) groups, and $(s '^bios:') again with a BIOS file; the pages, the driver, Java, C and Node: $(grep -cE '^(py|sh|node):' "$OUT/progress.log") calls"
! grep -qvE ', 0 fail, exit 0,' "$OUT/progress.log"
