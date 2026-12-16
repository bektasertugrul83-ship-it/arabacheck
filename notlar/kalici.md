# Kalıcı bilgiler

## Proje
- Kullanıcı Türkçe yazar; tüm yanıtlar Türkçe.
- `index.html`: tek dosyalık web uygulaması (analiz motoru, arayüz). Android (WebView, Gradle) ve Windows (Electron) bu dosyayı paketler.
- Yayın sürümü `window.AC_EDITION="release"` ile işaretlenir (Android `build.sh`, Windows `desktop/build/make-icons.js` ekler). Sürüm numarası `window.AC_VERSION` ile Ayarlar ekranına gelir; kaynağı `android/build.gradle` `versionName`.
- Her teslimde `android/build.gradle` içinde versionCode +1, versionName +0.01; ardından APK, AAB ve `ArabaCheck-Windows.zip` (desktop/dist/ArabaCheck-win32-x64 zip'i) kullanıcıya gönderilir.
- Sunucu: `server/` Cloudflare Worker + D1. `server/src/**` veya `server/migrations/**` değişip main'e gönderilince `sunucu.yml` iş akışı otomatik dağıtır.
- Yapay zekâ hakkı ekleme: `.github/workflows/hak-ekle.yml` (elle çalıştırılır; varsayılan son kullanıcıya 20 hak). Bu oturumda GraphQL kapalı olduğundan REST ile: `gh api -X POST repos/bektasertugrul83-ship-it/arabacheck/actions/workflows/hak-ekle.yml/dispatches -f ref=main -f 'inputs[adet]=20'`.
- Bulut oturumunda `*.workers.dev` ve Cloudflare adreslerine erişim yok; sunucu yalnızca iş akışlarıyla denetlenir.

## Fiyat motoru (index.html)
- Temel değer kasko listesinden: `window.KASKO` (`kasko.js`), `kaskoValue()` tip eşleştirir, `ksScore()` puanlar, `analyze()` düzeltmeleri (km, boya, hasar…) ekler.
- `parseListing()` ilan metnini/OCR'ı okur; `pickModel()` seri/model satırlarını kasko modeline çevirir.
- Yapay zekâ fiyat incelemesi (/v1/price): okuma biletine bağlı, ek hak harcamaz; tip seçebilir ve ±%15 düzeltme yapar.
- `AI_SCHEMA`, `AI_INSTR`, `CHAT_INSTR`, `PRICE_SCHEMA`, `PRICE_INSTR` hem `index.html` hem `server/src/prompt.ts` içinde birebir aynı olmalı.

## Test düzeni (bulut oturumu)
- Test betikleri oturum geçici klasöründedir ve oturumla silinir; yeniden yazmak gerekebilir.
- Yöntem: kaynağı yerel bir HTTP sunucusuyla aç, Playwright ile `parseListing(metin)` → `applyParsed` → `#car-form` gönder → `current.market` (mid/min/max, kasko tipi, düzeltmeler) oku.
- Kasko kuralı değişikliklerinde tüm kasko modellerini eski/yeni sürümle karşılaştır (≈24.810 durum, motor bilgisi boş); >%3 değişen olmamalı ya da her biri açıklanmalı.
- 24 gerçek ilan testi ±%20 içinde kalmalı.

## Bilinen tuzaklar
- Geniş kasko kuralları motor bilgisi verilmemiş araçları beklenmedik tiplere kaydırabilir (ör. Porsche 718 → GT4 RS). Yeni kuralları önce kullanıcının verdiği bilgiye (motor/paket, performans etiketi) bağla.
- Performans çarpanı, kasko tipi zaten performans sürümüyse ikinci kez uygulanmamalı (`perfTip`).
- İlanda hp/cc aralık olarak yazılırsa ("51 - 75 HP", "1300 cm3'e kadar") değer sayılmaz.
