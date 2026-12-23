#!/usr/bin/env bash
# Kullanım: derle.sh SITE_ADRESI CIKTI.apk   (ANDROID_HOME gerekir)
set -euo pipefail
SITE="$1"; CIKTI="$(realpath -m "$2")"; cd "$(dirname "$0")"
BT="$(ls -d "$ANDROID_HOME"/build-tools/* | grep -E '/[0-9.]+$' | sort -V | tail -1)"
JAR="$(ls -d "$ANDROID_HOME"/platforms/android-*/android.jar | grep -E 'android-[0-9]+/' | sort -V | tail -1)"
echo "build-tools: $BT / platform: $JAR"
T="$(mktemp -d)"; cp -r res "$T/res"
sed -i "s|SITE_ADRESI|$SITE|" "$T/res/values/adres.xml"
mkdir -p "$T/sinif" "$T/uretilen" "$T/dex"
"$BT/aapt2" compile --dir "$T/res" -o "$T/res.zip"
"$BT/aapt2" link -o "$T/ham.apk" -I "$JAR" --manifest AndroidManifest.xml --java "$T/uretilen" \
  --min-sdk-version 24 --target-sdk-version 34 --version-code 1 --version-name 1.0 "$T/res.zip"
javac -encoding UTF-8 --release 11 -cp "$JAR" -d "$T/sinif" $(find src "$T/uretilen" -name '*.java')
"$BT/d8" --release --min-api 24 --lib "$JAR" --output "$T/dex" $(find "$T/sinif" -name '*.class')
(cd "$T/dex" && zip -q "$T/ham.apk" classes.dex)
"$BT/zipalign" -f 4 "$T/ham.apk" "$T/hizali.apk"
P="$(head -c 24 /dev/urandom | base64 | tr -d '/+=')"
keytool -genkeypair -keystore "$T/anahtar.p12" -storetype PKCS12 -storepass "$P" -alias a -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Sade Haber" 2>/dev/null
"$BT/apksigner" sign --ks "$T/anahtar.p12" --ks-pass "pass:$P" --out "$CIKTI" "$T/hizali.apk"
"$BT/apksigner" verify "$CIKTI"
echo "Hazır: $CIKTI"
