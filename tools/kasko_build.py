#!/usr/bin/env python3
"""TSB kasko değer listesini (xlsx) uygulamanın okuyacağı kasko.js dosyasına çevirir.

Kullanım:  python3 tools/kasko_build.py Kasko_YYYYMMDD.xlsx [kasko.js]

- Yalnızca uygulamanın tanıdığı binek/hafif ticari markalar alınır (traktör, motosiklet, kamyon atlanır).
- Her satır uygulamadaki marka/modele eşlenir; eşlenemeyenler "Marka|*" altında tutulur
  (model listede yoksa ilan metnine göre yine bulunabilsin diye).
- Değerler bin TL olarak, ilk dolu yıldan itibaren saklanır: [tip adı, ilk yıl sırası, değer...]
"""
import json, re, sys, unicodedata, os

import openpyxl

# TSB marka adı -> uygulamadaki marka(lar)
BRANDS = {
    "ALFA ROMEO": ["Alfa Romeo"], "ASTON MARTIN": ["Aston Martin"], "AUDI": ["Audi"], "BENTLEY": ["Bentley"],
    "BMW": ["BMW"], "BYD": ["BYD"], "CADILLAC": ["Cadillac"], "CHERY": ["Chery"], "CHEVROLET": ["Chevrolet"],
    "CHRYSLER": ["Chrysler", "Jeep", "Dodge"], "CITROEN": ["Citroen"], "CUPRA": ["Cupra"], "DACIA": ["Dacia"],
    "DAEWOO": ["Daewoo"], "DFSK": ["DFSK"], "DODGE/USA": ["Dodge", "Chrysler", "Jeep"], "DS": ["DS"],
    "FERRARI": ["Ferrari"], "FIAT": ["Fiat"], "TOFAS-FIAT": ["Fiat", "Tofaş"], "FORD": ["Ford"], "FORD /USA": ["Ford"],
    "GEELY": ["Geely"], "HONDA": ["Honda"], "HONGQI": ["Hongqi"], "HYUNDAI": ["Hyundai"], "INFINITI": ["Infiniti"],
    "ISUZU": ["Isuzu"], "OTOYOL\\IVECO\\FIAT": ["Iveco"], "JAECOO": ["Jaecoo"], "JAGUAR": ["Jaguar"], "KIA": ["Kia"],
    "LADA": ["Lada"], "LAMBORGHINI": ["Lamborghini"], "LANCIA": ["Lancia"], "LAND ROVER": ["Land Rover"],
    "RANGE ROVER": ["Land Rover"], "LEAPMOTOR": ["Leapmotor"], "LEXUS": ["Lexus"], "LYNK-CO": ["Lynk & Co"],
    "MG": ["MG"], "MASERATI": ["Maserati"], "MAZDA": ["Mazda"], "MERCEDES": ["Mercedes-Benz"], "MINI": ["Mini"],
    "MITSUBISHI": ["Mitsubishi"], "NISSAN": ["Nissan"], "OMODA": ["Omoda"], "OPEL": ["Opel"], "PEUGEOT": ["Peugeot"],
    "PORSCHE": ["Porsche"], "PROTON": ["Proton"], "RENAULT": ["Renault", "Dacia"], "RENAULT (OYAK)": ["Renault"],
    "ROLLS-ROYCE": ["Rolls-Royce"], "SAAB": ["Saab"], "SEAT": ["Seat"], "SKODA": ["Skoda"], "SKYWELL": ["Skywell"],
    "SMART": ["Smart"], "SSANGYONG": ["SsangYong"], "KGMOBILITY": ["SsangYong"], "SUBARU": ["Subaru"],
    "SUZUKI": ["Suzuki"], "TESLA": ["Tesla"], "TOGG": ["Togg"], "TOYOTA": ["Toyota"], "VOLKSWAGEN": ["Volkswagen"],
    "VOLVO": ["Volvo"], "MOTORSIKLET": ["Bajaj"], "XPENG": ["XPeng"], "GREAT WALL": ["Haval"], "ZEEKR": ["Zeekr"],
}

def norm(s):
    s = str(s).replace("İ", "i").replace("I", "ı").lower()
    s = s.translate(str.maketrans("ıışğüöçë", "iisguoce"))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9.]+", " ", s).strip()

def key(s):
    return re.sub(r"[^a-z0-9]", "", norm(s))

def load_db(path):
    with open(path, encoding="utf-8") as f:
        html = f.read()
    # DB ve DB_EXTRA içindeki "Marka":{grp:..,models:{"Model":[..],...}} kalıplarını oku
    db = {}
    for m in re.finditer(r'^\s*"([^"]+)":\{grp:"[^"]*",models:\{(.*?)\}\},?\s*$', html, re.M):
        brand = m.group(1)
        models = re.findall(r'"([^"]+)":\[', m.group(2))
        db.setdefault(brand, [])
        for x in models:
            if x not in db[brand]:
                db[brand].append(x)
    return db

def special(brand, t):
    """Adı modelden farklı yazılan markalar için model adı üret."""
    if brand == "BMW":
        m = re.match(r"^(?:m)?([1-8])(\d\d)?\s?(?:[a-z]{0,3})\b", t)
        if m and (m.group(2) or t.startswith("m")):
            return m.group(1) + " Serisi"
    if brand == "BMW":
        m = re.match(r"^m\s?([1-8])\d\d", t)
        if m:
            return m.group(1) + " Serisi"
    if brand == "Mercedes-Benz":
        if re.match(r"^amg gt\b", t):
            return "AMG GT"
        t = re.sub(r"^(mercedes\s+)?(amg|maybach)\s+", "", t)
        m = re.match(r"^(a|b|c|e|s|g|v|x|r)\s?(\d{2,3}[a-z]?|amg|maybach)\b", t)
        if m:
            return m.group(1).upper() + " Serisi"
    if brand == "Audi":
        m = re.match(r"^(?:rs|s)\s?(q)?\s?(\d)\b", t)
        if m:
            return ("Q" if m.group(1) else "A") + m.group(2)
        if re.match(r"^tts?\b", t):
            return "TT"
    return None

def variants(app_brands, t):
    """Tip adının başındaki marka adı ve ön ekleri (ör. "MINI COOPER", "JEEP RENEGADE", "E-2008") ayıkla."""
    out = [t]
    for b in app_brands:
        nb = norm(b)
        if t.startswith(nb + " ") or (t.startswith(nb) and len(t) > len(nb) and t[len(nb)] != " " and b in ("Jeep",)):
            out.append(t[len(nb):].strip())
    # yazım farkları: "MERCEDES-AMG CLA 45", "MINI ONE", "JCW", "MINICOOPERCOUNTRYMAN"
    for x in list(out):
        y = re.sub(r"^(mercedes\s?amg|mercedesamg|amg)\s+(?!gt\b)", "", x)
        y = re.sub(r"^(mini\s?)?(one|jcw|john cooper works|cooper s)\b", "cooper", y)
        y = re.sub(r"^mini\s?co+per\s?countryman", "countryman", y)
        y = re.sub(r"^miini\b", "mini", y)
        if y != x:
            out.append(y)
    for pre in ("e ", "mc ", "the "):
        for x in list(out):
            if x.startswith(pre):
                out.append(x[len(pre):])
    return out

def match_model(app_brands, db, tsb_brand, tip):
    t = norm(tip)
    t = re.sub(r"^(yeni|new)\s+", "", t)
    if tsb_brand == "RANGE ROVER" and not t.startswith("range rover"):
        t = "range rover " + t
    for t in variants(app_brands, t):
        hit = match_one(app_brands, db, t)
        if hit:
            return hit
    return None

def route(tb, tip, db):
    """Başka marka başlığı altında listelenen tipler: Abarth (FIAT altında), Bajaj Qute (MOTORSIKLET altında)."""
    t = norm(tip)
    if tb in ("FIAT", "TOFAS-FIAT") and re.search(r"\babart?h?\b", t):
        m = "500e" if re.search(r"\b500\s?e\b", t) else "600e" if re.search(r"\b600\s?e\b", t) else \
            "695" if "695" in t else "124 Spider" if "124" in t else "595"
        return ("Abarth", m) if m in db.get("Abarth", []) else None
    if tb == "MOTORSIKLET" and re.match(r"^bajaj q[o]?ute\b", t) and "Qute" in db.get("Bajaj", []):
        return ("Bajaj", "Qute")
    return None

def match_one(app_brands, db, t):
    if "Mini" in app_brands:
        for m in ("Countryman", "Clubman", "Paceman", "Aceman"):
            if m.lower() in t.replace(" ", ""):
                return "Mini", m
    for b in app_brands:
        s = special(b, t)
        if s and s in db.get(b, []):
            return b, s
    best = None
    for b in app_brands:
        for m in db.get(b, []):
            k = norm(m)
            # "RX200t", "NX 350h": yalnız harfli model adının hemen ardından rakam gelebilir
            if t == k or (t.startswith(k) and (not t[len(k)].isalnum() or (k.isalpha() and len(k) >= 2 and t[len(k)].isdigit()))):
                if not best or len(k) > len(norm(best[1])):
                    best = (b, m)
            # boşluksuz yazım (ör. "T-ROC" / "TROC", "C-HR" / "CHR")
            kk = key(m)
            tt = key(t)
            if not best and len(kk) >= 3 and tt.startswith(kk) and re.match(r"^" + r"\s?".join(map(re.escape, kk)) + r"\b", t):
                best = (b, m)
    return best

def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..", "kasko.js")
    db = load_db(os.path.join(os.path.dirname(__file__), "..", "index.html"))
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    title = str(rows[0][0] or "").strip()
    head = rows[1]
    years = [int(y) for y in head[4:] if y]
    data, unmatched = {}, {}
    n_ok = n_un = 0
    for r in rows[2:]:
        tb = str(r[2] or "").strip()
        if tb not in BRANDS:
            continue
        vals = [int(round((x or 0) / 1000)) for x in r[4:4 + len(years)]]
        if not any(vals):
            continue
        tip = str(r[3]).strip()
        first = next(i for i, v in enumerate(vals) if v)
        last = max(i for i, v in enumerate(vals) if v)
        entry = [tip, first] + vals[first:last + 1]
        hit = route(tb, tip, db) or (None if tb == "MOTORSIKLET" else match_model(BRANDS[tb], db, tb, tip))
        if not hit and tb == "MOTORSIKLET":
            continue   # motosikletler alınmaz (yalnızca dört tekerli Bajaj Qute)
        if hit:
            data.setdefault(hit[0] + "|" + hit[1], []).append(entry); n_ok += 1
        else:
            data.setdefault(BRANDS[tb][0] + "|*", []).append(entry); n_un += 1
            unmatched.setdefault(tb, []).append(tip)
    js = "/* TSB kasko değer listesi (" + title + ") — tools/kasko_build.py ile üretildi, elle düzenlemeyin. Değerler bin TL. */\n"
    js += "window.KASKO=" + json.dumps({"title": title, "y0": years[0], "n": len(years), "d": data},
                                       ensure_ascii=False, separators=(",", ":")) + ";\n"
    with open(out, "w", encoding="utf-8") as f:
        f.write(js)
    print(f"{title}: {n_ok} tip eşlendi, {n_un} tip marka altında ({len(data)} grup), {len(js)//1024} KB -> {out}")
    if "-v" in sys.argv:
        for tb, tips in sorted(unmatched.items(), key=lambda x: -len(x[1])):
            firsts = {}
            for t in tips:
                w = " ".join(norm(t).split()[:2])
                firsts[w] = firsts.get(w, 0) + 1
            print(tb, len(tips), sorted(firsts.items(), key=lambda x: -x[1])[:12])

if __name__ == "__main__":
    main()
