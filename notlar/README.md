# Notlar — oturumlar arası hafıza

Bulut oturumları her seferinde sıfır makinede başlar; bu klasör GitHub'a gönderildiği için kalıcıdır.

- `kalici.md` — değişmeyen proje bilgileri (yollar, komutlar, mimari, tuzaklar)
- `kararlar.md` — gerekçeli kararlar, en yenisi en altta
- `oturumlar/` — her oturumun özeti (`/save` yazar)

Komutlar (`.claude/commands/`):
- `/resume` — yeni oturumun başında: son notları okur, nerede kaldığımızı özetler
- `/save` — oturum sonunda: özet + kalıcı bilgi yazar, `notlar/`'ı GitHub'a gönderir
- `/memorize <bilgi>` — bir bilgiyi hemen kalıcı notlara ekler

Kurallar: Türkçe yaz. Gizli anahtar, şifre, kullanıcının e-postası asla yazılmaz (yalnızca ayar adı). Var olan notu güncelle, kopya açma. Proje kuralları `CLAUDE.md`'de kalır; buraya tekrar yazılmaz.
