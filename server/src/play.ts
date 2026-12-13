// Google Play satın alma doğrulama (Android Publisher API, hizmet hesabıyla).
// Hizmet hesabı JSON'u GOOGLE_SERVICE_ACCOUNT gizli değerinde durur; Play Console'da bu hesaba
// "Finansal verileri görüntüleme / siparişleri yönetme" izni verilmelidir.

export interface ProductCheck { ok: boolean; accountId?: string; reason?: string }
export interface SubCheck { ok: boolean; expiry: number; productId?: string; accountId?: string; reason?: string }

interface ServiceAccount { client_email: string; private_key: string; token_uri?: string }

let cached: { token: string; exp: number } | null = null;
// Yalnızca yerel deneme için değiştirilebilir (GOOGLE_API_BASE)
let apiBase = "https://androidpublisher.googleapis.com";
export function setApiBase(b?: string) { if (b) apiBase = b.replace(/\/+$/, ""); }

const b64url = (data: ArrayBuffer | Uint8Array | string): string => {
  const bytes = typeof data === "string" ? new TextEncoder().encode(data) : new Uint8Array(data);
  let s = ""; for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};

async function accessToken(saJson: string): Promise<string> {
  if (cached && cached.exp > Date.now() + 60_000) return cached.token;
  const sa = JSON.parse(saJson) as ServiceAccount;
  const now = Math.floor(Date.now() / 1000);
  const tokenUri = sa.token_uri || "https://oauth2.googleapis.com/token";
  const head = b64url(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claim = b64url(JSON.stringify({
    iss: sa.client_email, scope: "https://www.googleapis.com/auth/androidpublisher",
    aud: tokenUri, iat: now, exp: now + 3600,
  }));
  const pem = sa.private_key.replace(/-----[^-]+-----/g, "").replace(/\s+/g, "");
  const der = Uint8Array.from(atob(pem), c => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("pkcs8", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(`${head}.${claim}`));
  const res = await fetch(tokenUri, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: `${head}.${claim}.${b64url(sig)}` }),
  });
  if (!res.ok) throw new Error(`google token ${res.status}`);
  const j = await res.json() as { access_token: string; expires_in: number };
  cached = { token: j.access_token, exp: Date.now() + j.expires_in * 1000 };
  return j.access_token;
}

async function api(saJson: string, path: string): Promise<{ status: number; body: any }> {
  const t = await accessToken(saJson);
  const res = await fetch(`${apiBase}/androidpublisher/v3/${path}`, { headers: { authorization: `Bearer ${t}` } });
  return { status: res.status, body: await res.json().catch(() => ({})) };
}

// Tek seferlik ürün (kredi paketi)
export async function checkProduct(saJson: string, pkg: string, productId: string, token: string): Promise<ProductCheck> {
  const r = await api(saJson, `applications/${encodeURIComponent(pkg)}/purchases/products/${encodeURIComponent(productId)}/tokens/${encodeURIComponent(token)}`);
  if (r.status !== 200) return { ok: false, reason: `play ${r.status}` };
  // purchaseState: 0 satın alındı, 1 iptal, 2 beklemede
  if (r.body.purchaseState !== 0) return { ok: false, reason: "not purchased" };
  return { ok: true, accountId: r.body.obfuscatedExternalAccountId };
}

// Abonelik
export async function checkSubscription(saJson: string, pkg: string, token: string): Promise<SubCheck> {
  const r = await api(saJson, `applications/${encodeURIComponent(pkg)}/purchases/subscriptionsv2/tokens/${encodeURIComponent(token)}`);
  if (r.status !== 200) return { ok: false, expiry: 0, reason: `play ${r.status}` };
  const state = String(r.body.subscriptionState || "");
  const items: any[] = r.body.lineItems || [];
  const expiry = Math.max(0, ...items.map(i => Date.parse(i.expiryTime) || 0));
  const active = state === "SUBSCRIPTION_STATE_ACTIVE" || state === "SUBSCRIPTION_STATE_IN_GRACE_PERIOD";
  return {
    ok: active && expiry > Date.now(), expiry, productId: items[0]?.productId,
    accountId: r.body.externalAccountIdentifiers?.obfuscatedExternalAccountId, reason: active ? undefined : state,
  };
}
