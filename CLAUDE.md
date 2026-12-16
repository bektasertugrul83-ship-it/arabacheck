# ArabaCheck — proje notları

- **Teslimatlarda yalnızca yayın sürümü hazırlanır.** Android: `EDITION=release android/build.sh` → `ArabaCheck-Yayin.apk` ve Google Play'e yüklenen `ArabaCheck-Yayin.aab` (paket `com.arabacheck.android`; Gradle ile derlenir, sürüm numarası `android/build.gradle` içinde). Windows: `cd desktop && npm run dist:win` (make-icons yayın işaretini ekler). Kişisel sürüm (uygulama içinde ilan sitesi okuma) gönderilmez.
- Yayın sürümünde sahibinden/arabam içeriği uygulama içinde okunmaz; içerik yalnızca kullanıcının verdiği ekran görüntüsü veya metinden gelir.
- Commit kimliğinde gerçek e-posta kullanılmaz; GitHub noreply adresi kullanılır.
- Ücretli yapay zekâ okuma: `server/` (Cloudflare Worker, kurulum `server/README.md`). Sunucu adresi `server/url.txt` ile derlemeye eklenir; okuma talimatı/şeması ve asistan talimatı (`CHAT_INSTR`) `index.html` ile `server/src/prompt.ts` arasında aynı tutulur.
- Oturumlar arası hafıza: `notlar/` (kalıcı bilgiler, kararlar, oturum özetleri). Yeni oturumda `/resume`, bitirirken `/save` kullanılır; ayrıntı `notlar/README.md`.
