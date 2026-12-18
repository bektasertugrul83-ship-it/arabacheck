# Kararlar

## 2026-12-14 — Yapay zekâ fiyatta "kasko + sınırlı düzeltme" rolünde
- Bağlam: kullanıcı fiyat hesabında yapay zekânın daha aktif olmasını istedi.
- Seçenekler: fiyatı tamamen yapay zekâya bırakmak; kasko temelini koruyup yapay zekâya tip seçimi + düzeltme yetkisi vermek.
- Karar: kasko temeli kalır; yapay zekâ aday listeden tip seçebilir ve ilan açıklamasına göre en fazla ±%15 düzeltir. Okumaya dahildir, ek hak harcamaz.
- Gerekçe: tutarlı ve açıklanabilir fiyat; yapay zekâ hatası sınırlı kalır.

## 2026-12-15 — Sıfır araçta en yeni kasko yılı
- Bağlam: 2022 model, 50 km "Yurtdışından İthal Sıfır" Ferrari Roma 2022 kasko değeriyle %32 pahalı görünüyordu.
- Karar: ilanda "Sıfır" yazıyorsa ve km < 1000 ise aynı tipin listedeki en yeni yılının değeri kullanılır. Düşük km uyarısı Sıfır ilanlarda çıkmaz; diğerlerinde ikinci "Analiz et" ile geçilir.

## 2026-12-15 — Araç yılında olmayan kasko tipi seçilmez (3.16)
- Bağlam: 2020 Volvo V90, 2024'te çıkan "Plus Bright" tipine eşleşiyordu.
- Karar: ilanda motor/paket yazılıysa ve seçilen tip aracın yılında yoksa, o yıl bulunan ve puanı en fazla 1 düşük olan tip kullanılır.
- Gerekçe: kuralın motor bilgisi olmayan araçlara da uygulandığı ilk sürüm Porsche 718'i %103, Kia EV6'yı %95 oynattı; daraltınca 24.810 durumda değişiklik kalmadı.

## 2026-12-15 — Ana ekran sade, ayrıntılar Ayarlar'da (3.17–3.18)
- Karar: yapay zekâ ayarı, yasal not, Gizlilik/KVKK ve veri temizleme Ayarlar ekranında. Baloncuğun ayrıntılı anlatımı kullanıcı isteğiyle baloncuk kartının altında kalır.
- Baloncuk metinlerinde ilan uygulamasının adı geçmez (kullanıcı isteği); yalnızca yasal "bağlantılı değildir" notunda geçer.

## 2026-12-18 — Yapay zekâ modeli Opus 5.5 → Haiku 5.5 (3.20)
- Bağlam: kullanıcı isteği; maliyet.
- Karar: okuma, fiyat incelemesi ve asistan `claude-haiku-5-5`. Okuma ve fiyat incelemesinde `effort: "medium"`, sohbette `"low"`.
- Not: Haiku 5.5'te sunucu tarafı yedek model (`fallbacks`) yok; parametre kaldırıldı, ret (`refusal`) hatası istemcide gösteriliyor ve hak iade ediliyor. Ücret ≈ Opus'un 1/40'ı (0,10 $ / 0,50 $ milyon token, 100K altı istem).
- Doğrulanmadı: gerçek ilan ekran görüntülerinde okuma isabeti (bulut oturumundan API'ye erişim yok).
