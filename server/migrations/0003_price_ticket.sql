-- Fiyat incelemesi: her başarılı yapay zekâ okuması, ek hak düşmeden tek bir fiyat incelemesi hakkı verir
ALTER TABLE reads ADD COLUMN price_used INTEGER NOT NULL DEFAULT 0;
