// ArabaCheck sunucusu (Cloudflare Worker)
//   POST /v1/register  → yeni anonim hesap + deneme hakkı
//   GET  /v1/balance   → kalan okuma hakları
//   POST /v1/purchase  → Google Play satın almasını doğrula, hak ekle
//   POST /v1/read      → ilan ekran görüntülerini Claude ile oku (1 hak düşer; hata olursa iade edilir)
//   POST /v1/price     → yapay zekâ okumasından sonra fiyat incelemesi (okumanın biletiyle; ek hak düşmez)
//   POST /v1/chat      → araç asistanına soru sor (rapor özeti + sohbet geçmişi; 1 hak düşer, hata olursa iade edilir)
import Anthropic from "@anthropic-ai/sdk";
import { AI_INSTR, AI_SCHEMA, CHAT_INSTR, PRICE_INSTR, PRICE_SCHEMA } from "./prompt";
import { checkProduct, checkSubscription, setApiBase } from "./play";

export interface Env {
  DB: D1Database;
  ANTHROPIC_API_KEY: string;
  ANTHROPIC_BASE_URL?: string;       // yalnızca yerel deneme için (sahte Claude sunucusu)
  GOOGLE_SERVICE_ACCOUNT?: string;
  GOOGLE_API_BASE?: string;          // yalnızca yerel deneme için (sahte Google sunucusu)
  PACKAGE_NAME: string;
  SUB_PRODUCT: string;
  CREDIT_PRODUCTS: string;
  SUB_MONTHLY_READS: string;
  TRIAL_READS: string;
  TEST_PURCHASES?: string;
}

interface User {
  id: string; credits: number; sub_token: string | null; sub_product: string | null;
  sub_expiry: number; sub_period: number; sub_used: number; sub_checked: number;
}

const MODEL = "claude-opus-5-5";
const MAX_IMAGES = 6, MAX_IMAGE_B64 = 2_500_000, MAX_TEXT = 20_000;
const MAX_CONTEXT = 8_000, MAX_TURNS = 21, MAX_MSG = 2_000;   // asistan: rapor özeti, sohbet uzunluğu, mesaj başına karakter
const DAILY_CAP = 60;              // aboneliğe rağmen günlük üst sınır (kötüye kullanıma karşı)
const REGS_PER_IP_DAY = 5;
const HOUR = 3_600_000;

const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, OPTIONS",
  "access-control-allow-headers": "authorization, content-type",
  "access-control-max-age": "86400",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json; charset=utf-8", ...CORS } });
const fail = (status: number, error: string, extra: Record<string, unknown> = {}) => json({ error, ...extra }, status);

async function sha256(s: string): Promise<string> {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, "0")).join("");
}
function randomToken(): string {
  const b = crypto.getRandomValues(new Uint8Array(32));
  let s = ""; for (const x of b) s += String.fromCharCode(x);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
const testMode = (env: Env) => env.TEST_PURCHASES === "1";
const monthly = (env: Env) => Number(env.SUB_MONTHLY_READS) || 100;

async function auth(req: Request, env: Env): Promise<User | null> {
  const m = (req.headers.get("authorization") || "").match(/^Bearer\s+(\S{20,200})$/);
  if (!m) return null;
  return await env.DB.prepare("SELECT * FROM users WHERE token_hash = ?").bind(await sha256(m[1])).first<User>();
}

// Abonelik süresi geçtiyse Google'a yeniden sor (yenilenmiş olabilir); yeni dönemde sayaç sıfırlanır
async function refreshSub(u: User, env: Env): Promise<User> {
  const now = Date.now();
  if (u.sub_token && u.sub_expiry <= now && now - u.sub_checked > HOUR) {
    let expiry = u.sub_expiry;
    if (testMode(env) && u.sub_token.startsWith("test:")) expiry = u.sub_expiry;      // test aboneliği yenilenmez
    else if (env.GOOGLE_SERVICE_ACCOUNT) {
      try { const r = await checkSubscription(env.GOOGLE_SERVICE_ACCOUNT, env.PACKAGE_NAME, u.sub_token); if (r.ok) expiry = r.expiry; } catch {}
    }
    await env.DB.prepare("UPDATE users SET sub_expiry = ?, sub_checked = ? WHERE id = ?").bind(expiry, now, u.id).run();
    u = { ...u, sub_expiry: expiry, sub_checked: now };
  }
  if (u.sub_expiry > now && u.sub_period !== u.sub_expiry) {
    await env.DB.prepare("UPDATE users SET sub_period = ?, sub_used = 0 WHERE id = ?").bind(u.sub_expiry, u.id).run();
    u = { ...u, sub_period: u.sub_expiry, sub_used: 0 };
  }
  return u;
}

function balance(u: User, env: Env) {
  const active = u.sub_expiry > Date.now();
  return {
    credits: u.credits,
    sub: { active, expiry: active ? u.sub_expiry : null, left: active ? Math.max(0, monthly(env) - u.sub_used) : 0, monthly: monthly(env) },
    total: u.credits + (active ? Math.max(0, monthly(env) - u.sub_used) : 0),
  };
}

async function register(req: Request, env: Env) {
  const ip = req.headers.get("cf-connecting-ip") || "?";
  const day = new Date().toISOString().slice(0, 10);
  const r = await env.DB.prepare("INSERT INTO regs (ip, day, n) VALUES (?, ?, 1) ON CONFLICT(ip, day) DO UPDATE SET n = n + 1 RETURNING n")
    .bind(ip, day).first<{ n: number }>();
  // Sınır aşılırsa hesap yine açılır ama deneme hakkı verilmez
  const trial = r && r.n > REGS_PER_IP_DAY ? 0 : Number(env.TRIAL_READS) || 0;
  const id = crypto.randomUUID().replace(/-/g, ""), token = randomToken();
  await env.DB.prepare("INSERT INTO users (id, token_hash, created, credits) VALUES (?, ?, ?, ?)")
    .bind(id, await sha256(token), Date.now(), trial).run();
  const u = await env.DB.prepare("SELECT * FROM users WHERE id = ?").bind(id).first<User>();
  return json({ id, token, balance: balance(u!, env) });
}

async function purchase(req: Request, env: Env, u: User) {
  const b = await req.json().catch(() => null) as { productId?: string; purchaseToken?: string } | null;
  const productId = String(b?.productId || ""), token = String(b?.purchaseToken || "");
  if (!productId || !token || token.length > 1000) return fail(400, "bad_request");
  const credits: Record<string, number> = JSON.parse(env.CREDIT_PRODUCTS || "{}");
  const fake = testMode(env) && token.startsWith("test:");
  if (!fake && !env.GOOGLE_SERVICE_ACCOUNT) return fail(503, "play_not_configured");

  if (productId === env.SUB_PRODUCT) {
    // (dönem sayacı da taşınır: yeniden kurarak aylık hak sıfırlanamaz)
    const prev = await env.DB.prepare("SELECT sub_period, sub_used, sub_expiry FROM users WHERE sub_token = ? ORDER BY sub_period DESC LIMIT 1")
      .bind(token).first<{ sub_period: number; sub_used: number; sub_expiry: number }>();
    let expiry: number;
    if (fake) expiry = prev && prev.sub_expiry > Date.now() ? prev.sub_expiry : Date.now() + 30 * 24 * HOUR;
    else {
      const r = await checkSubscription(env.GOOGLE_SERVICE_ACCOUNT!, env.PACKAGE_NAME, token);
      if (!r.ok) return fail(402, "not_active", { reason: r.reason });
      expiry = r.expiry;
    }
    // Abonelik tek hesaba bağlıdır: yeni kurulumda geri yüklenirse eski hesaptan alınır
    await env.DB.prepare("UPDATE users SET sub_token = NULL, sub_expiry = 0 WHERE sub_token = ? AND id <> ?").bind(token, u.id).run();
    const keep = prev || { sub_period: 0, sub_used: 0 };
    await env.DB.prepare("UPDATE users SET sub_token = ?, sub_product = ?, sub_expiry = ?, sub_checked = ?, sub_period = ?, sub_used = ? WHERE id = ?")
      .bind(token, productId, expiry, Date.now(), keep.sub_period, keep.sub_used, u.id).run();
  } else if (credits[productId]) {
    if (!fake) {
      const r = await checkProduct(env.GOOGLE_SERVICE_ACCOUNT!, env.PACKAGE_NAME, productId, token);
      if (!r.ok) return fail(402, "not_purchased", { reason: r.reason });
      // Satın alma başka bir hesaba yapılmışsa (jeton paylaşımı) kabul etme
      if (r.accountId && r.accountId !== u.id) return fail(403, "other_account");
    }
    const ins = await env.DB.prepare("INSERT INTO purchases (token, user_id, product, reads, created) VALUES (?, ?, ?, ?, ?) ON CONFLICT(token) DO NOTHING")
      .bind(token, u.id, productId, credits[productId], Date.now()).run();
    if (ins.meta.changes) await env.DB.prepare("UPDATE users SET credits = credits + ? WHERE id = ?").bind(credits[productId], u.id).run();
  } else return fail(400, "unknown_product");

  const nu = await refreshSub((await env.DB.prepare("SELECT * FROM users WHERE id = ?").bind(u.id).first<User>())!, env);
  return json({ ok: true, balance: balance(nu, env) });
}

// Bir hak ayır (abonelik önce, sonra kredi). Hata olursa refund() ile iade edilir; her deneme log() ile kaydedilir.
async function reserve(env: Env, u: User): Promise<Response | { refund: () => Promise<unknown>; log: (ok: boolean, i?: number, o?: number, err?: string) => Promise<number> }> {
  const day = await env.DB.prepare("SELECT COUNT(*) AS n FROM reads WHERE user_id = ? AND ts > ?").bind(u.id, Date.now() - 24 * HOUR).first<{ n: number }>();
  if ((day?.n || 0) >= DAILY_CAP) return fail(429, "daily_limit");

  // Hakkı önce ayır (aynı anda gelen isteklerde fazladan okuma olmasın): önce abonelik, sonra kredi
  u = await refreshSub(u, env);
  let source = "";
  if (u.sub_expiry > Date.now()) {
    const r = await env.DB.prepare("UPDATE users SET sub_used = sub_used + 1 WHERE id = ? AND sub_expiry > ? AND sub_used < ? RETURNING id")
      .bind(u.id, Date.now(), monthly(env)).first();
    if (r) source = "sub";
  }
  if (!source) {
    const r = await env.DB.prepare("UPDATE users SET credits = credits - 1 WHERE id = ? AND credits > 0 RETURNING id").bind(u.id).first();
    if (r) source = "credit";
  }
  if (!source) return fail(402, "no_reads", { balance: balance(u, env) });
  const refund = () => env.DB.prepare(source === "sub" ? "UPDATE users SET sub_used = MAX(0, sub_used - 1) WHERE id = ?" : "UPDATE users SET credits = credits + 1 WHERE id = ?").bind(u.id).run();
  const log = async (ok: boolean, i = 0, o = 0, err = "") => {
    const r = await env.DB.prepare("INSERT INTO reads (user_id, ts, source, ok, in_tokens, out_tokens, err) VALUES (?, ?, ?, ?, ?, ?, ?)").bind(u.id, Date.now(), source, ok ? 1 : 0, i, o, err.slice(0, 500) || null).run();
    return Number(r.meta?.last_row_id || 0);
  };
  return { refund, log };
}

// Claude hatasını sınıflandır: hesap/anahtar sorunu (kredi bitti, anahtar geçersiz) kullanıcıdan değil sunucudan kaynaklanır
function aiFailCode(e: unknown): string {
  if (!(e instanceof Anthropic.APIError)) return "ai_failed";
  if (e.status === 401 || e.status === 403) return "ai_unavailable";
  if (e.status === 400 && /credit balance|billing/i.test(String(e.message))) return "ai_unavailable";
  return "ai_failed";
}

type ImageIn = { media_type?: string; data?: string };

async function read(req: Request, env: Env, u: User) {
  const b = await req.json().catch(() => null) as { images?: ImageIn[]; text?: string } | null;
  const images = Array.isArray(b?.images) ? b!.images : [];
  const text = typeof b?.text === "string" ? b!.text.slice(0, MAX_TEXT) : "";
  if (!images.length && text.trim().length < 20) return fail(400, "empty");
  if (images.length > MAX_IMAGES) return fail(400, "too_many_images");
  for (const im of images)
    if (!im || !["image/jpeg", "image/png", "image/webp"].includes(String(im.media_type)) || typeof im.data !== "string" || im.data.length > MAX_IMAGE_B64)
      return fail(400, "bad_image");

  const r = await reserve(env, u);
  if (r instanceof Response) return r;
  const { refund, log } = r;

  const content: Anthropic.Beta.BetaContentBlockParam[] = images.map(im => ({
    type: "image", source: { type: "base64", media_type: im.media_type as "image/jpeg", data: im.data! },
  }));
  content.push({ type: "text", text: AI_INSTR + (text ? "\n\nİLAN METNİ:\n" + text : "") });

  try {
    const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, baseURL: env.ANTHROPIC_BASE_URL || undefined, maxRetries: 1, timeout: 120_000 });
    const res = await client.beta.messages.create({
      model: MODEL, max_tokens: 8000,
      betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",   // güvenlik filtresi yanlışlıkla reddederse başka modelle yeniden dener
      output_config: { effort: "low", format: { type: "json_schema", schema: AI_SCHEMA } },
      messages: [{ role: "user", content }],
    });
    if (res.stop_reason === "refusal") { await refund(); await log(false, 0, 0, "refusal"); return fail(422, "refusal") }
    const block = res.content.find(x => x.type === "text");
    const v = JSON.parse(block && block.type === "text" ? block.text : "{}");
    const ticket = await log(true, res.usage?.input_tokens || 0, res.usage?.output_tokens || 0);
    const nu = (await env.DB.prepare("SELECT * FROM users WHERE id = ?").bind(u.id).first<User>())!;
    return json({ v, ticket, balance: balance(nu, env) });
  } catch (e) {
    await refund(); await log(false, 0, 0, String(e));
    const status = e instanceof Anthropic.APIError ? e.status : 0;
    console.error("claude", status, String(e));
    return fail(502, aiFailCode(e), { status });
  }
}

const PRICE_WINDOW = 30 * 60_000;   // okumadan sonra fiyat incelemesi için süre

async function price(req: Request, env: Env, u: User) {
  const b = await req.json().catch(() => null) as { ticket?: number; data?: string } | null;
  const ticket = Number(b?.ticket) || 0;
  const data = typeof b?.data === "string" ? b!.data.slice(0, MAX_TEXT) : "";
  if (!ticket || data.trim().length < 20) return fail(400, "bad_price");
  // Bilet: bu kullanıcının son 30 dakikadaki başarılı okuması, daha önce kullanılmamış
  const t = await env.DB.prepare("UPDATE reads SET price_used = 1 WHERE id = ? AND user_id = ? AND ok = 1 AND price_used = 0 AND ts > ? RETURNING id")
    .bind(ticket, u.id, Date.now() - PRICE_WINDOW).first();
  if (!t) return fail(403, "no_ticket");
  const release = () => env.DB.prepare("UPDATE reads SET price_used = 0 WHERE id = ?").bind(ticket).run();
  try {
    const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, baseURL: env.ANTHROPIC_BASE_URL || undefined, maxRetries: 1, timeout: 90_000 });
    const res = await client.beta.messages.create({
      model: MODEL, max_tokens: 4000,
      betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",
      output_config: { effort: "low", format: { type: "json_schema", schema: PRICE_SCHEMA } },
      messages: [{ role: "user", content: PRICE_INSTR + "\n\nVERİ:\n" + data }],
    });
    if (res.stop_reason === "refusal") { await release(); return fail(422, "refusal") }
    const block = res.content.find(x => x.type === "text");
    const v = JSON.parse(block && block.type === "text" ? block.text : "{}");
    await env.DB.prepare("UPDATE reads SET in_tokens = in_tokens + ?, out_tokens = out_tokens + ? WHERE id = ?")
      .bind(res.usage?.input_tokens || 0, res.usage?.output_tokens || 0, ticket).run();
    return json({ v });
  } catch (e) {
    await release();
    const status = e instanceof Anthropic.APIError ? e.status : 0;
    console.error("claude price", status, String(e));
    return fail(502, aiFailCode(e), { status });
  }
}

type Turn = { role?: string; content?: string };

async function chat(req: Request, env: Env, u: User) {
  const b = await req.json().catch(() => null) as { context?: string; messages?: Turn[] } | null;
  const context = typeof b?.context === "string" ? b!.context.slice(0, MAX_CONTEXT) : "";
  const msgs = Array.isArray(b?.messages) ? b!.messages : [];
  // Sırayla kullanıcı / asistan; kullanıcıyla başlayıp kullanıcıyla biter
  if (!context.trim() || !msgs.length || msgs.length > MAX_TURNS || msgs.length % 2 === 0) return fail(400, "bad_chat");
  for (let i = 0; i < msgs.length; i++) {
    const m = msgs[i];
    if (!m || m.role !== (i % 2 ? "assistant" : "user") || typeof m.content !== "string" || !m.content.trim() || m.content.length > MAX_MSG * (i % 2 ? 3 : 1))
      return fail(400, "bad_chat");
  }

  const r = await reserve(env, u);
  if (r instanceof Response) return r;
  const { refund, log } = r;
  try {
    const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, baseURL: env.ANTHROPIC_BASE_URL || undefined, maxRetries: 1, timeout: 90_000 });
    const res = await client.beta.messages.create({
      model: MODEL, max_tokens: 4000,
      betas: ["server-side-fallback-2026-07-01"], fallbacks: "default",
      output_config: { effort: "low" },
      system: CHAT_INSTR + "\n\nRAPOR:\n" + context,
      messages: msgs.map(m => ({ role: m.role as "user" | "assistant", content: m.content! })),
    });
    if (res.stop_reason === "refusal") { await refund(); await log(false, 0, 0, "refusal"); return fail(422, "refusal") }
    const text = res.content.filter(x => x.type === "text").map(x => x.type === "text" ? x.text : "").join("").trim();
    if (!text) { await refund(); await log(false); return fail(502, "ai_failed", { status: 0 }) }
    await log(true, res.usage?.input_tokens || 0, res.usage?.output_tokens || 0);
    const nu = (await env.DB.prepare("SELECT * FROM users WHERE id = ?").bind(u.id).first<User>())!;
    return json({ text, balance: balance(nu, env) });
  } catch (e) {
    await refund(); await log(false, 0, 0, String(e));
    const status = e instanceof Anthropic.APIError ? e.status : 0;
    console.error("claude chat", status, String(e));
    return fail(502, aiFailCode(e), { status });
  }
}

// Yapay zekâ cevabını bildirme: kayıt tutulur, kullanıcıya hak düşmez
const REPORT_REASONS = ["yanlis", "uygunsuz", "diger"];
async function report(req: Request, env: Env, u: User) {
  let b: { reason?: unknown; answer?: unknown; question?: unknown };
  try { b = await req.json(); } catch { return fail(400, "bad_request"); }
  const reason = typeof b.reason === "string" && REPORT_REASONS.includes(b.reason) ? b.reason : "";
  const answer = typeof b.answer === "string" ? b.answer.slice(0, 2000) : "";
  const question = typeof b.question === "string" ? b.question.slice(0, 1000) : null;
  if (!reason || !answer.trim()) return fail(400, "bad_request");
  const day = await env.DB.prepare("SELECT COUNT(*) AS n FROM reports WHERE user_id = ? AND ts > ?").bind(u.id, Date.now() - 86400000).first<{ n: number }>();
  if (day && day.n >= 50) return fail(429, "too_many");
  await env.DB.prepare("INSERT INTO reports (user_id, ts, reason, answer, question) VALUES (?, ?, ?, ?, ?)").bind(u.id, Date.now(), reason, answer, question).run();
  return json({ ok: true });
}

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    const path = new URL(req.url).pathname;
    setApiBase(env.GOOGLE_API_BASE);
    try {
      if (path === "/v1/register" && req.method === "POST") return await register(req, env);
      if (path === "/v1/balance" || path === "/v1/purchase" || path === "/v1/read" || path === "/v1/chat" || path === "/v1/price" || path === "/v1/report") {
        let u = await auth(req, env);
        if (!u) return fail(401, "unauthorized");
        if (path === "/v1/balance" && req.method === "GET") { u = await refreshSub(u, env); return json({ id: u.id, balance: balance(u, env) }); }
        if (path === "/v1/purchase" && req.method === "POST") return await purchase(req, env, u);
        if (path === "/v1/read" && req.method === "POST") return await read(req, env, u);
        if (path === "/v1/chat" && req.method === "POST") return await chat(req, env, u);
        if (path === "/v1/price" && req.method === "POST") return await price(req, env, u);
        if (path === "/v1/report" && req.method === "POST") return await report(req, env, u);
      }
      if (path === "/") return json({ name: "arabacheck", ok: true });
      return fail(404, "not_found");
    } catch (e) {
      console.error(String(e));
      return fail(500, "server_error");
    }
  },
};
