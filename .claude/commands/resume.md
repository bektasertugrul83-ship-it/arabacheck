---
description: Önceki oturumların notlarını okuyup kaldığın yerden devam et
argument-hint: "[okunacak oturum sayısı, varsayılan 3]"
---
<!-- lucasrosati/claude-code-memory-setup (MIT) komutlarından ArabaCheck için uyarlandı: kasa yerine depodaki notlar/ klasörü. -->
# /resume — Kaldığın yerden devam et

Kullanıcıyla Türkçe konuş. Dosya değiştirme; yalnızca oku ve özetle.

1. Depoyu güncelle: `git pull -q --rebase --autostash origin main` (hata verirse söyle, devam et).
2. Oku: `notlar/README.md`, `notlar/kalici.md`.
3. Son oturum kayıtlarını oku (varsayılan 3; `$ARGUMENTS` bir sayıysa o kadar): `ls -t notlar/oturumlar/ | head -n 3`.
4. `notlar/kararlar.md` dosyasının yalnızca son birkaç `## ` başlığını oku (sondan başlayarak).
5. Durumu doğrula: `git log --oneline -5`, `grep -n "versionCode\|versionName" android/build.gradle`. Notlarla çelişki varsa git'e güven ve bunu belirt.
6. Bekleyen bir iş bir geçmiş fotoğrafıdır: tarihi geçmiş bir son tarih artık bekleyen değildir.

## Rapor (kısa)
- **Son durum:** sürüm, son commit, son yapılan iş
- **Bekleyenler:** maddeler halinde
- **Önerilen sonraki adım:** tek cümle
Sonra kullanıcının yeni isteğini bekle; kendiliğinden iş başlatma.
