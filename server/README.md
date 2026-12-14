# ArabaCheck sunucusu (ücretli yapay zekâ okuma ve araç asistanı)

Google Play sürümünde ilan ekran görüntüleri bu sunucu üzerinden Claude'a gönderilir. Sunucunun görevleri:

- **Anonim hesap:** Kullanıcıdan ad veya e-posta alınmaz. Uygulama ilk kullanımda rastgele bir hesap açar ve yeni hesaba deneme hakkı verilir.
- **Hak takibi:** Abonelikte her ay belirli sayıda okuma hakkı, kredi paketinde süresiz hak. Bir ilan okuması da, asistana sorulan bir soru da 1 hak kullanır.
- **Google Play doğrulaması:** Satın almanın gerçekten yapıldığı Google'a sorulur. Aynı satın alma iki kez hak vermez.
- **Claude isteği:** Anthropic anahtarı yalnızca sunucuda durur. Okuma başarısız olursa düşen hak geri verilir.

Cloudflare Workers ve D1 veritabanı üzerinde çalışır; düşük kullanımda ücretsiz katmanda kalır.

## Kolay kurulum: GitHub üzerinden (bilgisayara bir şey kurmadan)

Sunucuyu GitHub Actions yükler (`.github/workflows/sunucu.yml`). Veritabanını oluşturur, tabloları kurar, sunucuyu yükler, anahtarları sunucuya aktarır ve sunucu adresini `server/url.txt` olarak depoya yazar. Sonraki uygulama derlemeleri bu adresi kendiliğinden kullanır.

1. **Cloudflare hesabı:** dash.cloudflare.com/sign-up adresinden ücretsiz hesap açın. Sol menüden **Workers & Pages** sayfasını bir kez açın; `workers.dev` alt alan adınız orada **Your subdomain** satırında görünür.
2. **Hesap kimliği (Account ID):** Aynı sayfada **Account Details** bölümündeki **Account ID**'nin yanındaki kopyala düğmesine basın. (Başka yol: herhangi bir sayfada **Search** veya Ctrl+K → `Copy account ID`.)
3. **API token:** dash.cloudflare.com/profile/api-tokens adresini açın (menüden: profil simgesi → **My Profile** → **API Tokens**; yeni **Settings** görünümünde: profil simgesi → **Settings** → **User settings** → **API credentials** → **API tokens**). **Create token** → **Edit Cloudflare Workers** şablonunun yanında **Use template**. **Permissions** bölümünde **Add more** ile yeni satır: `Account` · `D1` · `Edit`. **Account Resources**: `Include` · kendi hesabınız. **Zone Resources**: `Include` · `All zones`. **Continue to summary** → **Create token**. `cfut_` ile başlayan token'ı kopyalayın (yalnızca bir kez gösterilir).
4. **Anthropic anahtarı:** platform.claude.com'da hesap açın/giriş yapın. **Billing** bölümünden kredi yükleyin; platform.claude.com/spending/spend-limits sayfasından aylık harcama sınırı koyun. platform.claude.com/keys/api-keys → **Create key** (seçenek sorulursa **Continue with an API key**) → ad verin, **Linked account**: kendi adınız *(you)* → oluşturun ve `sk-ant-` ile başlayan anahtarı kopyalayın (yalnızca bir kez gösterilir).
5. **GitHub'a ekleyin:** depo → **Settings** → sol menüde **Security** bölümünde **Secrets and variables** → **Actions** → **Secrets** sekmesi → **New repository secret**. Şu üç gizli değişkeni ekleyin (ad birebir aynı olmalı):
   - `CLOUDFLARE_API_TOKEN` → 3. adımdaki token
   - `CLOUDFLARE_ACCOUNT_ID` → 2. adımdaki kimlik
   - `ANTHROPIC_API_KEY` → 4. adımdaki anahtar
6. **Çalıştırın:** depoda **Actions** sekmesi → sol menüde **Sunucuyu yükle** → **Run workflow** → dal `main` → **Run workflow**. Birkaç dakika sonra yeşil tik çıkar. Özet sayfasında sunucu adresi yazar ve `server/url.txt` depoya eklenir.
7. Uygulamayı yeniden derleyin. Google Play sürümünde kullanıcıdan anahtar istenmez; yeni kullanıcı 3 ücretsiz hakla başlar.

Google Play satın almalarının doğrulanması için hizmet hesabını (aşağıda 5. adım) oluşturduktan sonra JSON dosyasının tüm içeriğini `GOOGLE_SERVICE_ACCOUNT` adıyla dördüncü gizli değişken olarak ekleyip iş akışını yeniden çalıştırın. Bu yapılmadan deneme hakları çalışır ama satın almalar doğrulanamaz.

Anahtarlar GitHub'da şifreli saklanır; depo herkese açık olsa da görünmez ve günlüklerde maskelenir. `server/` altındaki kod değiştiğinde iş akışı kendiliğinden yeniden çalışır.

## Elle kurulum (bilgisayardan)

Gerekenler: Node.js 20+ ve bir Cloudflare hesabı (ücretsiz).

### 1. Bağımlılıklar ve Cloudflare girişi

```bash
cd server
npm install
npx wrangler login
```

### 2. Veritabanı

```bash
npx wrangler d1 create arabacheck
```

Çıktıdaki `database_id` değerini `wrangler.toml` içindeki `BURAYA_D1_KIMLIGI` yerine yazın. Ardından tabloları oluşturun:

```bash
npm run db:init
```

### 3. Anthropic anahtarı

Anahtarı console.anthropic.com → API Keys bölümünden alın. Bu anahtarla yapılan okumaları siz ödersiniz; okuma başına yaklaşık 1–3 sent.

```bash
npx wrangler secret put ANTHROPIC_API_KEY
```

Komut anahtarı sorar. Anahtarı sohbete veya koda yazmayın.

### 4. Google Play ürünleri (Play Console → Para kazanma)

- **Abonelik:** Ürün kimliği `arabacheck_pro`. Aylık bir temel plan ekleyin; fiyatı istediğiniz zaman belirleyebilirsiniz.
- **Uygulama içi ürün:** Ürün kimliği `kredi_20` (20 okuma).

Ürün kimliklerini değiştirirseniz hem `wrangler.toml`'daki `SUB_PRODUCT` / `CREDIT_PRODUCTS` değerlerini, hem de `index.html` içindeki `PRO_SUB` / `PRO_CREDITS` değerlerini güncelleyin. Hak sayıları (`SUB_MONTHLY_READS`, `TRIAL_READS`, paket başına okuma) yalnızca `wrangler.toml`'dan değişir. Uygulama fiyatları Google Play'den okur.

### 5. Google Play doğrulaması için hizmet hesabı

1. Google Cloud Console'da bir proje seçin, **Google Play Android Developer API**'yi etkinleştirin.
2. IAM → Hizmet hesapları → yeni hesap oluşturun → Anahtarlar → JSON anahtarı indirin.
3. Play Console → Kullanıcılar ve izinler → bu hizmet hesabının e-postasını davet edin. Uygulama için şu izinleri verin:
   - "Finansal verileri görüntüleme"
   - "Siparişleri ve abonelikleri yönetme"
4. JSON dosyasının tamamını gizli değer olarak ekleyin:

   ```bash
   npx wrangler secret put GOOGLE_SERVICE_ACCOUNT < indirilen-anahtar.json
   ```

   Ardından JSON dosyasını bilgisayarınızdan silin.

### 6. Yayına alma

```bash
npm run deploy
```

Çıktıdaki adresi (`https://arabacheck.<hesabınız>.workers.dev`) `server/url.txt` dosyasına tek satır olarak yazın. Android derlemesi (`EDITION=release android/build.sh`) bu adresi uygulamaya ekler. Adres yoksa uygulama eskisi gibi kullanıcının kendi anahtarıyla çalışır.

## Deneme (gerçek ödeme olmadan)

`wrangler.toml`'da `TEST_PURCHASES = "1"` iken `test:` ile başlayan sahte satın alma jetonları kabul edilir. **Yayında mutlaka `"0"` olmalı.**

Play Console'daki "Lisans testi" hesaplarıyla yapılan satın almalar gerçek Google doğrulamasından geçer ama ücret alınmaz. Gerçek denemeyi bu hesaplarla yapın; uygulamayı Play'e en azından "Dahili test" kanalında yüklemek gerekir.

Yerelde:

```bash
printf 'ANTHROPIC_API_KEY=sk-ant-...\nTEST_PURCHASES=1\n' > .dev.vars
npx wrangler d1 migrations apply arabacheck --local
npm run dev
```

## Sınırlar ve güvenlik

- **İstek sınırları:** İstek başına en fazla 6 görüntü. Asistanda rapor özeti en fazla 8.000 karakter, soru en fazla 2.000 karakter, geçmiş en fazla 10 soru. Hesap başına günde en fazla 60 okuma/soru (abonelikte de). Aynı IP'den günde 5'ten fazla yeni hesaba deneme hakkı verilmez.
- **Sınırlı istek:** Okumada sunucu Claude'a yalnızca ilan okuma talimatını ve şemasını gönderir. Asistanda kullanıcı serbest soru yazabilir; sistem talimatı Claude'u araç alımı konusunda tutar ve her soru 1 hak düşürdüğü için başka amaçla kullanım sınırlıdır.
- **Abonelik taşınması:** Abonelik aynı anda tek hesaba bağlıdır. Uygulama yeniden kurulup "Satın alımları geri yükle" denirse yeni hesaba taşınır; o ayın kullanılmış hakları da birlikte taşınır.
- **Maliyet takibi:** Okuma kayıtları `reads` tablosunda tutulur:

  ```bash
  npx wrangler d1 execute arabacheck --remote --command "SELECT date(ts/1000,'unixepoch') d, COUNT(*), SUM(in_tokens), SUM(out_tokens) FROM reads GROUP BY d ORDER BY d DESC LIMIT 14"
  ```
