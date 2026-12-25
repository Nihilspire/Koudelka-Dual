#!/bin/bash
# Builds "Koudelka Dual <version>.apk": javac -> dx -> aapt -> zipalign -> apksigner. No Gradle.
set -e
cd "$(dirname "$0")"
VER=$(grep -o 'versionName="[^"]*"' AndroidManifest.xml | cut -d'"' -f2)
AJAR=/usr/lib/android-sdk/platforms/android-23/android.jar
JDK=/usr/lib/jvm/java-17-openjdk-amd64/bin
rm -rf gen obj dex unsigned.apk aligned.apk
mkdir -p gen obj dex
aapt package -f -m -J gen -M AndroidManifest.xml -S res -I $AJAR
$JDK/javac --release 8 -nowarn -Xlint:-options -encoding UTF-8 -d obj -classpath $AJAR -sourcepath src:gen $(find src gen -name '*.java')
dalvik-exchange --dex --min-sdk-version=23 --output=dex/classes.dex obj
aapt package -f -M AndroidManifest.xml -S res -A assets -I $AJAR -F unsigned.apk
cp dex/classes.dex .
aapt add unsigned.apk classes.dex > /dev/null
rm classes.dex
( cd out && for f in lib/arm64-v8a/*.so; do aapt add -0 so ../unsigned.apk "$f" > /dev/null; done )
zipalign -f -p 4 unsigned.apk aligned.apk
# The key is Koudelka Dual 0.1's own, so this app installs over
# the old com.jack.koudelka. Its password is the one line of signing/koudelka.jks.pass, which stays out of git and source zips.
# To build a copy of your own, make a key as BUILDING.md says. An APK signed with it can't update the installed app (Android makes the player uninstall).
[ -f signing/koudelka.jks ] || { echo "missing signing/koudelka.jks (a key of your own: see BUILDING.md)"; exit 1; }
[ -f signing/koudelka.jks.pass ] || { echo "missing signing/koudelka.jks.pass (the key's password, one line)"; exit 1; }
apksigner sign --ks signing/koudelka.jks --ks-pass file:signing/koudelka.jks.pass --ks-key-alias koudelka \
  --out "Koudelka Dual $VER.apk" aligned.apk
rm -f unsigned.apk aligned.apk
apksigner verify "Koudelka Dual $VER.apk" && echo "Built Koudelka Dual $VER.apk"
