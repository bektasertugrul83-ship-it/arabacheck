package com.arabacheck.app;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    // Uygulama dosyaları bu sanal https adresinden sunulur (Android'in bu iş için ayırdığı alan adı).
    // Böylece yazı tanıma (Web Worker + WebAssembly) dosya erişimi kısıtlarına takılmaz.
    private static final String HOST = "appassets.androidplatform.net";
    private static final String START_URL = "https://" + HOST + "/index.html?app=1";
    private static final int PICK_IMAGES = 41;
    public static final String EXTRA_LISTING_TEXT = "listing_text";
    public static final String EXTRA_LISTING_URL = "listing_url";
    /** Baloncuğun yakaladığı ekranlar (uygulamanın kendi önbelleğindeki dosya yolları). */
    public static final String EXTRA_CAPTURES = "captures";
    private static final int REQ_PROJ = 42;
    private String bubbleUrl = null;
    private boolean awaitingOverlay = false;
    private WebView web;
    private ValueCallback<Uri[]> fileCallback;
    private boolean pageReady = false;
    /** "release" (mağaza sürümü: uygulama içi site okuma yok) veya "personal". */
    private String edition = "personal";
    private String pendingJs = null;
    /** Paylaşılan ekran görüntüleri; sayfa bunları /shared/<n> adresinden okur. */
    private final java.util.List<Uri> sharedUris = new java.util.ArrayList<>();

    private static String mime(String path) {
        if (path.endsWith(".html")) return "text/html";
        if (path.endsWith(".js")) return "application/javascript";
        if (path.endsWith(".wasm")) return "application/wasm";
        if (path.endsWith(".png")) return "image/png";
        if (path.endsWith(".json")) return "application/json";
        return "application/octet-stream";
    }

    /** Google Play ödeme (ilk kullanımda bağlanır). */
    private Billing billing;
    private Billing billing() { if (billing == null) billing = new Billing(this, web); return billing; }

    /** Sayfadaki "Özeti kopyala" düğmesi için panoya yazma köprüsü. */
    public class Bridge {
        @JavascriptInterface
        public boolean billingAvailable() { return true; }
        @JavascriptInterface
        public void billingProducts(String subId, String creditIds) { runOnUiThread(() -> billing().products(subId, creditIds)); }
        @JavascriptInterface
        public void billingBuy(String productId, String accountId) { runOnUiThread(() -> billing().buy(productId, accountId)); }
        @JavascriptInterface
        public void billingRestore() { runOnUiThread(() -> billing().restore()); }
        @JavascriptInterface
        public void billingFinish(String token, boolean consumable) { runOnUiThread(() -> billing().finish(token, consumable)); }

        @JavascriptInterface
        public void copy(String text) {
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm != null) cm.setPrimaryClip(ClipData.newPlainText("ArabaCheck", text));
        }

        /** İlanı uygulama içi tarayıcıda aç; ilan sayfasıysa yüklenince kendiliğinden okunur. */
        @JavascriptInterface
        public void openBrowser(String url, boolean auto) {
            if (isRelease()) return;
            runOnUiThread(() -> openListingBrowser(url, auto));
        }

        /** ArabaCheck baloncuğunu başlat (izinler → ekran yakalama onayı → ilan uygulaması). */
        @JavascriptInterface
        public void startBubble(String url) {
            runOnUiThread(() -> beginBubble(url));
        }

        @JavascriptInterface
        public boolean bubbleRunning() { return BubbleService.running; }

        @JavascriptInterface
        public void stopBubble() {
            runOnUiThread(() -> startService(new Intent(MainActivity.this, BubbleService.class).setAction(BubbleService.ACTION_STOP)));
        }

        /** Rapor özetini Android paylaşım menüsüyle gönder (WhatsApp, SMS…). */
        @JavascriptInterface
        public void share(String text) {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType("text/plain");
                i.putExtra(Intent.EXTRA_TEXT, text);
                startActivity(Intent.createChooser(i, "Raporu paylaş"));
            });
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        try (java.io.InputStream es = getAssets().open("edition.txt")) {
            byte[] b = new byte[32]; int n = es.read(b);
            if (n > 0) edition = new String(b, 0, n, "UTF-8").trim();
        } catch (Exception ignored) { }
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#F3F5FA"));

        // Üstte lacivert (uygulama çubuğuyla aynı), altta beyaz (sekme çubuğuyla aynı) sistem çubuğu alanı.
        final View topBar = new View(this);
        topBar.setBackgroundColor(Color.parseColor("#081530"));
        final View bottomBar = new View(this);
        bottomBar.setBackgroundColor(Color.WHITE);
        android.widget.LinearLayout root = new android.widget.LinearLayout(this);
        root.setOrientation(android.widget.LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.parseColor("#081530"));
        root.addView(topBar, new android.widget.LinearLayout.LayoutParams(-1, 0));
        root.addView(web, new android.widget.LinearLayout.LayoutParams(-1, 0, 1f));
        root.addView(bottomBar, new android.widget.LinearLayout.LayoutParams(-1, 0));
        setContentView(root);
        getWindow().setStatusBarColor(Color.parseColor("#081530"));
        getWindow().setNavigationBarColor(Color.WHITE);
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            android.view.WindowInsetsController c = getWindow().getInsetsController();
            if (c != null) c.setSystemBarsAppearance(
                    android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
                    android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS
                            | android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
        } else if (android.os.Build.VERSION.SDK_INT >= 26) {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
        }

        // Android 15 kenardan kenara çizim: içeriği durum/gezinme çubuklarının altına sokma.
        root.setOnApplyWindowInsetsListener((View v, WindowInsets insets) -> {
            int top, bottom, left, right;
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets i = insets.getInsets(
                        WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                top = i.top; bottom = i.bottom; left = i.left; right = i.right;
            } else {
                top = insets.getSystemWindowInsetTop(); bottom = insets.getSystemWindowInsetBottom();
                left = insets.getSystemWindowInsetLeft(); right = insets.getSystemWindowInsetRight();
            }
            v.setPadding(left, 0, right, 0);
            topBar.getLayoutParams().height = top;
            bottomBar.getLayoutParams().height = bottom;
            topBar.requestLayout();
            bottomBar.requestLayout();
            return insets;
        });

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setTextZoom(100);
        web.addJavascriptInterface(new Bridge(), "ArabaCheckApp");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                String scheme = u.getScheme();
                if (HOST.equals(u.getHost())) return false;
                // Linki Android'e bırak: sahibinden / arabam uygulaması yüklüyse onda, değilse tarayıcıda açılır
                // Ayrı görevde aç: son uygulamalar ekranında ArabaCheck ayrı kart olarak kalsın,
                // kullanıcı geri tuşuyla sahibinden/arabam'dan çıkmadan ArabaCheck'e dönebilsin
                Intent ext = new Intent(Intent.ACTION_VIEW, u);
                ext.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                try {
                    startActivity(ext);
                } catch (ActivityNotFoundException e) {
                    openInBrowser(u);
                }
                return true;
            }

            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                if (!HOST.equals(u.getHost())) return null;
                String path = u.getPath();
                if (path == null || path.equals("/")) path = "/index.html";
                if (path.startsWith("/shared/")) {
                    try {
                        Uri su = sharedUris.get(Integer.parseInt(path.substring(8)));
                        String type = getContentResolver().getType(su);
                        WebResourceResponse r = new WebResourceResponse(type != null ? type : "image/jpeg", null, getContentResolver().openInputStream(su));
                        java.util.Map<String, String> h = new java.util.HashMap<>();
                        h.put("Access-Control-Allow-Origin", "*");
                        r.setResponseHeaders(h);
                        return r;
                    } catch (Exception e) {
                        return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, null);
                    }
                }
                try {
                    java.io.InputStream in;
                    try { in = getAssets().open(path.substring(1)); }
                    catch (java.io.IOException nf) {
                        // ".gz" varlıklar pakette ".gz.bin" adıyla durur (bkz. build.sh)
                        if (!path.endsWith(".gz")) throw nf;
                        in = getAssets().open(path.substring(1) + ".bin");
                    }
                    WebResourceResponse r = new WebResourceResponse(mime(path), null, in);
                    java.util.Map<String, String> h = new java.util.HashMap<>();
                    h.put("Access-Control-Allow-Origin", "*");
                    r.setResponseHeaders(h);
                    return r;
                } catch (java.io.IOException e) {
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, null);
                }
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (!pageReady) {
                    pageReady = true;
                    if (pendingJs != null) { final String js = pendingJs; pendingJs = null; view.postDelayed(() -> view.evaluateJavascript(js, null), 300); }
                }
                view.evaluateJavascript(
                    "(function(){try{var w=function(t){ArabaCheckApp.copy(String(t));return Promise.resolve();};" +
                    "if(navigator.clipboard){navigator.clipboard.writeText=w;}" +
                    "else{Object.defineProperty(navigator,'clipboard',{value:{writeText:w}});}}catch(e){}})();",
                    null);
            }
        });

        // "Ekran görüntüsünden doldur": galeriden bir veya birden çok resim seçtir.
        web.setWebChromeClient(new WebChromeClient() {
            // Sayfa hataları cihaz günlüğüne (adb logcat -s ArabaCheckJS) yazılır
            @Override
            public boolean onConsoleMessage(android.webkit.ConsoleMessage m) {
                if (m.messageLevel() == android.webkit.ConsoleMessage.MessageLevel.ERROR || m.messageLevel() == android.webkit.ConsoleMessage.MessageLevel.WARNING)
                    android.util.Log.w("ArabaCheckJS", m.message() + " @" + m.sourceId() + ":" + m.lineNumber());
                return true;
            }
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("image/*");
                i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,
                        params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try {
                    startActivityForResult(Intent.createChooser(i, "Ekran görüntüsü seçin"), PICK_IMAGES);
                } catch (ActivityNotFoundException e) {
                    fileCallback = null;
                    return false;
                }
                return true;
            }
        });

        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        else web.loadUrl(START_URL);
        handleIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIntent(intent);
    }

    /** Paylaşım menüsünden gelen link / metin / ekran görüntüleri ve ilan tarayıcısından dönen yazı. */
    private void handleIntent(Intent in) {
        if (in == null) return;
        String listing = in.getStringExtra(EXTRA_LISTING_TEXT);
        if (listing != null) {
            in.removeExtra(EXTRA_LISTING_TEXT);
            String u = in.getStringExtra(EXTRA_LISTING_URL);
            runInPage("acReceiveListing(" + org.json.JSONObject.quote(listing) + "," + org.json.JSONObject.quote(u == null ? "" : u) + ")");
            return;
        }
        java.util.ArrayList<String> caps = in.getStringArrayListExtra(EXTRA_CAPTURES);
        if (caps != null) {
            in.removeExtra(EXTRA_CAPTURES);
            sharedUris.clear();
            for (String f : caps) if (sharedUris.size() < 6) sharedUris.add(Uri.fromFile(new java.io.File(f)));
            if (!sharedUris.isEmpty()) runInPage("acReceiveImages(" + sharedUris.size() + ")");
            return;
        }
        String action = in.getAction();
        String type = in.getType();
        if (Intent.ACTION_SEND.equals(action) && type != null && type.startsWith("text/")) {
            String text = in.getStringExtra(Intent.EXTRA_TEXT);
            in.setAction(null);
            if (text == null) return;
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("https?://\\S+").matcher(text);
            if (m.find()) {
                // sahibinden paylaşım linkleri (shbd.io / Adjust) önce gerçek ilan adresine çevrilir (ağ: arka planda)
                final String link = m.group(), shared = text;
                new Thread(() -> {
                    String real = LinkResolver.resolve(link);
                    runOnUiThread(() -> {
                        if (isRelease()) runInPage("acSharedLink(" + org.json.JSONObject.quote(real) + "," + org.json.JSONObject.quote(shared) + ")");
                        else openListingBrowser(real, true);
                    });
                }).start();
            }
            else runInPage("acReceiveListing(" + org.json.JSONObject.quote(text) + ",'')");
        } else if ((Intent.ACTION_SEND.equals(action) || Intent.ACTION_SEND_MULTIPLE.equals(action)) && type != null && type.startsWith("image/")) {
            sharedUris.clear();
            if (Intent.ACTION_SEND.equals(action)) {
                Uri u = in.getParcelableExtra(Intent.EXTRA_STREAM);
                if (u != null) sharedUris.add(u);
            } else {
                java.util.ArrayList<Uri> list = in.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
                if (list != null) for (Uri u : list) { if (u != null && sharedUris.size() < 6) sharedUris.add(u); }
            }
            in.setAction(null);
            if (!sharedUris.isEmpty()) runInPage("acReceiveImages(" + sharedUris.size() + ")");
        }
    }

    private boolean isRelease() { return "release".equals(edition); }

    // ---------- ArabaCheck baloncuğu ----------
    private void beginBubble(String url) {
        bubbleUrl = (url == null || url.trim().isEmpty()) ? null : url.trim();
        if (BubbleService.running) { openListingApp(); return; }
        if (BubbleService.ready) {   // oturum açık: izin sormadan baloncuğu geri getir
            startService(new Intent(this, BubbleService.class).setAction(BubbleService.ACTION_SHOW));
            web.postDelayed(this::openListingApp, 300);
            return;
        }
        if (android.os.Build.VERSION.SDK_INT >= 23 && !android.provider.Settings.canDrawOverlays(this)) {
            new android.app.AlertDialog.Builder(this)
                    .setTitle("Baloncuk için izin")
                    .setMessage("Baloncuğun ilan uygulamasının üzerinde görünmesi için \"Diğer uygulamaların üzerinde göster\" iznini açın, sonra geri dönün.")
                    .setPositiveButton("İzni aç", (d, w) -> {
                        awaitingOverlay = true;
                        try {
                            startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + getPackageName())));
                        } catch (ActivityNotFoundException e) {
                            startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION));
                        }
                    })
                    .setNegativeButton("Vazgeç", null)
                    .show();
            return;
        }
        if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 43);
        }
        android.media.projection.MediaProjectionManager mpm = (android.media.projection.MediaProjectionManager) getSystemService(Context.MEDIA_PROJECTION_SERVICE);
        try {
            // Android 14+: "Tek uygulama / Tüm ekran" seçimi olmadan doğrudan tüm ekran (tek dokunuşla onay)
            Intent cap = android.os.Build.VERSION.SDK_INT >= 34
                    ? mpm.createScreenCaptureIntent(android.media.projection.MediaProjectionConfig.createConfigForDefaultDisplay())
                    : mpm.createScreenCaptureIntent();
            startActivityForResult(cap, REQ_PROJ);
        } catch (Exception e) {
            android.widget.Toast.makeText(this, "Bu cihaz ekran yakalamayı desteklemiyor.", android.widget.Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (awaitingOverlay) {
            awaitingOverlay = false;
            if (android.os.Build.VERSION.SDK_INT < 23 || android.provider.Settings.canDrawOverlays(this)) beginBubble(bubbleUrl);
            else android.widget.Toast.makeText(this, "İzin verilmedi; baloncuk açılamadı.", android.widget.Toast.LENGTH_LONG).show();
        }
        if (pageReady) web.evaluateJavascript("window.acBubbleState&&acBubbleState(" + BubbleService.running + ")", null);
    }

    /** İlanı (varsa) sahibinden uygulamasında, yoksa uygulamanın kendisini ya da siteyi aç. */
    private void openListingApp() {
        // Yalnızca bir ilan linkiyle başlatıldıysa ilanı aç; ana ekrandan başlatınca ArabaCheck'te kal
        if (bubbleUrl == null || !bubbleUrl.startsWith("http")) return;
        Intent i = null;
        if (bubbleUrl != null && bubbleUrl.startsWith("http")) {
            i = new Intent(Intent.ACTION_VIEW, Uri.parse(bubbleUrl));
            if (LinkResolver.isListingSite(bubbleUrl) && bubbleUrl.contains("sahibinden")) {
                Intent app = new Intent(i).setPackage("com.sahibinden");
                if (app.resolveActivity(getPackageManager()) != null) i = app;
            }
        }
        if (i == null) i = getPackageManager().getLaunchIntentForPackage("com.sahibinden");
        if (i == null) i = new Intent(Intent.ACTION_VIEW, Uri.parse("https://www.sahibinden.com/kategori/otomobil"));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try { startActivity(i); } catch (ActivityNotFoundException ignored) { }
    }

    private void runInPage(String js) {
        if (pageReady) web.evaluateJavascript(js, null);
        else pendingJs = js;
    }

    private void openListingBrowser(String url, boolean auto) {
        Intent b = new Intent(this, BrowserActivity.class);
        b.putExtra(BrowserActivity.EXTRA_URL, url);
        b.putExtra(BrowserActivity.EXTRA_AUTO, auto);
        startActivity(b);
    }

    /** Yedek: linki doğrudan varsayılan tarayıcıda aç. */
    private void openInBrowser(Uri u) {
        Intent i = new Intent(Intent.ACTION_VIEW, u);
        i.addCategory(Intent.CATEGORY_BROWSABLE);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        String browser = defaultBrowser();
        if (browser != null) i.setPackage(browser);
        try {
            startActivity(i);
        } catch (ActivityNotFoundException e) {
            try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException ignored) { }
        }
    }

    /** Varsayılan tarayıcının paket adı (hiçbir uygulamanın sahiplenmediği bir adresle bulunur). */
    private String defaultBrowser() {
        android.content.pm.PackageManager pm = getPackageManager();
        Intent probe = new Intent(Intent.ACTION_VIEW, Uri.parse("https://www.example.com/"));
        probe.addCategory(Intent.CATEGORY_BROWSABLE);
        android.content.pm.ResolveInfo ri = pm.resolveActivity(probe, android.content.pm.PackageManager.MATCH_DEFAULT_ONLY);
        if (ri != null && ri.activityInfo != null && !"android".equals(ri.activityInfo.packageName)
                && !ri.activityInfo.packageName.equals(getPackageName())) {
            return ri.activityInfo.packageName;
        }
        java.util.List<android.content.pm.ResolveInfo> all = pm.queryIntentActivities(probe, 0);
        for (android.content.pm.ResolveInfo r : all) {
            String pkg = r.activityInfo.packageName;
            if (!pkg.equals(getPackageName())) return pkg;
        }
        return null;
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_PROJ) {
            if (resultCode == RESULT_OK && data != null) {
                Intent svc = new Intent(this, BubbleService.class).setAction(BubbleService.ACTION_START)
                        .putExtra(BubbleService.EXTRA_CODE, resultCode).putExtra(BubbleService.EXTRA_DATA, data);
                if (android.os.Build.VERSION.SDK_INT >= 26) startForegroundService(svc); else startService(svc);
                web.postDelayed(this::openListingApp, 500);
            } else {
                android.widget.Toast.makeText(this, "Ekran yakalama onayı verilmedi.", android.widget.Toast.LENGTH_SHORT).show();
            }
            return;
        }
        if (requestCode != PICK_IMAGES || fileCallback == null) {
            super.onActivityResult(requestCode, resultCode, data);
            return;
        }
        Uri[] result = null;
        if (resultCode == RESULT_OK && data != null) {
            if (data.getClipData() != null) {
                int n = data.getClipData().getItemCount();
                result = new Uri[n];
                for (int k = 0; k < n; k++) result[k] = data.getClipData().getItemAt(k).getUri();
            } else if (data.getData() != null) {
                result = new Uri[]{data.getData()};
            }
        }
        fileCallback.onReceiveValue(result);
        fileCallback = null;
    }

    /** Uygulama gerçekten kapanınca (geri ile çıkış / görevin kapatılması) baloncuk da kapanır. */
    @Override
    protected void onDestroy() {
        if (isFinishing() && BubbleService.ready) stopService(new Intent(this, BubbleService.class));
        if (billing != null) billing.close();
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        // Önce sayfa: "Araç bilgileri"nden "İlan ekle"ye dönüş gibi sayfa içi geri adımlar
        if (pageReady) {
            web.evaluateJavascript("(window.acBack&&acBack())?1:0", v -> { if (!"1".equals(v)) nativeBack(); });
            return;
        }
        nativeBack();
    }

    private void nativeBack() {
        if (web.canGoBack()) { web.goBack(); return; }
        // Android 12+ geri tuşu uygulamayı yalnızca arka plana alır; ana ekrandan geri = kapat
        if (BubbleService.ready) stopService(new Intent(this, BubbleService.class));
        super.onBackPressed();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

}
