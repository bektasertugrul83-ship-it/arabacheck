# ArabaCheck — proje notları

- **Teslimatlarda yalnızca yayın sürümü hazırlanır.** Android: `EDITION=release android/build.sh` → `ArabaCheck-Yayin.apk` ve Google Play'e yüklenen `ArabaCheck-Yayin.aab` (paket `com.arabacheck.android`; Gradle ile derlenir, sürüm numarası `android/build.gradle` içinde). Windows: `cd desktop && npm run dist:win` (make-icons yayın işaretini ekler). Kişisel sürüm (uygulama içinde ilan sitesi okuma) gönderilmez.
- Yayın sürümünde sahibinden/arabam içeriği uygulama içinde okunmaz; içerik yalnızca kullanıcının verdiği ekran görüntüsü veya metinden gelir.
- Commit kimliğinde gerçek e-posta kullanılmaz; GitHub noreply adresi kullanılır.
- Ücretli yapay zekâ okuma: `server/` (Cloudflare Worker, kurulum `server/README.md`). Sunucu adresi `server/url.txt` ile derlemeye eklenir; okuma talimatı/şeması ve asistan talimatı (`CHAT_INSTR`) `index.html` ile `server/src/prompt.ts` arasında aynı tutulur.
- Oturumlar arası hafıza: `notlar/` (kalıcı bilgiler, kararlar, oturum özetleri). Yeni oturumda `/resume`, bitirirken `/save` kullanılır; ayrıntı `notlar/README.md`.

## Android / Google Play (Reki Studio Google Play Agent Playbook'tan, ArabaCheck'e uyan kurallar)
- Paket `com.arabacheck.android` (yayın sürümü); Play'e yalnız AAB yüklenir, her yüklemede versionCode +1. Paket adı Reki'ye taşınmadıkça değiştirilmez.
- Dijital içerik yalnız Google Play Billing ile satılır; Android sürümünde Stripe/PayPal, web'e ödeme yönlendirmesi veya "web'de daha ucuz" metni olmaz.
- Fiyat metni Play'den gelen ürün bilgisinden üretilir, kodda sabit yazılmaz. Satın alma ekranında: kapatma (✕), Satın alımları geri yükle, Gizlilik/KVKK, "Google Play → Ödemeler ve abonelikler'den iptal", abonelik yönetimi bağlantısı. Bekleyen (pending) ödeme hata sayılmaz.
- `targetSdk` Play'in güncel şartını karşılar. Yeni hassas izin (medya, konum, QUERY_ALL_PACKAGES vb.) eklemeden önce kullanıcıya sorulur.
- Yapay zekâ içeriği için asistan cevaplarında "Bildir" düğmesi bulunur (sunucu `/v1/report`).
- Veri toplama değişince `docs/data-safety.md` ve `gizlilik.html` güncellenir.
- Keystore, `keystore.properties`, servis hesabı JSON'u repoya girmez.
- Bitirmeden önce: yayın derlemesi (`EDITION=release android/build.sh`) hatasız.
