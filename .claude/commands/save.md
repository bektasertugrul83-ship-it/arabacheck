---
description: Oturumu notlar/ klasörüne kaydet, kalıcı bilgileri güncelle, GitHub'a gönder
---
<!-- lucasrosati/claude-code-memory-setup (MIT) komutlarından ArabaCheck için uyarlandı: kasa yerine depodaki notlar/ klasörü. -->
# /save — Oturumu kaydet

Bu proje bulut oturumlarında çalışır; makine her oturumda sıfırlanır. Hafıza yalnızca depoya gönderilen `notlar/` klasöründe yaşar. Kullanıcıyla Türkçe konuş.

## 1. Oturum kaydı (her zaman)
1. `notlar/README.md` kurallarını oku. Bu oturumun tüm konuşmasını gözden geçir.
2. `notlar/oturumlar/YYYY-AA-GG-kisa-aciklama.md` oluştur (küçük harf, tire, Türkçe karakter yok). Aynı ad varsa tarihten sonra `-SSDD` (saat-dakika) ekle; var olan kaydın üzerine asla yazma.
3. Bölümler:
   - `## Yapılanlar` — kullanıcının istekleri ve sonuçları (sürüm numaralarıyla)
   - `## Kararlar` (yoksa "Yeni karar yok.")
   - `## Bekleyenler` — teklif edilip cevap beklenen işler dahil
   - `## Kaldığım yer` — son sürüm (versionCode/versionName), son commit, çalıştırılan testler ve sonuçları, engeller, bir sonraki adım
   - `## Değişen dosyalar` (`yol` — ne değişti)
4. Konuşmanın tamamını kopyalama; özet yaz. Gizli bilgi, anahtar, kullanıcının e-postası asla yazılmaz.

## 2. Kalıcı bilgi (yalnızca gerekirse)
Aday: gerekçeli teknik karar, tekrar işe yarayacak bir tuzak/kök neden, proje kuralı, kalıcı proje bilgisi (yol, komut, mimari), daha önce yazılmış bir bilginin düzeltilmesi. İlerleme ve bitmiş işler aday değildir (onlar oturum kaydında).
1. Yazmadan önce `grep -ri "<anahtar kelime>" notlar/ CLAUDE.md` ile kopya ara. Varsa güncelle (gerekirse "AA.GG güncellendi: …" notu düş), yenisini açma.
2. Karar → `notlar/kararlar.md` sonuna `## YYYY-AA-GG — kısa başlık` ve altında Bağlam / Seçenekler / Karar / Gerekçe maddeleri.
3. Kalıcı bilgi → `notlar/kalici.md` ilgili başlığın altına tek satır.
4. Davranışı değiştiren bir proje kuralı (`CLAUDE.md`'ye girmesi gereken) → yazmadan önce kullanıcıya satırı göster ve onay iste; cevap gelmezse "Bekleyenler"e ekle.
5. `notlar/kalici.md` 300 satırı geçerse en eski ayrıntıları `notlar/arsiv.md`'ye taşı.

## 3. Gönder
Kullanıcı `/save` dediği için bu adım istenmiş sayılır. Yalnızca `notlar/` altındaki dosyaları ekle:
```bash
git add notlar/ && git -c user.name="bektasertugrul83-ship-it" -c user.email="bektasertugrul83-ship-it@users.noreply.github.com" commit -q -m "Notlar: <kısa açıklama>" && git pull -q --rebase --autostash origin main && git push -q origin HEAD:main
```
Commit mesajının sonuna oturumun istediği ortak yazar satırlarını ekle. Başka dosyalarda commit edilmemiş değişiklik varsa onları ekleme, kullanıcıya söyle.

## 4. Rapor
```
Oturum kaydı: <yol>
Hafıza:
- eklendi/güncellendi: <yol> (tek satır neden)
```
ya da `Hafıza: bu oturumda kalıcı bilgi yok`.
