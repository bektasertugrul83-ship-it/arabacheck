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

# Normal eşleşmede bulunamayan tipler: yazım hataları / bitişik yazımlar ve uygulamaya ayrıca eklenmiş modeller.
# (listedeki markanın uygulamadaki adı, tip regex, hedef marka, model)
FIXES = [
 ("Alfa Romeo", r"^4c\b", "Alfa Romeo", "4C"), ("Alfa Romeo", r"^stevio", "Alfa Romeo", "Stelvio"),
 ("Aston Martin", r"vantage", "Aston Martin", "Vantage"), ("Aston Martin", r"^db9", "Aston Martin", "DB9"),
 ("Aston Martin", r"^dbs\b", "Aston Martin", "DBS"), ("Aston Martin", r"^rapide", "Aston Martin", "Rapide"),
 ("Aston Martin", r"^virage", "Aston Martin", "Virage"), ("Aston Martin", r"^vanquish", "Aston Martin", "Vanquish"),
 ("Aston Martin", r"^db12", "Aston Martin", "DB12"), ("Aston Martin", r"^cg\b", "Aston Martin", "Cygnet"),
 ("Audi", r"^r?s e.?tron gt", "Audi", "e-tron GT"), ("Audi", r"^ttr", "Audi", "TT"), ("Audi", r"^a8l", "Audi", "A8"),
 ("Audi", r"^a5\s?sportback", "Audi", "A5"), ("Audi", r"^q5\s?sportback", "Audi", "Q5"),
 ("BMW", r"^i8", "BMW", "i8"), ("BMW", r"^alpin[ae] [bd]3", "BMW", "3 Serisi"), ("BMW", r"^alpina b4", "BMW", "4 Serisi"),
 ("BMW", r"^alpina b8", "BMW", "8 Serisi"), ("BMW", r"^1m\b", "BMW", "1 Serisi"), ("BMW", r"^i3s", "BMW", "i3"), ("BMW", r"^xm\b", "BMW", "XM"),
 ("BYD", r"^song plus", "BYD", "Song Plus"), ("BYD", r"^song l", "BYD", "Song L"), ("BYD", r"^leopard", "BYD", "Leopard 5"),
 ("Bentley", r"^mulsanne", "Bentley", "Mulsanne"),
 ("Cadillac", r"^ct6", "Cadillac", "CT6"), ("Cadillac", r"^xt5", "Cadillac", "XT5"), ("Cadillac", r"srx", "Cadillac", "SRX"), ("Cadillac", r"^lyriq", "Cadillac", "Lyriq"),
 ("Chery", r"^kimo", "Chery", "Kimo"), ("Chery", r"^alia", "Chery", "Alia"), ("Chery", r"^tiggo\s?3", "Chery", "Tiggo 3"),
 ("Chery", r"^niche", "Chery", "Niche"), ("Chery", r"^chance", "Chery", "Chance"), ("Chery", r"^taxim", "Chery", "Taxim"),
 ("Chevrolet", r"^silverado", "Chevrolet", "Silverado"), ("Chevrolet", r"^suburban", "Chevrolet", "Suburban"),
 ("Chevrolet", r"^express", "Chevrolet", "Express"), ("Chevrolet", r"^impala", "Chevrolet", "Impala"),
 ("Chevrolet", r"^avalanche", "Chevrolet", "Avalanche"), ("Chevrolet", r"^menlo", "Chevrolet", "Menlo"),
 ("Chevrolet", r"^trailblazer", "Chevrolet", "Trailblazer"), ("Chevrolet", r"^equinox", "Chevrolet", "Equinox"),
 ("Chrysler", r"^jeep\s?g(rand)?\.?\s?cherokee|^jeepgrandcherokee", "Jeep", "Grand Cherokee"),
 ("Chrysler", r"^grand voyager", "Chrysler", "Grand Voyager"), ("Chrysler", r"^pacifica", "Chrysler", "Pacifica"),
 ("Citroen", r"^ds4", "DS", "DS 4"), ("Citroen", r"^ds3", "DS", "DS 3"), ("Citroen", r"^ds5", "DS", "DS 5"),
 ("Citroen", r"^grand c4", "Citroen", "C4 Picasso"), ("Citroen", r"^c ell?y", "Citroen", "C-Elysee"),
 ("Citroen", r"^c3\s?aircross", "Citroen", "C3 Aircross"), ("Citroen", r"^c5\s?aircross", "Citroen", "C5 Aircross"),
 ("DFSK", r"^mega van", "DFSK", "Mega Van"), ("DFSK", r"maxi\b", "DFSK", "Maxi"), ("DFSK", r"^k01", "DFSK", "K01"),
 ("DFSK", r"^c3\d", "DFSK", "C35"), ("DFSK", r"^ec3\d", "DFSK", "EC35"), ("DFSK", r"^e5\b", "DFSK", "E5"), ("DFSK", r"^fengon", "DFSK", "Fengon"),
 ("DS", r"^ds7", "DS", "DS 7"), ("DS", r"^no8", "DS", "No8"), ("DS", r"^no4", "DS", "No4"),
 ("Dodge", r"^challan?ger", "Dodge", "Challenger"), ("Dodge", r"^grand caravan", "Dodge", "Grand Caravan"), ("Dodge", r"^durango", "Dodge", "Durango"),
 ("Ferrari", r"^599", "Ferrari", "599"), ("Ferrari", r"^488", "Ferrari", "488"), ("Ferrari", r"^849", "Ferrari", "849 Testarossa"),
 ("Ferrari", r"^california", "Ferrari", "California"), ("Ferrari", r"^458", "Ferrari", "458"), ("Ferrari", r"^ff\b", "Ferrari", "FF"),
 ("Ferrari", r"^f12", "Ferrari", "F12"), ("Ferrari", r"^gtc4", "Ferrari", "GTC4Lusso"), ("Ferrari", r"^12\s?cilindri", "Ferrari", "12Cilindri"),
 ("Ferrari", r"^amalfi", "Ferrari", "Amalfi"),
 ("Fiat", r"^my fiorino", "Fiat", "Fiorino"), ("Fiat", r"^500x", "Fiat", "500X"), ("Fiat", r"^500l", "Fiat", "500L"),
 ("Fiat", r"^500c", "Fiat", "500"), ("Fiat", r"^500\s?e\b", "Fiat", "500e"), ("Fiat", r"^600\s?e\b", "Fiat", "600"),
 ("Fiat", r"^pratico(?!.*karavan)", "Fiat", "Pratico"), ("Fiat", r"^124 spider", "Fiat", "124 Spider"),
 ("Fiat", r"^ulysse", "Fiat", "Ulysse"), ("Fiat", r"^grande panda", "Fiat", "Grande Panda"),
 ("Ford", r"^(t\.?\s?connect|transit\s?connect|transitconnect)", "Ford", "Connect"),
 ("Ford", r"^tourneo\s?connect|^tourneoconnect", "Ford", "Tourneo Connect"),
 ("Ford", r"^(transit\s?custom|t\.\s?custom)", "Ford", "Custom"), ("Ford", r"^tourneo\s?custom", "Ford", "Tourneo Custom"),
 ("Ford", r"^tourneo\s?courier|^e journey courier", "Ford", "Tourneo Courier"), ("Ford", r"^transit\s?courier", "Ford", "Courier"),
 ("Ford", r"^(tran|trans|tra|tr)\.|^tr\. |^transit(van|kamyonet|minibus|k\.net|cift)", "Ford", "Transit"),
 ("Ford", r"^tran\. |^trans\. ", "Ford", "Transit"),
 ("Ford", r"^grand c.?max", "Ford", "C-Max"), ("Ford", r"^f\s?150", "Ford", "F-150"), ("Ford", r"^my fiesta", "Ford", "Fiesta"),
 ("Ford", r"^bronco sport", "Ford", "Bronco Sport"), ("Ford", r"^bronco", "Ford", "Bronco"), ("Ford", r"^capri", "Ford", "Capri"),
 ("Ford", r"^escape", "Ford", "Escape"), ("Ford", r"^flex", "Ford", "Flex"), ("Ford", r"^gt$", "Ford", "GT"), ("Ford", r"^expedition", "Ford", "Expedition"),
 ("Geely", r"^fc\b", "Geely", "FC"),
 ("Honda", r"^cr z", "Honda", "CR-Z"), ("Honda", r"^type r", "Honda", "Civic"), ("Honda", r"^elysion", "Honda", "Elysion"),
 ("Honda", r"^nsx", "Honda", "NSX"), ("Honda", r"^honda e$", "Honda", "e"),
 ("Hongqi", r"^h9", "Hongqi", "H9"),
 ("Hyundai", r"^h350", "Hyundai", "H350"), ("Hyundai", r"^h\s?100", "Hyundai", "H100"), ("Hyundai", r"^genesis", "Hyundai", "Genesis"),
 ("Hyundai", r"^creta", "Hyundai", "Creta"), ("Hyundai", r"^grandeur", "Hyundai", "Grandeur"), ("Hyundai", r"^ix55", "Hyundai", "ix55"),
 ("Hyundai", r"^equus", "Hyundai", "Equus"),
 ("Infiniti", r"^fx", "Infiniti", "FX"), ("Infiniti", r"^q60", "Infiniti", "Q60"), ("Infiniti", r"^m\s?3", "Infiniti", "M"),
 ("Infiniti", r"^g\s?37|^gs 37", "Infiniti", "G"), ("Infiniti", r"^ex\b", "Infiniti", "EX"), ("Infiniti", r"^qx80", "Infiniti", "QX80"),
 ("Iveco", r"^daily|^50\s?c\b", "Iveco", "Daily"),
 ("Jaguar", r"^xk", "Jaguar", "XK"),
 ("Kia", r"^bongo", "Kia", "Bongo"), ("Kia", r"^ev2", "Kia", "EV2"), ("Kia", r"^magentis", "Kia", "Optima"),
 ("Kia", r"^seltos", "Kia", "Seltos"), ("Kia", r"^cadenza", "Kia", "Cadenza"),
 ("Lada", r"4x4", "Lada", "Niva"), ("Lada", r"^priora", "Lada", "Priora"),
 ("Lamborghini", r"^gallardo", "Lamborghini", "Gallardo"), ("Lamborghini", r"^aventador", "Lamborghini", "Aventador"),
 ("Lamborghini", r"^temerario", "Lamborghini", "Temerario"),
 ("Lancia", r"^voyager", "Lancia", "Voyager"),
 ("Lexus", r"^gs", "Lexus", "GS"), ("Lexus", r"^lc", "Lexus", "LC"), ("Lexus", r"^rz", "Lexus", "RZ"), ("Lexus", r"^rc", "Lexus", "RC"), ("Lexus", r"^lx", "Lexus", "LX"),
 ("MG", r"^ehs", "MG", "HS"), ("MG", r"^mg7", "MG", "MG7"),
 ("Maserati", r"^gran\s?cabrio", "Maserati", "GranCabrio"), ("Maserati", r"^quattrop", "Maserati", "Quattroporte"),
 ("Mercedes-Benz", r"^mercedes amg gt|^mercedes amg 63", "Mercedes-Benz", "AMG GT"), ("Mercedes-Benz", r"^mercedes amg cle|^cle\b", "Mercedes-Benz", "CLE"),
 ("Mercedes-Benz", r"^e?sprinter|^spinter(?!.*otobus)", "Mercedes-Benz", "Sprinter"), ("Mercedes-Benz", r"^sls", "Mercedes-Benz", "SLS AMG"),
 ("Mercedes-Benz", r"^glk", "Mercedes-Benz", "GLK"), ("Mercedes-Benz", r"^viano", "Mercedes-Benz", "Viano"),
 ("Mercedes-Benz", r"^eqv|^v klasse|^v classe", "Mercedes-Benz", "V Serisi"), ("Mercedes-Benz", r"maybach sl\b", "Mercedes-Benz", "SL"),
 ("Mercedes-Benz", r"maybach gls", "Mercedes-Benz", "GLS"), ("Mercedes-Benz", r"^mclaren mp4", "McLaren", "MP4-12C"),
 ("Mercedes-Benz", r"^mclaren 650", "McLaren", "650S"),
 ("Mitsubishi", r"^l200", "Mitsubishi", "L200"), ("Mitsubishi", r"^l300", "Mitsubishi", "L300"),
 ("Nissan", r"^gt r", "Nissan", "GT-R"), ("Nissan", r"^np\s?300", "Nissan", "Navara"), ("Nissan", r"^sentra", "Nissan", "Sentra"),
 ("Nissan", r"^primastar", "Nissan", "Primastar"), ("Nissan", r"^altima", "Nissan", "Altima"), ("Nissan", r"^armada", "Nissan", "Armada"),
 ("Nissan", r"^rogue", "Nissan", "Rogue"), ("Nissan", r"^400z", "Nissan", "Z"),
 ("Opel", r"^ampera", "Opel", "Ampera"), ("Opel", r"^insignia", "Opel", "Insignia"), ("Opel", r"^crossland", "Opel", "Crossland"),
 ("Peugeot", r"^4007", "Peugeot", "4007"), ("Peugeot", r"^expert\s?traveller", "Peugeot", "Traveller"), ("Peugeot", r"^3008", "Peugeot", "3008"),
 ("Peugeot", r"^boxer", "Peugeot", "Boxer"),
 ("Porsche", r"^panemera", "Porsche", "Panamera"), ("Porsche", r"carrera", "Porsche", "911"), ("Porsche", r"^spyder", "Porsche", "718"),
 ("Proton", r"^sav+y", "Proton", "Savvy"), ("Proton", r"^waja", "Proton", "Waja"), ("Proton", r"^perdana", "Proton", "Perdana"),
 ("Renault", r"^express", "Renault", "Express"), ("Renault", r"^boreal", "Renault", "Boreal"), ("Renault", r"^latitute", "Renault", "Latitude"),
 ("Renault", r"^grand espace", "Renault", "Espace"), ("Renault", r"^kangoo", "Renault", "Kangoo"), ("Renault", r"^trafic", "Renault", "Trafic"),
 ("Renault", r"^alpine a110", "Alpine", "A110"),
 ("Rolls-Royce", r"^wraith", "Rolls-Royce", "Wraith"), ("Rolls-Royce", r"^dawn", "Rolls-Royce", "Dawn"), ("Rolls-Royce", r"^spectre", "Rolls-Royce", "Spectre"),
 ("Seat", r"^alhamra", "Seat", "Alhambra"),
 ("Smart", r"^smart eq.*forfour", "Smart", "ForFour"), ("Smart", r"^smart eq", "Smart", "ForTwo"),
 ("SsangYong", r"^rodius", "SsangYong", "Rodius"), ("SsangYong", r"^xlv", "SsangYong", "Tivoli"),
 ("Subaru", r"^tribeca", "Subaru", "Tribeca"), ("Suzuki", r"^kizashi", "Suzuki", "Kizashi"), ("Suzuki", r"^across", "Suzuki", "Across"),
 ("Toyota", r"^urban cruiser", "Toyota", "Urban Cruiser"), ("Toyota", r"^hiace", "Toyota", "Hiace"), ("Toyota", r"^gt86", "Toyota", "GR86"),
 ("Toyota", r"^sienna", "Toyota", "Sienna"), ("Toyota", r"^lexus lx", "Lexus", "LX"), ("Toyota", r"^lexus gs", "Lexus", "GS"),
 ("Toyota", r"^lexus ls", "Lexus", "LS"), ("Toyota", r"^highl", "Toyota", "Highlander"), ("Toyota", r"prado", "Toyota", "Land Cruiser"),
 ("Toyota", r"^granvia", "Toyota", "Granvia"), ("Toyota", r"^4runner", "Toyota", "4Runner"), ("Toyota", r"^harrier", "Toyota", "Harrier"),
 ("Volkswagen", r"^tayron", "Volkswagen", "Tayron"), ("Volkswagen", r"^t\.?\s?porter|^transporter", "Volkswagen", "Transporter"),
 ("Volkswagen", r"california(?!.*karavan)", "Volkswagen", "California"), ("Volkswagen", r"^cross caddy", "Volkswagen", "Caddy"),
 ("Volkswagen", r"^eos", "Volkswagen", "Eos"), ("Volkswagen", r"^toura?eg", "Volkswagen", "Touareg"), ("Volkswagen", r"^crafter", "Volkswagen", "Crafter"),
 ("Volkswagen", r"^tiguan", "Volkswagen", "Tiguan"), ("Volkswagen", r"^id\.?6", "Volkswagen", "ID.6"), ("Volkswagen", r"^teramont", "Volkswagen", "Teramont"),
 ("Volkswagen", r"^taos", "Volkswagen", "Taos"),
 ("Volvo", r"^c70", "Volvo", "C70"), ("Volvo", r"^ec40", "Volvo", "C40"),
 ("XPeng", r"^g3", "XPeng", "G3"),
]
# Otomobil/hafif ticari olmayan tipler (kamyon, çekici, otobüs, karavan): hiç alınmaz
SKIP = re.compile(r"^(kamyon|cekici|otobus)\b|\b(kamyon|otobus|cekici|karavan|motokaravan)\b|fuso|canter|^(npr|nlr|nnr|n wide|fsr|novo|visigo|trakker|t way|f max|f\s?[345]50)\b|morelo|\bhd\s?\d|cargo \d|^kamyon")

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

def fix(tb, tip, db):
    if tb not in BRANDS:
        return None
    t = norm(tip)
    for src, rx, b, m in FIXES:
        if src in BRANDS[tb] and re.search(rx, t) and m in db.get(b, []):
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
    micro = set()   # motosiklet başlığından gelen L6e/L7e mikro araçlar (piyasa ≈ kasko, ucuz-eski araç primi uygulanmaz)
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
        hit = route(tb, tip, db) or (match_model(BRANDS[tb], db, tb, tip) if tb in BRANDS else None) or fix(tb, tip, db)
        if not hit and SKIP.search(norm(tip)):
            continue
        if not hit and tb not in BRANDS:
            continue   # yalnızca belirli tipleri alınan başlıklar (motosiklet, otobüs vb. atlanır)
        if hit:
            data.setdefault(hit[0] + "|" + hit[1], []).append(entry); n_ok += 1
            if tb == "MOTORSIKLET": micro.add(hit[0] + "|" + hit[1])
        else:
            data.setdefault(BRANDS[tb][0] + "|*", []).append(entry); n_un += 1
            unmatched.setdefault(tb, []).append(tip)
    js = "/* TSB kasko değer listesi (" + title + ") — tools/kasko_build.py ile üretildi, elle düzenlemeyin. Değerler bin TL. */\n"
    js += "window.KASKO=" + json.dumps({"title": title, "y0": years[0], "n": len(years), "micro": sorted(micro), "d": data},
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
