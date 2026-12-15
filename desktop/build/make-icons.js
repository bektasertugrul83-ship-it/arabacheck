// Web sayfasını uygulamaya kopyalar ve Android simgesinden Windows .ico üretir.
const fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..");
// Masaüstü de yayın sürümü olarak derlenir: uygulama içinde ilan sitesi okuma kapalı
fs.writeFileSync(path.join(root, "app", "index.html"),
  fs.readFileSync(path.join(root, "..", "index.html"), "utf8").replace("<!--AC_EDITION-->", '<script>window.AC_EDITION="release";window.AC_VERSION="' + ((fs.readFileSync(path.join(root, "..", "android", "build.gradle"), "utf8").match(/versionName '([^']+)'/) || [])[1] || "") + '"</script>'));
for (const f of ["gizlilik.html", "kvkk.html", "kasko.js"]) fs.copyFileSync(path.join(root, "..", f), path.join(root, "app", f));
fs.rmSync(path.join(root, "app", "ocr"), { recursive: true, force: true });
fs.cpSync(path.join(root, "..", "ocr"), path.join(root, "app", "ocr"), { recursive: true });
fs.rmSync(path.join(root, "app", "vendor"), { recursive: true, force: true });
fs.cpSync(path.join(root, "..", "vendor"), path.join(root, "app", "vendor"), { recursive: true });
const png = fs.readFileSync(path.join(root, "..", "android", "icon-512.png"));
fs.copyFileSync(path.join(root, "..", "android", "icon-512.png"), path.join(root, "app", "icon.png"));
// Birden çok boyutta PNG gömülü ICO (Windows Vista+)
const sizes = [256, 48, 32, 16];
const pngs = sizes.map(n => fs.readFileSync(path.join(__dirname, `icon-${n}.png`)));
const header = Buffer.alloc(6); header.writeUInt16LE(0, 0); header.writeUInt16LE(1, 2); header.writeUInt16LE(sizes.length, 4);
let offset = 6 + 16 * sizes.length;
const entries = sizes.map((n, i) => {
  const e = Buffer.alloc(16);
  e.writeUInt8(n >= 256 ? 0 : n, 0); e.writeUInt8(n >= 256 ? 0 : n, 1);
  e.writeUInt16LE(1, 4); e.writeUInt16LE(32, 6); e.writeUInt32LE(pngs[i].length, 8); e.writeUInt32LE(offset, 12);
  offset += pngs[i].length; return e;
});
fs.writeFileSync(path.join(__dirname, "icon.ico"), Buffer.concat([header, ...entries, ...pngs]));
console.log("index.html ve simgeler hazır");
