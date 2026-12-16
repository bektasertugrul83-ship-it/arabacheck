# Oturum: fiyat düzeltmeleri (3.8–3.18), Ayarlar ekranı, hafıza kurulumu

## Yapılanlar
- 3.8: yapay zekâ fiyat incelemesi (/v1/price, okuma biletiyle, ek hak yok).
- Yapay zekâ hakkı bitince: `hak-ekle.yml` iş akışı yazıldı ve çalıştırıldı (+20 hak).
- 3.9–3.11: Audi RS6 ilanları (RS Q8 yerine doğru tip, yıl uygunluğu, performans çarpanı çift sayımı, piyasa tabanı).
- 3.12: BYD Seal — kW yazılan kasko tipleri hp ile eşleşiyor.
- 3.13: Anadol A1 — hp/cc aralıkları değer sayılmıyor.
- 3.14–3.15: Ferrari 296 GTB / Roma — 0 km ve "ithal sıfır" araçlar, sıfır araçta en yeni kasko yılı. Ferrari için marka piyasa çarpanı 0.
- Analiz edilen, değişiklik gerektirmeyen ilanlar: Dacia Sandero 2019 (tahmin 649 bin, ilan 645 bin), Honda Civic Eco 2019 (1,44 M, ilan 1,54 M).
- 3.16: Volvo V90 CC — seri satırındaki "Cross Country 2.0 D B5" motor alanına geçiyor; araç yılında olmayan tip seçilmiyor (tahmin 3,13 M, ilan 2,595 M).
- 3.17: ⚙ Ayarlar ekranı; ana ekran sadeleşti.
- 3.18: baloncuğun 6 adımlık anlatımı kartın altında; uygulama adı geçmiyor.
- `/save`, `/resume`, `/memorize` komutları ve `notlar/` klasörü kuruldu (lucasrosati/claude-code-memory-setup rehberinden uyarlandı; Obsidian/Graphify kullanılmadı).

## Kararlar
Bkz. `notlar/kararlar.md` (2026-12-14 ve 2026-12-15 kayıtları).

## Bekleyenler
- Kullanıcı yapay zekâ okumasını ve fiyat incelemesini gerçek telefonda doğrulamadı.
- Teklif edildi, cevap yok: yapay zekâ okuma şemasına "Araç Durumu / Sıfır" alanı eklemek (şu an yalnızca yazı tanıma alıyor; `prompt.ts` ile eşitlenmeli, şema sınırları: 16 union, 24 optional).
- Teklif edildi, cevap yok: ilan linki kutusundaki örnek yazı ve benzer ilan açıklamalarındaki site adlarını da kaldırmak.
- Eski: Google Play ürünleri (arabacheck_pro, kredi_20) ve GOOGLE_SERVICE_ACCOUNT gizli anahtarı; Windows'ta kendi anahtarı seçeneğini gizlemek; iOS ertelendi.

## Kaldığım yer
- Sürüm 3.18 (versionCode 76), son uygulama commit'i 5d6da7c.
- Testler: 24 gerçek ilan ±%20 içinde, form/boya/baloncuk testleri hatasız, kasko karşılaştırması 24.810 durumda >%3 değişen yok.
- Sonraki adım: kullanıcının yeni ilanını ya da geri bildirimini beklemek.

## Değişen dosyalar
- `index.html` — fiyat motoru, Ayarlar ekranı, baloncuk anlatımı
- `server/src/index.ts`, `server/src/prompt.ts`, `server/migrations/0003_price_ticket.sql` — fiyat incelemesi
- `android/build.gradle`, `android/build.sh`, `desktop/build/make-icons.js`, `android/src/com/arabacheck/app/BubbleService.java`
- `.github/workflows/hak-ekle.yml`
- `.claude/commands/*.md`, `notlar/*` — hafıza düzeni
