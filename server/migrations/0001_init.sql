-- Kullanıcı: cihazda oluşturulan anonim hesap (e-posta veya kişisel bilgi tutulmaz)
CREATE TABLE users (
  id TEXT PRIMARY KEY,
  token_hash TEXT NOT NULL UNIQUE,
  created INTEGER NOT NULL,
  credits INTEGER NOT NULL DEFAULT 0,       -- deneme + kredi paketleri
  sub_token TEXT,                            -- Google Play abonelik satın alma jetonu
  sub_product TEXT,
  sub_expiry INTEGER NOT NULL DEFAULT 0,     -- ms
  sub_period INTEGER NOT NULL DEFAULT 0,     -- hakkın sayıldığı dönemin bitişi (ms); değişince sayaç sıfırlanır
  sub_used INTEGER NOT NULL DEFAULT 0,
  sub_checked INTEGER NOT NULL DEFAULT 0     -- Google'a son soruluş (ms); süresi biten abonelik en fazla saatte bir yeniden sorulur
);
CREATE INDEX users_sub_token ON users(sub_token);
-- Tek seferlik satın almalar: aynı jeton iki kez hak vermesin
CREATE TABLE purchases (
  token TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  product TEXT NOT NULL,
  reads INTEGER NOT NULL,
  created INTEGER NOT NULL
);
-- Okuma kaydı (maliyet takibi)
CREATE TABLE reads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT NOT NULL,
  ts INTEGER NOT NULL,
  source TEXT NOT NULL,
  ok INTEGER NOT NULL,
  in_tokens INTEGER NOT NULL DEFAULT 0,
  out_tokens INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX reads_user_ts ON reads(user_id, ts);
-- Kayıt sınırı (aynı IP'den günde en fazla birkaç yeni hesap: deneme hakkının kötüye kullanımına karşı)
CREATE TABLE regs (
  ip TEXT NOT NULL,
  day TEXT NOT NULL,
  n INTEGER NOT NULL,
  PRIMARY KEY (ip, day)
);
