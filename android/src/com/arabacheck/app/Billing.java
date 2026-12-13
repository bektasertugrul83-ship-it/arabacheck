package com.arabacheck.app;

import android.app.Activity;
import android.webkit.WebView;

import com.android.billingclient.api.AcknowledgePurchaseParams;
import com.android.billingclient.api.BillingClient;
import com.android.billingclient.api.BillingClientStateListener;
import com.android.billingclient.api.BillingFlowParams;
import com.android.billingclient.api.BillingResult;
import com.android.billingclient.api.ConsumeParams;
import com.android.billingclient.api.PendingPurchasesParams;
import com.android.billingclient.api.ProductDetails;
import com.android.billingclient.api.Purchase;
import com.android.billingclient.api.QueryProductDetailsParams;
import com.android.billingclient.api.QueryPurchasesParams;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Google Play ödeme köprüsü (abonelik + kredi paketi).
 * Sayfaya olaylar window.acBilling(olay, json) ile bildirilir:
 *   "ready" {ok}, "products" [..], "purchase" {productId, token, sub}, "pending", "cancel", "error" {code, msg}, "finished" {token, ok}
 * Satın alma önce sunucuda doğrulanır ve hak eklenir; ardından sayfa finish() ile onaylar/tüketir.
 * Onaylanmayan satın almaları Google 3 gün içinde iade eder.
 */
class Billing implements BillingClientStateListener {
    private final Activity act;
    private final WebView web;
    private final BillingClient client;
    private final Map<String, ProductDetails> details = new HashMap<>();
    private boolean ready = false;
    private final List<Runnable> waiting = new ArrayList<>();

    Billing(Activity act, WebView web) {
        this.act = act;
        this.web = web;
        client = BillingClient.newBuilder(act)
                .setListener(this::onPurchases)
                .enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build())
                .enableAutoServiceReconnection()
                .build();
        client.startConnection(this);
    }

    private void emit(String event, String json) {
        final String js = "window.acBilling&&acBilling(" + JSONObject.quote(event) + "," + JSONObject.quote(json == null ? "null" : json) + ")";
        act.runOnUiThread(() -> web.evaluateJavascript(js, null));
    }

    private void error(BillingResult r) {
        try { emit("error", new JSONObject().put("code", r.getResponseCode()).put("msg", r.getDebugMessage()).toString()); } catch (Exception ignored) {}
    }

    private void whenReady(Runnable r) {
        if (ready) r.run();
        else { waiting.add(r); if (client.getConnectionState() == BillingClient.ConnectionState.DISCONNECTED) client.startConnection(this); }
    }

    @Override
    public void onBillingSetupFinished(BillingResult r) {
        ready = r.getResponseCode() == BillingClient.BillingResponseCode.OK;
        emit("ready", "{\"ok\":" + ready + "}");
        if (ready) { List<Runnable> w = new ArrayList<>(waiting); waiting.clear(); for (Runnable x : w) x.run(); }
        else {
            // Play bağlantısı kurulamadı (Play Store yok / oturum açılmamış): bekleyen istekler boş yanıtla bitsin
            if (!waiting.isEmpty()) { waiting.clear(); emit("products", "[]"); }
            error(r);
        }
    }

    @Override
    public void onBillingServiceDisconnected() { ready = false; }

    /** Ürün bilgileri ve Play'de tanımlı fiyatlar. */
    void products(String subId, String creditIdsCsv) {
        whenReady(() -> {
            List<QueryProductDetailsParams.Product> subs = new ArrayList<>(), inapp = new ArrayList<>();
            if (subId != null && !subId.isEmpty())
                subs.add(QueryProductDetailsParams.Product.newBuilder().setProductId(subId).setProductType(BillingClient.ProductType.SUBS).build());
            for (String id : (creditIdsCsv == null ? "" : creditIdsCsv).split(","))
                if (!id.trim().isEmpty())
                    inapp.add(QueryProductDetailsParams.Product.newBuilder().setProductId(id.trim()).setProductType(BillingClient.ProductType.INAPP).build());
            final JSONArray out = new JSONArray();
            final int[] left = {(subs.isEmpty() ? 0 : 1) + (inapp.isEmpty() ? 0 : 1)};
            if (left[0] == 0) { emit("products", "[]"); return; }
            for (List<QueryProductDetailsParams.Product> list : new List[]{subs, inapp}) {
                if (list.isEmpty()) continue;
                client.queryProductDetailsAsync(QueryProductDetailsParams.newBuilder().setProductList(list).build(), (r, res) -> {
                    synchronized (out) {
                        if (r.getResponseCode() == BillingClient.BillingResponseCode.OK && res != null)
                            for (ProductDetails d : res.getProductDetailsList()) {
                                details.put(d.getProductId(), d);
                                try { out.put(describe(d)); } catch (Exception ignored) {}
                            }
                        if (--left[0] == 0) emit("products", out.toString());
                    }
                });
            }
        });
    }

    private static JSONObject describe(ProductDetails d) throws Exception {
        JSONObject o = new JSONObject().put("id", d.getProductId()).put("name", d.getName());
        if (BillingClient.ProductType.SUBS.equals(d.getProductType())) {
            o.put("sub", true);
            List<ProductDetails.SubscriptionOfferDetails> offers = d.getSubscriptionOfferDetails();
            if (offers != null && !offers.isEmpty()) {
                List<ProductDetails.PricingPhase> ph = offers.get(0).getPricingPhases().getPricingPhaseList();
                ProductDetails.PricingPhase last = ph.get(ph.size() - 1);   // deneme/indirim sonrası olağan fiyat
                o.put("price", last.getFormattedPrice()).put("period", last.getBillingPeriod());
            }
        } else {
            o.put("sub", false);
            ProductDetails.OneTimePurchaseOfferDetails one = d.getOneTimePurchaseOfferDetails();
            if (one != null) o.put("price", one.getFormattedPrice());
        }
        return o;
    }

    /** Satın alma penceresini aç. accountId: sunucudaki anonim hesap kimliği (satın alma bu hesaba bağlanır). */
    void buy(String productId, String accountId) {
        whenReady(() -> act.runOnUiThread(() -> {
            ProductDetails d = details.get(productId);
            if (d == null) { emit("error", "{\"code\":-100,\"msg\":\"product not loaded\"}"); return; }
            BillingFlowParams.ProductDetailsParams.Builder p = BillingFlowParams.ProductDetailsParams.newBuilder().setProductDetails(d);
            if (BillingClient.ProductType.SUBS.equals(d.getProductType())) {
                List<ProductDetails.SubscriptionOfferDetails> offers = d.getSubscriptionOfferDetails();
                if (offers == null || offers.isEmpty()) { emit("error", "{\"code\":-101,\"msg\":\"no offer\"}"); return; }
                p.setOfferToken(offers.get(0).getOfferToken());
            }
            List<BillingFlowParams.ProductDetailsParams> list = new ArrayList<>();
            list.add(p.build());
            BillingFlowParams.Builder f = BillingFlowParams.newBuilder().setProductDetailsParamsList(list);
            if (accountId != null && !accountId.isEmpty()) f.setObfuscatedAccountId(accountId);
            BillingResult r = client.launchBillingFlow(act, f.build());
            if (r.getResponseCode() != BillingClient.BillingResponseCode.OK) error(r);
        }));
    }

    private void onPurchases(BillingResult r, List<Purchase> list) {
        int c = r.getResponseCode();
        if (c == BillingClient.BillingResponseCode.USER_CANCELED) { emit("cancel", null); return; }
        if (c != BillingClient.BillingResponseCode.OK) { error(r); return; }
        if (list != null) for (Purchase p : list) report(p);
    }

    private void report(Purchase p) {
        if (p.getPurchaseState() == Purchase.PurchaseState.PENDING) { emit("pending", null); return; }
        if (p.getPurchaseState() != Purchase.PurchaseState.PURCHASED) return;
        try {
            for (String id : p.getProducts()) {
                ProductDetails d = details.get(id);
                boolean sub = p.isAutoRenewing() || (d != null && BillingClient.ProductType.SUBS.equals(d.getProductType()));
                emit("purchase", new JSONObject().put("productId", id).put("token", p.getPurchaseToken())
                        .put("sub", sub).put("acknowledged", p.isAcknowledged()).toString());
            }
        } catch (Exception ignored) {}
    }

    /** Daha önce yapılmış satın almaları bildir (yeniden kurulum, yarıda kalan işlem). */
    void restore() {
        whenReady(() -> {
            for (String type : new String[]{BillingClient.ProductType.SUBS, BillingClient.ProductType.INAPP})
                client.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(type).build(), (r, list) -> {
                    if (r.getResponseCode() != BillingClient.BillingResponseCode.OK || list == null) return;
                    for (Purchase p : list) {
                        // abonelikler her zaman, tek seferlikler yalnızca henüz tüketilmemişse listelenir
                        if (type.equals(BillingClient.ProductType.SUBS)) {
                            try {
                                for (String id : p.getProducts())
                                    emit("purchase", new JSONObject().put("productId", id).put("token", p.getPurchaseToken())
                                            .put("sub", true).put("acknowledged", p.isAcknowledged()).put("restore", true).toString());
                            } catch (Exception ignored) {}
                        } else report(p);
                    }
                });
        });
    }

    /** Sunucu hakkı ekledikten sonra: kredi paketi tüketilir (yeniden alınabilsin), abonelik onaylanır. */
    void finish(String token, boolean consumable) {
        whenReady(() -> {
            if (consumable)
                client.consumeAsync(ConsumeParams.newBuilder().setPurchaseToken(token).build(),
                        (r, t) -> emit("finished", "{\"ok\":" + (r.getResponseCode() == BillingClient.BillingResponseCode.OK) + "}"));
            else
                client.acknowledgePurchase(AcknowledgePurchaseParams.newBuilder().setPurchaseToken(token).build(),
                        r -> emit("finished", "{\"ok\":" + (r.getResponseCode() == BillingClient.BillingResponseCode.OK) + "}"));
        });
    }

    void close() { client.endConnection(); }
}
