# Building Koudelka Dual

You need Linux, or WSL on Windows (Ubuntu 24.04). Put this folder where its path has no spaces (some of the scripts can't
take them), and run these in it.

1. **Get what the build needs:** `bash setup.sh`. It installs Ubuntu's packages (it asks for your password) and fetches
   PCSX-ReARMed and Android's headers at fixed commits.

2. **Make a signing key of your own,** once. Android only installs signed apps, and the released app's key isn't in the
   source. Pick a password, put it on one line in `app/signing/koudelka.jks.pass`, then:

       keytool -genkeypair -keystore app/signing/koudelka.jks -alias koudelka -keyalg RSA -keysize 2048 \
         -validity 10000 -dname "CN=My build" -storepass:file app/signing/koudelka.jks.pass

3. **Build:** `bash tools/build_wsl.sh`. The APK comes out in the folder above this one.

An app signed with your key can't be installed over the released one. Uninstall that first, and take your saves out before
you do (SETTINGS > MEMORY CARD > EXPORT SAVE).

**The emulator core** is here already built (`app/out/lib/arm64-v8a/libpcsx_rearmed.so`). To build it yourself, run
`bash core/build_core.sh` before step 3. It is PCSX-ReARMed at commit `c881679` with this project's changes, in `core/`.

`app/README.txt` says what each version changed, `RAM-MAP.md` where the game keeps things in memory. The tests in `tests/`
that play the game need your own discs.
