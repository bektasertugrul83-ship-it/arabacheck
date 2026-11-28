package com.arabacheck.app;

import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URL;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;

/**
 * Paylaşılan ilan linkini gerçek ilan adresine çevirir.
 * sahibinden'in paylaşım linkleri (shbd.io, Adjust: app.adjust.com, *.adj.st, *.go.link) önce bir
 * yönlendirme sayfasına gider. Gerçek adres çoğu zaman linkin içinde gömülüdür (redirect, fallback, deep_link…);
 * değilse yönlendirmeler yalnızca adres düzeyinde (sayfa içeriği okunmadan) takip edilir.
 * Saf Java: Android dışında da test edilebilir.
 */
public final class LinkResolver {
    private LinkResolver() { }

    private static final String[] PARAMS = {"redirect", "fallback", "deep_link", "deeplink", "adj_redirect",
            "adj_fallback", "adj_deep_link", "url", "link", "target", "u", "browser_fallback_url"};

    /** Gerçek bir ilan sitesi adresi mi (yönlendirme servisi değil)? */
    public static boolean isListingSite(String url) {
        String h = host(url);
        return h != null && (h.equals("sahibinden.com") || h.endsWith(".sahibinden.com") || h.equals("arabam.com") || h.endsWith(".arabam.com"));
    }

    /** Yönlendirme servisi mi? */
    public static boolean isRedirector(String url) {
        String h = host(url);
        if (h == null) return false;
        return h.equals("shbd.io") || h.endsWith(".shbd.io") || h.equals("app.adjust.com") || h.endsWith(".adjust.com")
                || h.endsWith(".adj.st") || h.endsWith(".go.link") || h.endsWith(".app.link") || h.equals("bit.ly") || h.equals("t.co");
    }

    /** Linkin sorgu parametrelerine gömülmüş ilan adresini bulur (iç içe kodlanmış olabilir). */
    public static String extractEmbedded(String url) {
        String cur = url;
        for (int depth = 0; depth < 4 && cur != null; depth++) {
            if (isListingSite(cur)) return cur;
            String found = null;
            String q = rawQueryAndFragment(cur);
            if (q == null) return null;
            for (String part : q.split("[&#;]")) {
                int eq = part.indexOf('=');
                if (eq <= 0) continue;
                String k = part.substring(0, eq).replaceFirst("^S\\.", "");
                boolean known = false;
                for (String p : PARAMS) if (p.equalsIgnoreCase(k)) { known = true; break; }
                if (!known) continue;
                String v = decode(part.substring(eq + 1));
                for (int i = 0; i < 2 && v.contains("%3A"); i++) v = decode(v);
                if (v.startsWith("http://") || v.startsWith("https://")) { found = v; if (isListingSite(v)) return v; }
            }
            cur = found;
        }
        return null;
    }

    /**
     * Gerçek ilan adresini döndürür; bulamazsa özgün linki. Ağ kullanabilir: ana iş parçacığında çağırmayın.
     * Yalnızca yönlendirme (Location) başlıkları izlenir, sayfa gövdesi okunmaz.
     */
    public static String resolve(String url) {
        if (url == null) return null;
        if (isListingSite(url)) return url;
        String emb = extractEmbedded(url);
        if (emb != null) return emb;
        if (!isRedirector(url)) return url;
        return followRedirects(url);
    }

    /** Yalnızca Location başlıklarını izler (gövde okunmaz); ilan adresi bulununca durur. Test için ayrı. */
    public static String followRedirects(String url) {
        String cur = url, emb;
        try {
            for (int hop = 0; hop < 6; hop++) {
                HttpURLConnection c = (HttpURLConnection) new URL(cur).openConnection();
                c.setInstanceFollowRedirects(false);
                c.setConnectTimeout(6000);
                c.setReadTimeout(6000);
                c.setRequestMethod("GET");
                c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Mobile Safari/537.36");
                int code = c.getResponseCode();
                String loc = c.getHeaderField("Location");
                c.disconnect();
                if (code < 300 || code >= 400 || loc == null) break;
                cur = new URL(new URL(cur), loc).toString();
                if (isListingSite(cur)) return cur;
                emb = extractEmbedded(cur);
                if (emb != null) return emb;
            }
        } catch (Exception ignored) { }
        return cur;   // ulaşılan son adres (ilan adresi bulunamadıysa bile ilk yönlendirme linkinden daha bilgilidir)
    }

    private static String host(String url) {
        try {
            String h = new URI(url).getHost();
            return h == null ? null : h.toLowerCase(java.util.Locale.ROOT);
        } catch (Exception e) {
            return null;
        }
    }

    private static String rawQueryAndFragment(String url) {
        int i = url.indexOf('?'), j = url.indexOf('#');
        if (i < 0 && j < 0) return null;
        return url.substring(i >= 0 ? i + 1 : j + 1);
    }

    private static String decode(String s) {
        try { return URLDecoder.decode(s, StandardCharsets.UTF_8.name()); } catch (Exception e) { return s; }
    }
}
