# ArabaCheck

Türkiye ikinci el araç piyasası için ekspertiz ön raporu: fiyat analizi, kronik sorunlar, satın alma riski, yıllık maliyet ve araç karşılaştırma.

| Klasör | İçerik |
|---|---|
| `index.html` | Uygulamanın tamamı (tek dosyalık web sayfası) |
| `kasko.js` | TSB kasko değer listesi (`tools/kasko_build.py` ile üretilir) |
| `android/` | Android uygulaması (WebView, Gradle). `EDITION=release ./build.sh` → `ArabaCheck-Yayin.apk` + Google Play için `.aab` |
| `server/` | Ücretli yapay zekâ okuma sunucusu (Cloudflare Worker) — kurulum: `server/README.md` |
| `desktop/` | Windows / Mac / Linux uygulaması (Electron). `npm install` → `npm run dist:win` |

Web sayfasını değiştirdikten sonra Android ve masaüstü derlemeleri `index.html` dosyasını otomatik olarak kopyalar.

**Android derleme gereksinimleri:** JDK 17+, Gradle 8.13+, Android SDK (`platforms;android-35`, `build-tools;35.0.0`), `ANDROID_HOME` ortam değişkeni. Sürüm numarası `android/build.gradle` içindedir.

**İmza anahtarı:** `android/arabacheck.keystore` depoya eklenmez. Aynı anahtarla imzalanmayan yeni bir APK, telefondaki eski sürümün üzerine kurulamaz; anahtarı ayrıca yedekleyin.

## Yapay zekâ ile ilan okuma (isteğe bağlı)

Ekran görüntüleri Claude (Anthropic) ile okunabilir: marka, model, fiyat, km, boya/değişen şeması, Tramer, donanım ve satıcı notları.

- **Google Play sürümü:** okuma ArabaCheck sunucusu üzerinden yapılır; kullanıcı deneme hakkı, aylık abonelik veya kredi paketiyle okur (bkz. `server/README.md`).
- Uygulamada **"Yapay zekâ ayarı"** → kendi Anthropic API anahtarınızı girin (console.anthropic.com → API Keys). Anahtar yalnızca cihazda saklanır.
- Model: `claude-opus-5-5`, düşük düşünme seviyesi, JSON şemalı yapılandırılmış çıktı; güvenlik filtresi reddederse sunucu tarafında yedek model (`fallbacks: "default"`).
- Görüntüler uzun kenarı 1568 px JPEG'e küçültülüp gönderilir; okuma başına maliyet uygulamada gösterilir (yaklaşık birkaç sent).
- Anahtar yoksa, internet yoksa veya hata olursa cihazdaki yazı tanımaya (Tesseract) otomatik geçilir.
- SDK: `vendor/anthropic-sdk.js` — `@anthropic-ai/sdk` 1.8.0'ın esbuild ile hazırlanmış tarayıcı paketi.

**Not:** Anahtarı uygulamanın içine gömüp dağıtmayın. Uygulamayı herkese açacaksanız anahtarı tutan küçük bir sunucu (proxy) kullanın.

## ArabaCheck baloncuğu (Android)

"Baloncuğu başlat" ile ilan uygulamasının (ör. sahibinden) üzerinde küçük bir ArabaCheck düğmesi açılır.
Baloncuğa dokununca o anki ekran kullanıcının onayladığı Android ekran yakalama ile alınır (ekran görüntüsü almakla aynı;
siteye hiçbir istek gönderilmez), "Analiz et" ile ArabaCheck'e aktarılır ve rapor açılır. Uzun basma veya bildirimdeki
"Kapat" baloncuğu kapatır. İlk kullanımda "Diğer uygulamaların üzerinde göster" izni ve ekran yakalama onayı istenir.

## Kasko değer listesi (fiyat temeli)

Piyasa değeri, Türkiye Sigorta Birliği'nin aylık **kasko değer listesinden** hesaplanır (`kasko.js`). Liste marka/model/donanım
ve model yılı bazında değer verir; uygulama ilandaki motor, yakıt, vites ve paket bilgisine en yakın donanımları seçer, ardından
kasko değerini ilan piyasasına çevirir (ucuz araçlar kaskonun biraz üstünde, pahalılar altında el değiştirir) ve km, hasar,
bakım gibi düzeltmeleri uygular. Listede olmayan yıllar (2012 öncesi) ve modeller için eski fiyat motoru kullanılır.

Her ay yeni liste çıktığında:

```bash
pip install openpyxl   # bir kez
python3 tools/kasko_build.py Kasko_YYYYMMDD.xlsx
```

Komut `kasko.js` dosyasını yeniler; ardından Android ve Windows sürümlerini yeniden derleyin. Eşlenemeyen tipleri görmek için `-v` ekleyin.

Listede başka başlık altında olan ya da başlığından yalnızca bazı tipleri alınan markalar (Abarth, Bajaj Qute, Arora ve diğer dört tekerli L6e/L7e elektrikliler, GMC, Lincoln, Karsan…) `tools/kasko_build.py` içindeki `ROUTES` listesiyle uygulamadaki marka/modele bağlanır. Yeni bir marka eklerken önce `index.html` içindeki `DB`/`MODEL_YEARS` kayıtlarını, sonra `ROUTES` satırını ekleyip `kasko.js`'i yeniden üretin.

## Sürümler: kişisel ve yayın

| | Kişisel (`com.arabacheck.app`) | Yayın / mağaza (`com.arabacheck.android`) |
|---|---|---|
| Derleme | `android/build.sh` → `ArabaCheck.apk` | `EDITION=release android/build.sh` → `ArabaCheck-Yayin.apk` |
| Ekran görüntüsü, Paylaş → ArabaCheck (görüntü), metin yapıştırma | Var | Var |
| "Daha uygun ilan" linkleri | Var | Var |
| Uygulama içinde sahibinden/arabam açıp okuma | Var | **Yok** (paylaşılan link yalnızca marka/model için kullanılır) |

Yayın sürümü, ilan sitelerinin içeriğini uygulama içinde okumaz; içerik yalnızca kullanıcının verdiği ekran görüntüsü veya metinden gelir.

## Yasal metinler

`gizlilik.html` (Gizlilik Politikası) ve `kvkk.html` (KVKK Aydınlatma Metni) uygulama içinden açılır. İkisi de **taslaktır**: köşeli parantezli alanları (veri sorumlusu, iletişim, tarih) doldurun ve yayınlamadan önce bir hukukçuya kontrol ettirin. Google Play, gizlilik politikasının herkese açık bir web adresinde olmasını ister.
