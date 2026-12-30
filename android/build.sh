#!/bin/bash
# Makes the Android app: one APK, no Gradle.   bash build.sh <versionName> <versionCode>
#   ANDROID  folder with build-tools/ and platforms/ of the Android SDK     KEYS  folder with vietnamese-path.jks and password.txt (PRIVATE, never on GitHub)
#   SITE  the finished website (public)      PACKS  the download files (offline/make_packs.py)
set -e; cd "$(dirname "$0")"; : "${ANDROID:=/opt/android}" "${KEYS:=../keys}" "${SITE:=../../site/public}" "${PACKS:=/tmp/pk}"
BT=$(ls -d $ANDROID/build-tools/*/ | tail -1); JAR=$(ls -d $ANDROID/platforms/*/android.jar | tail -1); rm -rf build; mkdir -p build/assets/site build/assets/packs build/cls build/dex
sed -e "s/@NAME@/$1/" -e "s/@CODE@/$2/" AndroidManifest.xml > build/AndroidManifest.xml
(cd "$SITE" && tar cf - --exclude='audio/*/*' --exclude='video/*.vtt' --exclude='video/*.jpg' --exclude='video/*.p*' --exclude='check.html' --exclude='read.html' --exclude='read.js' --exclude='share.png' .) | tar xf - -C build/assets/site
cp "$PACKS"/list.json "$PACKS"/texts-*.bin "$PACKS"/base-*.bin "$PACKS"/A1-*.bin build/assets/packs/
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -o build/u.apk -I "$JAR" --manifest build/AndroidManifest.xml -A build/assets -0 bin -0 woff2 -0 webp --auto-add-overlay build/res.zip
javac -source 8 -target 8 -nowarn -Xlint:-options -cp "$JAR:$BT/core-lambda-stubs.jar" -d build/cls $(find src -name '*.java') 2>&1 | grep -v "Picked up\|^Note" || true
java -cp "$BT/lib/d8.jar" com.android.tools.r8.D8 --release --min-api 24 --lib "$JAR" --output build/dex $(find build/cls -name '*.class') 2>&1 | grep -v "Picked up" || true
(cd build/dex && zip -q -j ../u.apk classes.dex); "$BT/zipalign" -f -p 4 build/u.apk build/a.apk
java -jar "$BT/lib/apksigner.jar" sign --ks "$KEYS/vietnamese-path.jks" --ks-key-alias vietnamesepath --ks-pass "file:$KEYS/password.txt" --min-sdk-version 24 --out build/Vietnamese-Path.apk build/a.apk 2>&1 | grep -v "Picked up" || true
java -jar "$BT/lib/apksigner.jar" verify -v build/Vietnamese-Path.apk 2>&1 | grep -v "Picked up" | head -5; ls -la build/Vietnamese-Path.apk
