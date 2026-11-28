package com.arabacheck.app;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Uygulama içi ilan tarayıcısı. sahibinden / arabam ilanını kullanıcı kendisi açar;
 * "Bu ilanı analiz et" ile sayfanın görünen yazısı (document.body.innerText) ArabaCheck'e aktarılır.
 * Paylaşımla (link) açıldıysa sayfa yüklenince ilan kendiliğinden okunur.
 */
public class BrowserActivity extends Activity {
    public static final String EXTRA_URL = "url";
    public static final String EXTRA_AUTO = "auto";
    private static final String NAVY = "#081530";

    private WebView web;
    private TextView title;
    private Button analyze;
    private boolean auto, autoOrig, sent, warnedLogin;
    /** Paylaşımla açılınca sayfanın önünde gösterilen "İlan okunuyor" ekranı (assets/aktariliyor.html). */
    private WebView overlay;
    private boolean overlayReady, overlayDismissed;
    private String overlayState = "setStep(1)";
    private int autoTries;
    private final Handler handler = new Handler(Looper.getMainLooper());

    private int dp(int v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String url = getIntent().getStringExtra(EXTRA_URL);
        auto = autoOrig = getIntent().getBooleanExtra(EXTRA_AUTO, false);
        if (TextUtils.isEmpty(url)) url = "https://www.sahibinden.com/kategori/otomobil";

        // Üst çubuk: kapat + sayfa başlığı
        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setBackgroundColor(Color.parseColor(NAVY));
        Button close = new Button(this);
        close.setText("✕");
        close.setTextColor(Color.WHITE);
        close.setTextSize(20);
        close.setBackgroundColor(Color.TRANSPARENT);
        close.setOnClickListener(v -> finish());
        bar.addView(close, new LinearLayout.LayoutParams(dp(56), dp(56)));
        title = new TextView(this);
        title.setTextColor(Color.WHITE);
        title.setTextSize(16);
        title.setSingleLine(true);
        title.setEllipsize(TextUtils.TruncateAt.END);
        title.setText("İlan yükleniyor…");
        bar.addView(title, new LinearLayout.LayoutParams(0, -2, 1f));

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                if (isSocialLogin(req.getUrl())) { warnSocialLogin(); return true; }
                String sc = req.getUrl().getScheme();
                // Yönlendirme sayfaları (Adjust vb.) "uygulamada aç" komutu gönderir: içindeki web adresine geç
                if ("intent".equals(sc) || !"http".equals(sc) && !"https".equals(sc)) {
                    String fb = LinkResolver.extractEmbedded(req.getUrl().toString());
                    if (fb == null && "intent".equals(sc)) {
                        try { fb = Intent.parseUri(req.getUrl().toString(), Intent.URI_INTENT_SCHEME).getStringExtra("browser_fallback_url"); } catch (Exception ignored) { }
                    }
                    if (fb != null && (fb.startsWith("http://") || fb.startsWith("https://"))) view.loadUrl(fb);
                    return true;
                }
                // http(s) sayfalar burada kalsın; "uygulamada aç" (intent://, market://) yönlendirmelerini yok say
                return !("http".equals(sc) || "https".equals(sc));
            }

            @Override
            public void onPageFinished(WebView view, String u) {
                if (u != null && isSocialLogin(Uri.parse(u))) { warnSocialLogin(); if (view.canGoBack()) view.goBack(); return; }
                String t = view.getTitle();
                title.setText(TextUtils.isEmpty(t) ? u : t);
                CookieManager.getInstance().flush();   // sahibinden/arabam girişi hatırlansın
                // Paylaşımla açıldıysa her sayfa yüklenişinde (ör. girişten sonra ilana dönüldüğünde) yeniden dene
                if (autoOrig && !sent) {
                    auto = true; analyze.setText("İlan okunuyor…"); autoTries = 0;
                    if (!overlayDismissed) setOverlay("setStep(2)");
                    handler.removeCallbacksAndMessages(null); handler.postDelayed(BrowserActivity.this::tryAuto, 1500);
                }
            }
        });

        // Alt düğme: "Bu ilanı analiz et"
        analyze = new Button(this);
        analyze.setText("Bu ilanı analiz et");
        analyze.setAllCaps(false);
        analyze.setTextSize(16);
        analyze.setTextColor(Color.WHITE);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.parseColor(NAVY));
        bg.setCornerRadius(dp(16));
        analyze.setBackground(bg);
        analyze.setElevation(dp(6));
        analyze.setOnClickListener(v -> extract(true));

        FrameLayout content = new FrameLayout(this);
        content.addView(web, new FrameLayout.LayoutParams(-1, -1));
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(-1, dp(56), Gravity.BOTTOM);
        lp.setMargins(dp(16), 0, dp(16), dp(16));
        content.addView(analyze, lp);

        final View topSpace = new View(this);
        topSpace.setBackgroundColor(Color.parseColor(NAVY));
        final View bottomSpace = new View(this);
        bottomSpace.setBackgroundColor(Color.WHITE);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        FrameLayout outer = new FrameLayout(this);
        root.addView(topSpace, new LinearLayout.LayoutParams(-1, 0));
        root.addView(bar, new LinearLayout.LayoutParams(-1, dp(56)));
        root.addView(content, new LinearLayout.LayoutParams(-1, 0, 1f));
        root.addView(bottomSpace, new LinearLayout.LayoutParams(-1, 0));
        outer.addView(root, new FrameLayout.LayoutParams(-1, -1));
        if (auto) {
            overlay = new WebView(this);
            overlay.setBackgroundColor(Color.parseColor(NAVY));
            overlay.getSettings().setJavaScriptEnabled(true);
            overlay.addJavascriptInterface(new OverlayBridge(), "OverlayBridge");
            overlay.setWebViewClient(new WebViewClient() {
                @Override
                public void onPageFinished(WebView v, String u) { overlayReady = true; overlay.evaluateJavascript(overlayState, null); }
                @Override
                public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return true; }
            });
            String host = Uri.parse(url).getHost();
            overlay.loadUrl("file:///android_asset/aktariliyor.html?host=" + Uri.encode(host == null ? "" : host));
            outer.addView(overlay, new FrameLayout.LayoutParams(-1, -1));
        }
        setContentView(outer);
        getWindow().setStatusBarColor(Color.parseColor(NAVY));
        root.setOnApplyWindowInsetsListener((View v, WindowInsets insets) -> {
            int top, bottom;
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets i = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                top = i.top; bottom = i.bottom;
            } else {
                top = insets.getSystemWindowInsetTop(); bottom = insets.getSystemWindowInsetBottom();
            }
            topSpace.getLayoutParams().height = top;
            bottomSpace.getLayoutParams().height = bottom;
            topSpace.requestLayout();
            bottomSpace.requestLayout();
            return insets;
        });

        if (auto) analyze.setText("İlan okunuyor…");
        web.loadUrl(url);
    }

    /** Okuma ekranından gelen düğmeler. */
    public class OverlayBridge {
        @android.webkit.JavascriptInterface
        public void showPage() { runOnUiThread(() -> { overlayDismissed = true; if (overlay != null) overlay.setVisibility(View.GONE); }); }
        @android.webkit.JavascriptInterface
        public void cancel() { runOnUiThread(BrowserActivity.this::finish); }
    }

    private void setOverlay(String js) {
        overlayState = js;
        if (overlay != null && overlayReady) overlay.evaluateJavascript(js, null);
    }

    private void showOverlay(String js) {
        if (overlay == null) return;
        setOverlay(js);
        overlay.setVisibility(View.VISIBLE);
    }

    /** Paylaşımla açıldıysa: ilan içeriği yüklenene kadar birkaç kez dene. */
    private void tryAuto() {
        if (sent || isFinishing()) return;
        autoTries++;
        web.evaluateJavascript("(function(){return document.body?document.body.innerText:''})()", value -> {
            String text = decode(value);
            if (looksLikeListing(text)) {
                showOverlay("setStep(3)");                    // girişten sonra bulunduysa ekran yeniden görünür
                final String t = text;
                handler.postDelayed(() -> deliver(t), 600);
                return;
            }
            // Giriş sayfası: adres giriş sayfası olmalı ya da birkaç denemedir ilan değil giriş metni görünüyor olmalı
            // (ilan sayfalarının üst menüsünde de "Giriş Yap" yazdığı için yalnızca metne bakılmaz)
            if (!overlayDismissed && overlay != null && (isLoginUrl(web.getUrl()) || (autoTries >= 3 && looksLikeLogin(text)))) { setOverlay("setLogin()"); return; }
            if (autoTries < 6) handler.postDelayed(this::tryAuto, 1500);
            else if (overlay != null && !overlayDismissed) {
                auto = false;
                analyze.setText("Bu ilanı analiz et");
                setOverlay("setFail()");
            }
            else {
                auto = false;
                analyze.setText("Bu ilanı analiz et");
                Toast.makeText(this, looksLikeLogin(text)
                        ? "Site giriş istiyor. E-posta/telefon ve şifreyle giriş yapın; ilana dönünce otomatik okunur."
                        : "İlan otomatik okunamadı. İlan açılınca \"Bu ilanı analiz et\"e basın.", Toast.LENGTH_LONG).show();
            }
        });
    }

    private void extract(boolean manual) {
        web.evaluateJavascript("(function(){return document.body?document.body.innerText:''})()", value -> {
            String text = decode(value);
            if (text.trim().length() < 80 || (!looksLikeListing(text) && looksLikeLogin(text))) {
                Toast.makeText(this, looksLikeLogin(text)
                        ? "Önce siteye giriş yapın (e-posta/telefon ve şifreyle), sonra ilanı açıp tekrar basın."
                        : "Sayfada okunacak ilan bilgisi bulunamadı. İlan sayfasının açıldığından emin olun.", Toast.LENGTH_LONG).show();
                return;
            }
            if (manual && !looksLikeListing(text))
                Toast.makeText(this, "Bu bir ilan sayfası gibi görünmüyor; yine de deneniyor.", Toast.LENGTH_SHORT).show();
            deliver(text);
        });
    }

    /** Google / Facebook / Apple ile giriş: bu sağlayıcılar uygulama içi tarayıcıda girişe izin vermez. */
    private static boolean isSocialLogin(Uri u) {
        String h = u.getHost();
        if (h == null) return false;
        return h.equals("accounts.google.com") || h.endsWith(".facebook.com") || h.equals("facebook.com") || h.equals("appleid.apple.com");
    }

    private void warnSocialLogin() {
        if (warnedLogin) return;
        warnedLogin = true;
        new android.app.AlertDialog.Builder(this)
                .setTitle("Google / Facebook ile giriş desteklenmiyor")
                .setMessage("Google ve Facebook, uygulamaların içindeki tarayıcıda hesabınıza giriş yapılmasına güvenlik nedeniyle izin vermiyor.\n\n"
                        + "sahibinden'e e-posta veya telefon numarası ve şifrenizle giriş yapın. Google ile kayıt olduysanız sahibinden'in \"Şifremi unuttum\" "
                        + "bölümünden e-postanıza şifre tanımlayabilirsiniz. Giriş bir kez yapılır, ArabaCheck hatırlar.")
                .setPositiveButton("Tamam", (d, w) -> warnedLogin = false)
                .show();
    }

    private static boolean isLoginUrl(String u) {
        if (u == null) return false;
        String l = u.toLowerCase(java.util.Locale.ROOT);
        return l.contains("/giris") || l.contains("login") || l.contains("signin") || l.contains("uye-girisi") || l.contains("oturum");
    }

    private static boolean looksLikeLogin(String t) {
        if (t == null) return false;
        String l = t.toLowerCase(java.util.Locale.forLanguageTag("tr"));
        return l.contains("giriş yap") || l.contains("üye girişi") || l.contains("oturum aç") || l.contains("şifre");
    }

    private static boolean looksLikeListing(String t) {
        if (t == null || t.length() < 300) return false;
        boolean money = t.contains("TL") || t.contains("₺");
        boolean fields = t.contains("İlan No") || t.contains("İlan Bilgileri") || t.contains("Kilometre") || t.contains("KM");
        return money && fields;
    }

    private static String decode(String jsValue) {
        try {
            Object o = new org.json.JSONTokener(jsValue).nextValue();
            return o instanceof String ? (String) o : "";
        } catch (Exception e) {
            return "";
        }
    }

    private void deliver(String text) {
        if (sent) return;
        sent = true;
        if (text.length() > 60000) text = text.substring(0, 60000);
        Intent i = new Intent(this, MainActivity.class);
        i.putExtra(MainActivity.EXTRA_LISTING_TEXT, text);
        i.putExtra(MainActivity.EXTRA_LISTING_URL, web.getUrl());
        i.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        startActivity(i);
        finish();
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onPause() {
        CookieManager.getInstance().flush();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        if (overlay != null) overlay.destroy();
        web.destroy();
        super.onDestroy();
    }
}
