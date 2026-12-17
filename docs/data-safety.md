# Veri güvenliği (Google Play → App content → Data safety)

Bu belge Play Console'daki **Veri güvenliği** formunu doldurmak için hazırlandı. Kodda veri toplama değişince güncellenir.
Kapsam: yayın sürümü (`com.arabacheck.android`). Son kontrol: 3.19 (versionCode 77).

## Kısa özet
- Reklam, analitik, çökme raporu SDK'sı **yok**.
- Kayıt/giriş **yok**. Yapay zekâ ödemeleri için cihazda rastgele, anonim bir hesap kimliği oluşturulur; e-posta, ad, telefon toplanmaz.
- Analiz geçmişi, karşılaştırma listesi ve form bilgileri **yalnızca cihazda** (WebView yerel depolaması) tutulur, sunucuya gönderilmez.
- Yazı tanıma (Tesseract) ve baloncuğun ekran yakalaması **cihazda** çalışır.
- Kullanıcı yapay zekâyı açarsa ilan ekran görüntüleri/metni ve asistan soruları, işlenmek üzere sunucumuz üzerinden Anthropic'e (ABD) gönderilir; sunucuda saklanmaz.
- Tüm ağ trafiği HTTPS ile şifrelidir.

## SDK / bileşen → toplanan veri

| Kaynak | Veri | Amaç | Saklanıyor mu |
|---|---|---|---|
| Uygulama sunucusu (Cloudflare Worker + D1) | Anonim hesap kimliği (rastgele 32 hane), erişim jetonunun özeti | Okuma hakkını hesaba bağlamak | Evet |
| Uygulama sunucusu | Satın alma geçmişi: Google Play satın alma jetonu, ürün kimliği, abonelik bitiş tarihi, kalan hak | Ödemeyi doğrulamak, hak vermek | Evet |
| Uygulama sunucusu | Okuma kaydı: zaman, başarılı/başarısız, token sayısı, hata metni (kullanıcı içeriği değil) | Maliyet takibi, hata ayıklama | Evet |
| Uygulama sunucusu | IP adresi (yalnızca yeni hesap açılırken, gün bazında sayaç) | Ücretsiz deneme hakkının kötüye kullanımını önlemek | Evet (IP + gün + sayı) |
| Uygulama sunucusu → Anthropic | İlan ekran görüntüleri ve/veya ilan metni | Yapay zekâ ile ilan okuma (isteğe bağlı) | Hayır, geçici işlenir |
| Uygulama sunucusu → Anthropic | Asistana sorulan sorular + araç raporu özeti | Asistan cevabı (isteğe bağlı) | Hayır, geçici işlenir |
| Uygulama sunucusu | Kullanıcının **bildirdiği** asistan cevabı ve sorusu, bildirim nedeni | Uygunsuz/yanlış yapay zekâ içeriğini incelemek | Evet |
| Google Play Billing | Satın alma (Google'ın kendi işlemesi) | Ödeme | Google tarafında |

## Formdaki karşılıkları

**Veri toplanıyor mu?** Evet.

| Play veri türü | Toplanıyor | Paylaşılıyor | Geçici işleme | Zorunlu mu | Amaç |
|---|---|---|---|---|---|
| Uygulama etkinliği → Diğer uygulama içi eylemler / Kimlikler: *Kullanıcı kimliği* (anonim hesap kimliği) | Evet | Hayır | Hayır | Zorunlu (yalnızca yapay zekâ kullanılırken) | Uygulama işlevselliği, hesap yönetimi |
| Finansal bilgi → *Satın alma geçmişi* | Evet | Hayır | Hayır | İsteğe bağlı | Uygulama işlevselliği |
| Fotoğraflar ve videolar → *Fotoğraflar* (ilan ekran görüntüleri) | Evet | Hayır* | **Evet** | İsteğe bağlı | Uygulama işlevselliği |
| Uygulama içi mesajlar / Kullanıcı içeriği → *Diğer kullanıcı içeriği* (asistan soruları, bildirimler) | Evet | Hayır* | Sorular: evet · Bildirimler: hayır | İsteğe bağlı | Uygulama işlevselliği |
| Uygulama bilgileri ve performansı → *Tanılama* (okuma hata metni) | Evet | Hayır | Hayır | Zorunlu (yapay zekâ kullanılırken) | Analiz (hata ayıklama) |
| Konum, kişiler, kişisel bilgiler (ad, e-posta, telefon), sağlık, takvim, dosyalar, cihaz kimliği | **Hayır** | — | — | — | — |

\* Anthropic, verileri bizim adımıza işleyen hizmet sağlayıcıdır; Play'in tanımına göre hizmet sağlayıcıya aktarım "paylaşım" sayılmaz.

IP adresi: Play, IP adresini tek başına bir veri türü olarak saymaz; yaklaşık konum çıkarmak için kullanılmadığından konum olarak beyan edilmez. Yalnızca kötüye kullanım önleme sayacında tutulur.

**Veriler aktarım sırasında şifreleniyor mu?** Evet (HTTPS).

**Kullanıcılar verilerinin silinmesini isteyebilir mi?** Şu an uygulama içinde silme yok. Cihazdaki veriler Ayarlar → Geçmişi temizle / Karşılaştırma listesini temizle ile ya da uygulama silinerek kaldırılır. Sunucudaki anonim hesap kişisel bilgi içermez. Formda "Evet" denecekse silme yolu eklenmelidir (bkz. açık maddeler).

## Açık maddeler
- Sunucudaki anonim hesap ve okuma kayıtları için silme yolu (uygulama içi "Verilerimi sil" + web adresi) yok.
- Gizlilik Politikası (`gizlilik.html`) bu belgeyle uyumlu olmalı; bildirim kaydı (reports tablosu) gizlilik metnine eklenmeli.
- Kullanım koşulları (Terms) metni yok.
