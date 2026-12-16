---
description: Bir karar ya da bilgiyi hemen kalıcı notlara yaz
argument-hint: "[hatırlanacak bilgi]"
---
<!-- lucasrosati/claude-code-memory-setup (MIT) komutlarından ArabaCheck için uyarlandı. -->
# /memorize — Hemen not et

Kullanıcıyla Türkçe konuş.

1. `.claude/commands/save.md` dosyasının "2. Kalıcı bilgi" bölümündeki kuralları oku.
2. `$ARGUMENTS` doluysa yalnızca o bilgiyi; boşsa bu oturumun tamamını aday olarak değerlendir. Ölçütlere uymuyorsa nedenini söyle, yazma.
3. Oturum kaydı oluşturma. Yazdıysan `save.md`'nin "3. Gönder" adımıyla yalnızca `notlar/` dosyalarını commit edip gönder.
4. Hiçbir şey yazılmadıysa şu satırla bitir: `Hafıza: not edilecek yeni bilgi yok.`
