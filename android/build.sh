#!/usr/bin/env bash
# ArabaCheck Android derlemesi (Gradle; Google Play ödeme kitaplığı için gerekir).
# Gerekenler: JDK 17+, Gradle 8.13+, Android SDK (platforms;android-35, build-tools;35.0.0), ANDROID_HOME.
#   EDITION=release ./build.sh  → ../ArabaCheck-Yayin.apk ve ../ArabaCheck-Yayin.aab (Google Play'e yüklenen)
#   ./build.sh                  → ../ArabaCheck.apk (kişisel sürüm)
# Sunucu adresi (ücretli yapay zekâ okuma): AC_SERVER=https://...workers.dev EDITION=release ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
export ANDROID_HOME="${ANDROID_HOME:-/opt/android-sdk}"

# Web sayfasının en güncel hâlini uygulamaya kopyala
EDITION="${EDITION:-personal}"
cp ../index.html assets/index.html
cp ../gizlilik.html ../kvkk.html ../aktariliyor.html ../kasko.js assets/
printf '%s' "$EDITION" > assets/edition.txt
AC_SERVER="${AC_SERVER:-$(cat ../server/url.txt 2>/dev/null || true)}"
if [ "$EDITION" = "release" ]; then
  AC_VERSION="$(sed -n "s/.*versionName '\\(.*\\)'.*/\\1/p" build.gradle)"
  sed -i "s|<!--AC_EDITION-->|<script>window.AC_EDITION=\"release\";window.AC_SERVER=\"$AC_SERVER\";window.AC_VERSION=\"$AC_VERSION\"</script>|" assets/index.html
  OUT=../ArabaCheck-Yayin
else
  OUT=../ArabaCheck
fi
rm -rf assets/ocr && cp -r ../ocr assets/ocr
# Gradle ".gz" uzantılı varlıkları açıp uzantıyı siler (tur.traineddata.gz → tur.traineddata) ve yazı tanıma dil dosyasını bulamaz.
# Bu yüzden ".gz.bin" adıyla paketlenir; MainActivity ".gz" isteğine bu dosyayı verir.
for f in assets/ocr/*.gz; do [ -e "$f" ] && mv "$f" "$f.bin"; done
rm -rf assets/vendor && cp -r ../vendor assets/vendor

KS="${KEYSTORE:-arabacheck.keystore}"
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -storepass arabacheck -keypass arabacheck -alias arabacheck \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=ArabaCheck, C=TR" >/dev/null 2>&1
fi

gradle -q --console=plain -Pedition="$EDITION" -Pkeystore="$KS" assembleRelease bundleRelease
cp build/outputs/apk/release/*-release.apk "$OUT.apk"
cp build/outputs/bundle/release/*-release.aab "$OUT.aab"
echo "Hazır ($EDITION): $(cd .. && pwd)/$(basename "$OUT").apk (+ .aab)"
