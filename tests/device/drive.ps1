# Driving a real two-screen device from the PC (2026-12-25, for the disc page and Android's file picker). Dot-source it, then call its functions:
#   . tests\device\drive.ps1 [-Serial <adb serial>]
# Before testing with a player's own files: take their fingerprints (Prints) and a copy of saves and states on the PC, move discs only by renaming, and compare at the end.
# Never press CONTINUE or LOAD: leaving the game saves over the player's place. START GAME for under two minutes and then "am force-stop" writes nothing.
param([string]$Serial = '', [string]$Out = "$env:TEMP\kd-device")
$adb = 'C:\platform-tools\adb.exe'
if (-not $Serial) { $Serial = (& $adb devices | Select-String "`tdevice" | Select-Object -First 1).Line.Split("`t")[0] }
New-Item -ItemType Directory -Force $Out | Out-Null

# a script for the device's shell; here-strings are fine, `$x in double quotes is the device's own variable
function Sh([string]$s) { $s.Replace("`r", "") | & $adb -s $Serial shell sh }
# a black picture means it's asleep (it sleeps after a minute): wake it before every step
function Wake { & $adb -s $Serial shell "input keyevent 224" }
$SCREENS = @(Sh "dumpsys SurfaceFlinger --display-id" | ForEach-Object { if ($_ -match '^Display (\d+)') { $matches[1] } })   # the first is the main screen
# the main screen as a .png on the PC. The second screen shows Link, and the menu's logo is from the disc: both are the game's art, so share neither
function Shot([string]$name, [int]$screen = 0) {
    & $adb -s $Serial shell "screencap -d $($SCREENS[$screen]) -p /data/local/tmp/kd_$name.png" | Out-Null
    & $adb -s $Serial pull "/data/local/tmp/kd_$name.png" "$Out\$name.png" | Out-Null
    & $adb -s $Serial shell "rm /data/local/tmp/kd_$name.png"; "$Out\$name.png"
}
function Tap([int]$x, [int]$y, [int]$display = 0) { & $adb -s $Serial shell "input -d $display tap $x $y" }
function Hold([int]$x, [int]$y, [int]$ms = 900) { & $adb -s $Serial shell "input -d 0 swipe $x $y $x $y $ms" }
function Key([string]$k) { & $adb -s $Serial shell "input -d 0 keyevent $k" }
# what is in front on each screen: the app, or com.android.documentsui while Android's picker is up
function Front { & $adb -s $Serial shell "dumpsys activity activities | grep -E 'topResumedActivity|ResumedActivity:' | sed 's/.*u0 //; s/ t[0-9]*}.*//' | sort -u" }

# the handheld's own controller, pressed for real: Pad down down south. Its event file is writable for adb on the Retroid Pocket Duo; south is A there, east is B
$PADKEYS = @{ up = 544; down = 545; left = 546; right = 547; south = 304; east = 305; north = 307; west = 308; start = 315; select = 314 }
function Pad([string[]]$keys) {
    $s = 'E=$(for e in /dev/input/event*; do getevent -p $e 2>/dev/null | grep -q "name:.*Controller" && echo $e; done | head -n 1); '
    $s += 'p() { sendevent $E 1 $1 1; sendevent $E 0 0 0; sleep 0.06; sendevent $E 1 $1 0; sendevent $E 0 0 0; sleep 0.2; }; '
    foreach ($k in $keys) { $s += "p $($PADKEYS[$k]); " }
    Sh $s
}
# contents, size and date of every file in a folder of the device
function Prints([string]$dir) { Sh "cd '$dir' && find . -type f | sort | while read -r f; do echo `"`$(sha256sum `"`$f`" | cut -c1-64)  `$(stat -c '%s %y' `"`$f`" | cut -c1-34)  `$f`"; done" }

# Android's pretend SD card (512 MB, exFAT; Discs 1 and 2 fit), without root. A system setting: only with the owner's yes, and with nobody's game open, since the switch restarts the
# storage and Android closes every app that has a file open there. What's on the card goes with it: copies only.
# CardOn stops when there is a disk already and formats only the pretend one (disk:7,...). It prints the card's ID; its folder is /storage/<ID>. Nine seconds on the Pocket Duo
function CardOn { Sh @'
[ -n "$(sm list-disks)" ] && { echo "NO: there is a disk already"; exit; }
sm set-virtual-disk true; i=0; while [ $i -lt 40 ] && [ -z "$(sm list-disks)" ]; do sleep 0.5; i=$((i+1)); done
d="$(sm list-disks)"; case "$d" in disk:7,*) ;; *) echo "NO: not the pretend disk: '$d'"; exit;; esac
[ "$(echo "$d" | wc -l)" = 1 ] || { echo "NO: more than one disk"; exit; }
sm partition "$d" public; i=0; while [ $i -lt 60 ] && ! sm list-volumes public | grep -q ' mounted '; do sleep 0.5; i=$((i+1)); done
sm list-volumes public
'@ }
function CardVol { "$(Sh 'sm list-volumes public | head -n 1')".Trim().Split(' ')[0] }   # its name for sm: public:7,...
function CardOut { Sh "sm unmount $(CardVol); sm list-volumes public" }                    # ejected, but still in the slot: Android goes on listing it
function CardIn { Sh "sm mount $(CardVol); sleep 1; sm list-volumes public" }
# ejected first: switched off with the card in (2026-12-25), Android's "Virtual SD card" notice stayed behind. The setting reads "false" afterwards, not empty as before the first time
function CardOff { if (CardVol) { CardOut }; Sh @'
sm set-virtual-disk false; i=0; while [ $i -lt 40 ] && [ -n "$(sm list-disks)" ]; do sleep 0.5; i=$((i+1)); done
echo "disks now: '$(sm list-disks)', setting '$(getprop persist.sys.virtual_disk)'"; ls /storage
'@ }

# Things worth knowing:
# - Android's picker has a "Bug reports" place that is adb's own folder: a file put in /data/user_de/0/com.android.shell/files/bugreports can be picked there, and no app can
#   read it by path. That is how the copy question was tested. Delete it (and the folder, if it wasn't there) afterwards.
# - "Downloads" in the picker lists what Android has indexed. After a move over adb: am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///storage/emulated/0/...
# - "am kill <package>" while the picker is up is what Android does when memory is short: the app must come back with the pick.
# - find needs /storage/emulated/0, not /sdcard: that one is a link.
# - START GAME asks SURE? while there is a CONTINUE: press it twice. Then measure that it's the game's picture and that it moves: the launcher's scene has about 2,000 colours.
# - A card that goes: Android sends SIGINT to every app with a file open there, then SIGTERM and SIGKILL, five seconds apart, if the file stays open. From 0.19 on the app lets go and
#   lives on; up to 0.18 it ended at once (dumpsys activity exit-info: SIGNALED, status 2). An app that Android has frozen can't let go (am freeze <package> makes that scene): status 15.
# - Buttons by name: uiautomator dump --windows <file> gives the words and places of both screens, the pages' too. Without --windows it fails on the Pocket Duo ("null root node").
# - A notice that a test left in the shade: cmd statusbar expand-notifications, uiautomator dump, and grep only its own words for the place to swipe. The others are the owner's.
