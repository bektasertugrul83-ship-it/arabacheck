-- Yapay zekâ cevabı bildirimleri (Play yapay zekâ içeriği politikası): kullanıcı uygunsuz/yanlış bir cevabı bildirir
CREATE TABLE reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT NOT NULL,
  ts INTEGER NOT NULL,
  reason TEXT NOT NULL,
  answer TEXT NOT NULL,      -- bildirilen asistan cevabı (en fazla 2000 karakter)
  question TEXT              -- cevabın sorusu (en fazla 1000 karakter)
);
CREATE INDEX reports_ts ON reports(ts);
