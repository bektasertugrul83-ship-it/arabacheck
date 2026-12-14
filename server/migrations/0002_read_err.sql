-- Başarısız okumalarda Claude'un hata mesajı (kullanıcı içeriği içermez; tanılama için)
ALTER TABLE reads ADD COLUMN err TEXT;
