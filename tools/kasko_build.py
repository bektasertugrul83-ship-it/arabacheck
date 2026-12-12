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
    "VOLVO": ["Volvo"], "XPENG": ["XPeng"], "GREAT WALL": ["Haval"], "ZEEKR": ["Zeekr"],
}

# Listede başka başlık altında olan ya da başlığından yalnızca belirli tipleri alınan araçlar:
# (TSB marka, tip regex (norm edilmiş ad), uygulama markası, model). Kamyon, otobüs, traktör, karavan,
# ATV ve motosikletler alınmaz; MOTORSIKLET başlığından yalnızca dört tekerli (L6e/L7e) araçlar alınır.
ROUTES = [
 ("MOTORSIKLET", r"^bajaj q[o]?ute\b", "Bajaj", "Qute"),
 ("ALPINE", r"^a\s?110", "Alpine", "A110"), ("ALPINE", r"^a\s?290", "Alpine", "A290"), ("ALPINE", r"^a\s?390", "Alpine", "A390"),
 ("BUICK", r"^enclave", "Buick", "Enclave"), ("BUICK", r"^encore", "Buick", "Encore"),
 ("CATERHAM", r"seven", "Caterham", "Seven"),
 ("DAIHATSU", r"^terios", "Daihatsu", "Terios"), ("DAIHATSU", r"^materia", "Daihatsu", "Materia"),
 ("FISKER", r"^karma", "Fisker", "Karma"),
 ("FORTHING", r"^t5", "Forthing", "T5 EVO"), ("FORTHING", r"u.?tour", "Forthing", "U-Tour"),
 ("FOTON", r"^tunland", "Foton", "Tunland"),
 ("GAZ", r"^gazelle", "GAZ", "Gazelle"),
 ("GMC", r"^sierra", "GMC", "Sierra"), ("GMC", r"^yukon", "GMC", "Yukon"), ("GMC", r"^savana", "GMC", "Savana"),
 ("GMC", r"^canyon", "GMC", "Canyon"), ("GMC", r"^terrain", "GMC", "Terrain"), ("GMC", r"^acadia", "GMC", "Acadia"), ("GMC", r"^hummer", "GMC", "Hummer EV"),
 ("IKCO", r"^samand", "IKCO", "Samand"), ("IKCO", r"^soren", "IKCO", "Soren"), ("IKCO", r"^dena", "IKCO", "Dena"),
 ("KARSAN", r"^j10", "Karsan", "J10"), ("KARSAN", r"^jest", "Karsan", "Jest"),
 ("LINCOLN", r"^navigator", "Lincoln", "Navigator"), ("LINCOLN", r"^aviator", "Lincoln", "Aviator"), ("LINCOLN", r"^nautilus", "Lincoln", "Nautilus"),
 ("LINCOLN", r"^mkc", "Lincoln", "MKC"), ("LINCOLN", r"^mkt", "Lincoln", "MKT"),
 ("LOTUS", r"^elise", "Lotus", "Elise"), ("LOTUS", r"^exige", "Lotus", "Exige"), ("LOTUS", r"^evora", "Lotus", "Evora"),
 ("LOTUS", r"^emira", "Lotus", "Emira"), ("LOTUS", r"^eletre", "Lotus", "Eletre"),
 ("LUCID", r"(^air|touring)", "Lucid", "Air"),
 ("MAXUS", r"^e.?deliver", "Maxus", "eDeliver"), ("MAXUS", r"^deliver", "Maxus", "Deliver"),
 ("MAYBACH", r"^62", "Maybach", "62"),
 ("MCLAREN", r"^620", "McLaren", "620R"), ("MCLAREN", r"^gt\b", "McLaren", "GT"), ("MCLAREN", r"^720", "McLaren", "720S"), ("MCLAREN", r"^750", "McLaren", "750S"),
 ("MORGAN", r"plus four", "Morgan", "Plus Four"), ("MORGAN", r"plus six", "Morgan", "Plus Six"), ("MORGAN", r"^roadster", "Morgan", "Roadster"),
 ("PIAGGIO", r"^porter", "Piaggio", "Porter"), ("PIAGGIO", r"^ape", "Piaggio", "Ape"),
 ("POLESTAR", r"\b2\b", "Polestar", "2"),
 ("RAVON", r"^r4", "Ravon", "R4"),
 ("SERES", r"seres 3", "DFSK", "Seres 3"),
 ("SWM", r"^g01", "SWM", "G01"), ("SWM", r"^g03", "SWM", "G03"), ("SWM", r"^g05", "SWM", "G05"), ("SWM", r"^x30", "SWM", "X30L"),
 ("TATA", r"^indigo", "Tata", "Indigo"), ("TATA", r"^vista", "Tata", "Vista"), ("TATA", r"^manza", "Tata", "Manza"),
 ("TATA", r"^marina", "Tata", "Marina"), ("TATA", r"^xenon", "Tata", "Xenon"),
 ("TENAX", r"^c35", "Tenax", "C35"), ("TENAX", r"^v35", "Tenax", "V35"),
 ("TRUMPCHI/GAC", r"aion s", "GAC", "Aion S"), ("TRUMPCHI/GAC", r"aion v", "GAC", "Aion V"),
 ("VOYAH", r"^free", "Voyah", "Free"), ("VOYAH", r"^dream", "Voyah", "Dream"),
 ("LEVC", r"^tx", "LEVC", "TX"),
 ("WIESMANN", r"^gt", "Wiesmann", "GT"),
 ("KTM", r"^x.?bo", "KTM", "X-Bow"),
 ("ORA", r"good cat", "ORA", "Good Cat"),
 ("NETA", r"^u\b", "Neta", "U"),
 ("FANGCHENGBAO", r"leopard", "Fangchengbao", "Leopard"),
 ("ROX", r"polarstone", "ROX", "Polarstone"),
 ("POLESTONES", r".", "Polestones", "01"),
 ("HAIMA", r"^7\b", "Haima", "7"),
 ("ZHIDOU", r"d2", "Zhidou", "D2S"),
 ("XEV", r"iev7", "XEV", "iEV7S"),
 ("EVEASY", r"limo", "Eveasy", "Limo"),
 ("NIEVE", r"evzoom", "Nieve", "Evzoom"),
 ("WMA", r"^w5", "WMA", "W5"),
 ("CENNTRO", r"^metro", "Cenntro", "Metro"), ("CENNTRO", r"^ls\s?260", "Cenntro", "Logistar 260"),
 ("FARIZON AUTO", r"v6e|ve11", "Farizon", "V6E"),
 ("EMT", r"traceev", "EMT", "Traceev"),
 ("RELIVE", r"^t7", "Relive", "T7"),
 ("PILOTCAR", r"p.?1000", "Pilotcar", "P-1000"),
 ("CHANGAN", r"kamyonet", "Changan", "Kamyonet"),
 ("JAC", r"kamyonet", "JAC", "Kamyonet"),
 ("FAW", r"jiabao", "FAW", "Jiabao"), ("FAW", r"kamyonet|panelvan|camlivan", "FAW", "Kamyonet"),
 ("DFM", r"^succe", "DFM", "Succe"), ("DFM", r"^rich", "DFM", "Rich"), ("DFM", r"maximus", "DFM", "Maximus"), ("DFM", r"(mini |cift kabin|panelvan)", "DFM", "Mini Kamyonet"),
 # Motosiklet başlığı altındaki dört tekerli (L6e/L7e) elektrikli araçlar
 ("MOTORSIKLET", r"^arora ar.?ev", "Arora", "AR-EV"), ("MOTORSIKLET", r"^arora galaxy", "Arora", "Galaxy"), ("MOTORSIKLET", r"^arora s1\b", "Arora", "S1"),
 ("MOTORSIKLET", r"^arora nostalji \(l7e", "Arora", "Nostalji"), ("MOTORSIKLET", r"^arora e.?pick", "Arora", "E-Pick Up"),
 ("MOTORSIKLET", r"^(micro )?microlino", "Microlino", "Microlino"),
 ("MOTORSIKLET", r"^citroen ami\b", "Citroen", "Ami"),
 ("MOTORSIKLET", r"^pilotcar pc.?2", "Pilotcar", "PC-2"), ("MOTORSIKLET", r"^pilotcar pc.?4", "Pilotcar", "PC-4"),
 ("MOTORSIKLET", r"^pilotcar pc.?w", "Pilotcar", "PC-W"), ("MOTORSIKLET", r"^pilotcar p.?1000", "Pilotcar", "P-1000"),
 ("MOTORSIKLET", r"^rainwoll rw\s?10", "Rainwoll", "RW10"), ("MOTORSIKLET", r"^rainwoll rw\s?20", "Rainwoll", "RW20"),
 ("MOTORSIKLET", r"^rainwoll rw\s?50", "Rainwoll", "RW50"), ("MOTORSIKLET", r"^rainwoll rino", "Rainwoll", "Rino"),
 ("MOTORSIKLET", r"^relive baw", "Relive", "BAW 1"), ("MOTORSIKLET", r"^relive n1", "Relive", "N1"),
 ("MOTORSIKLET", r"^renli rl\s?500", "Renli", "RL500"), ("MOTORSIKLET", r"^renli rl\s?1100", "Renli", "RL1100"),
 ("MOTORSIKLET", r"^tazzari", "Tazzari", "Minimax"),
 ("MOTORSIKLET", r"^karea", "Karea", "KL1"),
 ("MOTORSIKLET", r"^green car", "Green Car", "Lvtong"),
 ("MOTORSIKLET", r"^volta v1", "Volta", "V1"),
 ("MOTORSIKLET", r"^silence s04", "Silence", "S04"),
 ("MOTORSIKLET", r"^beemobs", "Beemobs", "Bee 1"),
 ("MOTORSIKLET", r"^jiayuan eidola", "Jiayuan", "Eidola"), ("MOTORSIKLET", r"^jiayuan jy", "Jiayuan", "JY1320"),
 ("MOTORSIKLET", r"^luqi ev\s?400", "Luqi", "EV400"), ("MOTORSIKLET", r"^luqi ev\s?300", "Luqi", "EV300"),
 ("MOTORSIKLET", r"^regis motors epic", "Regis", "Epico"), ("MOTORSIKLET", r"^regis motors kompakt", "Regis", "Kompakt"),
 ("MOTORSIKLET", r"^neomor", "Neomor", "D01"),
 ("MOTORSIKLET", r"^cleanvac", "Cleanvac", "eMicro"),
 ("MOTORSIKLET", r"^falcon amigo", "Falcon", "Amigo"),
 ("MOTORSIKLET", r"^skyjet t1", "Skyjet", "T1"),
 ("MOTORSIKLET", r"^motolux wow.?01", "Motolux", "WOW-01"),
 ("MOTORSIKLET", r"^aos big", "AOS", "Big.e"),
 ("MOTORSIKLET", r"^goupil g3", "Goupil", "G3"), ("MOTORSIKLET", r"^goupil g4", "Goupil", "G4"), ("MOTORSIKLET", r"^goupil g5", "Goupil", "G5"),
 ("MOTORSIKLET", r"^baw pony", "BAW", "Pony"),
 ("MOTORSIKLET", r"^xev baw kitty", "XEV", "Kitty"),
 ("MOTORSIKLET", r"^cenntro avantier", "Cenntro", "Avantier"),
 ("MOTORSIKLET", r"^nieve n1", "Nieve", "N1"),
 ("MOTORSIKLET", r"^rks a1", "RKS", "A1"),
]
ROUTE_SRC = {x[0] for x in ROUTES}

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
    """Başka marka başlığı altında listelenen tipler: Abarth (FIAT altında) ve ROUTES listesi."""
    t = norm(tip)
    if tb in ("FIAT", "TOFAS-FIAT") and re.search(r"\babart?h?\b", t):
        m = "500e" if re.search(r"\b500\s?e\b", t) else "600e" if re.search(r"\b600\s?e\b", t) else \
            "695" if "695" in t else "124 Spider" if "124" in t else "595"
        return ("Abarth", m) if m in db.get("Abarth", []) else None
    for src, rx, b, m in ROUTES:
        if src == tb and re.search(rx, t) and m in db.get(b, []):
            return (b, m)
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
        if tb not in BRANDS and tb not in ROUTE_SRC:
            continue
        vals = [int(round((x or 0) / 1000)) for x in r[4:4 + len(years)]]
        if not any(vals):
            continue
        tip = str(r[3]).strip()
        first = next(i for i, v in enumerate(vals) if v)
        last = max(i for i, v in enumerate(vals) if v)
        entry = [tip, first] + vals[first:last + 1]
        hit = route(tb, tip, db) or (match_model(BRANDS[tb], db, tb, tip) if tb in BRANDS else None)
        if not hit and tb not in BRANDS:
            continue   # yalnızca belirli tipleri alınan başlıklar (motosiklet, otobüs vb. atlanır)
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
