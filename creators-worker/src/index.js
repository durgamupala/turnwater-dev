// Turnwater creator access: free unlock codes for creators, zero cost.
// Runs on a Cloudflare Worker (free plan) with one KV namespace.
//
// Flow
//   1. POST /api/start   {platform, channel, email, turnstile}
//        -> {request_id, phrase}   creator pastes the phrase in their channel description / bio
//   2. POST /api/verify  {request_id}
//        YouTube / Twitch: the Worker reads the public channel (free APIs), checks the phrase is
//        there and the audience is big enough, then issues a code (shown + emailed).
//        Other platforms (TikTok, Instagram, Kick, blogs, ...): queued for a one-tap review.
//   3. POST /api/redeem  {code, device}
//        Called by the game. Returns an entitlement signed with Ed25519. The game holds only
//        the public key, so it can check the unlock offline and nobody can forge one.
//   Admin (Authorization: Bearer ADMIN_TOKEN):
//     GET  /api/admin/pending          list the review queue
//     POST /api/admin/approve {id}     issue + email a code
//     POST /api/admin/reject  {id}
//     GET  /api/admin/stats
//   Public: GET /api/status, GET /api/pubkey
//
// Everything is switched off until PROGRAM_LIVE = "true".

const PLATFORMS_AUTO = ["youtube", "twitch"];
const PLATFORMS_REVIEW = ["tiktok", "instagram", "kick", "x", "facebook", "blog", "discord", "other"];
const CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ2456789"; // no 0/O, 1/I, 3 (codes never show "13")
const DAY = 86400;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const cors = corsHeaders(request, env);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    try {
      const res = await route(request, url, env, ctx);
      for (const [k, v] of Object.entries(cors)) res.headers.set(k, v);
      return res;
    } catch (err) {
      const status = err.status || 500;
      const body = { error: err.publicMessage || "Something went wrong. Please try again in a minute." };
      if (status === 500) console.error(err && err.stack || err);
      return json(body, status, cors);
    }
  },
};

async function route(request, url, env, ctx) {
  const p = url.pathname.replace(/\/+$/, "");
  if (request.method === "GET" && p === "/api/status") return json(status(env));
  if (request.method === "GET" && p === "/api/pubkey") return json({ jwk: JSON.parse(env.ENTITLEMENT_PUBLIC_JWK || "null") });
  if (p.startsWith("/api/admin/")) return admin(request, p, env);
  if (request.method !== "POST") throw fail(404, "Not found.");
  if (p === "/api/redeem") return redeem(request, env); // the game may redeem even before creator sign-up opens
  if (!isLive(env)) throw fail(403, "Creator access opens at launch.");
  if (p === "/api/start") return start(request, env);
  if (p === "/api/verify") return verify(request, env, ctx);
  throw fail(404, "Not found.");
}

// ---------- public steps ----------

function status(env) {
  return {
    live: isLive(env),
    auto_platforms: PLATFORMS_AUTO,
    review_platforms: PLATFORMS_REVIEW,
    min_youtube: num(env.MIN_YOUTUBE_SUBS, 1000),
    min_twitch: num(env.MIN_TWITCH_FOLLOWERS, 500),
    turnstile_site_key: env.TURNSTILE_SITE_KEY || null,
  };
}

async function start(request, env) {
  const ip = request.headers.get("cf-connecting-ip") || "0";
  await rateLimit(env, "start:" + ip, 12, 3600);
  const body = await readJson(request);
  const platform = String(body.platform || "").toLowerCase();
  if (!PLATFORMS_AUTO.includes(platform) && !PLATFORMS_REVIEW.includes(platform)) throw fail(400, "Pick your main platform.");
  const channel = clean(body.channel, 300);
  if (!channel) throw fail(400, "Add your channel link or handle.");
  const email = clean(body.email, 200).toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) throw fail(400, "That email doesn't look right.");
  const note = clean(body.note, 600);
  await checkTurnstile(env, body.turnstile, ip);

  const id = randomId(18);
  const phrase = "turnwater-" + randomCode(6).toLowerCase();
  const req = { id, platform, channel, email, note, phrase, created: now(), status: "started" };
  await env.KV.put("req:" + id, JSON.stringify(req), { expirationTtl: 7 * DAY });
  return json({
    request_id: id,
    phrase,
    auto: PLATFORMS_AUTO.includes(platform),
    instructions: PLATFORMS_AUTO.includes(platform)
      ? `Paste ${phrase} anywhere in your ${platform === "youtube" ? "channel description" : "Twitch bio"}, save, then press Verify. You can remove it once your code arrives.`
      : `Paste ${phrase} in your profile bio (or a pinned post), then press Send. We check by hand and email you, usually within a day.`,
  });
}

async function verify(request, env, ctx) {
  const ip = request.headers.get("cf-connecting-ip") || "0";
  await rateLimit(env, "verify:" + ip, 30, 3600);
  const body = await readJson(request);
  const req = await getJson(env, "req:" + clean(body.request_id, 64));
  if (!req) throw fail(404, "That request has expired. Please start again.");
  if (req.status === "issued") return json({ status: "issued", code: req.code, message: "Your code is ready (we emailed it too)." });
  if (req.status === "pending") return json({ status: "pending", message: "You're in the review queue. We'll email you, usually within a day." });
  if (req.status === "rejected") throw fail(403, "Sorry, this request wasn't approved.");

  if (!PLATFORMS_AUTO.includes(req.platform)) {
    if (req.status !== "pending") {
      req.status = "pending";
      req.queued = now();
      await env.KV.put("req:" + req.id, JSON.stringify(req), { expirationTtl: 30 * DAY });
      await env.KV.put("pending:" + req.id, "1", { expirationTtl: 30 * DAY });
      ctx && ctx.waitUntil && ctx.waitUntil(notifyOwner(env, req));
    }
    return json({ status: "pending", message: "Thanks! We'll look at your channel and email you, usually within a day." });
  }

  const ch = req.platform === "youtube" ? await youtubeChannel(env, req.channel) : await twitchChannel(env, req.channel);
  if (!ch) throw fail(404, `We couldn't find that ${req.platform === "youtube" ? "YouTube channel" : "Twitch channel"}. Check the link or handle.`);
  if (!ch.description.toLowerCase().includes(req.phrase)) {
    throw fail(409, `We can't see ${req.phrase} on your channel yet. Changes can take a few minutes to show. Try again shortly.`);
  }
  const min = req.platform === "youtube" ? num(env.MIN_YOUTUBE_SUBS, 1000) : num(env.MIN_TWITCH_FOLLOWERS, 500);
  const existing = await env.KV.get(`chan:${req.platform}:${ch.id}`);
  if (existing) {
    req.status = "issued"; req.code = existing;
    await env.KV.put("req:" + req.id, JSON.stringify(req), { expirationTtl: 30 * DAY });
    return json({ status: "issued", code: existing, message: "This channel already has a code. Here it is again." });
  }
  if (ch.hidden || ch.audience < min) {
    // Not an auto-pass: put it in the review queue instead of a hard no. Small, active channels can be gold.
    req.status = "pending"; req.queued = now(); req.channel_id = ch.id; req.channel_title = ch.title; req.audience = ch.audience;
    await env.KV.put("req:" + req.id, JSON.stringify(req), { expirationTtl: 30 * DAY });
    await env.KV.put("pending:" + req.id, "1", { expirationTtl: 30 * DAY });
    ctx && ctx.waitUntil && ctx.waitUntil(notifyOwner(env, req));
    return json({ status: "pending", message: "Thanks! Your channel is verified. We review smaller channels by hand and will email you, usually within a day." });
  }
  const cap = num(env.DAILY_AUTO_CAP, 50);
  const dayKey = "day:" + new Date().toISOString().slice(0, 10);
  const used = num(await env.KV.get(dayKey), 0);
  if (used >= cap) {
    req.status = "pending"; req.queued = now(); req.channel_id = ch.id; req.channel_title = ch.title; req.audience = ch.audience;
    await env.KV.put("req:" + req.id, JSON.stringify(req), { expirationTtl: 30 * DAY });
    await env.KV.put("pending:" + req.id, "1", { expirationTtl: 30 * DAY });
    return json({ status: "pending", message: "Today's codes are all claimed. You're in the queue and we'll email you soon." });
  }
  await env.KV.put(dayKey, String(used + 1), { expirationTtl: 2 * DAY });
  req.channel_id = ch.id; req.channel_title = ch.title; req.audience = ch.audience;
  const code = await issue(env, req, "auto");
  return json({ status: "issued", code, message: "Verified. Your code is below and on its way to your inbox." });
}

async function redeem(request, env) {
  const ip = request.headers.get("cf-connecting-ip") || "0";
  await rateLimit(env, "redeem:" + ip, 40, 3600);
  const body = await readJson(request);
  const code = normaliseCode(body.code);
  const device = clean(body.device, 80);
  if (!code || !device) throw fail(400, "Enter your code.");
  const rec = await getJson(env, "code:" + code);
  if (!rec || rec.revoked) throw fail(404, "That code isn't valid.");
  rec.devices = rec.devices || [];
  if (!rec.devices.includes(device)) {
    if (rec.devices.length >= num(env.MAX_DEVICES_PER_CODE, 3)) throw fail(409, "This code is already in use on its devices. Email us if you changed phones.");
    rec.devices.push(device);
    rec.first_redeemed = rec.first_redeemed || now();
    await env.KV.put("code:" + code, JSON.stringify(rec));
  }
  const entitlement = { v: 1, sku: env.SKU || "turnwater_full", src: "creator", code, device, iat: now() };
  const payload = b64url(new TextEncoder().encode(JSON.stringify(entitlement)));
  const sig = await sign(env, payload);
  return json({ entitlement: payload + "." + sig });
}

// ---------- admin ----------

async function admin(request, p, env) {
  const auth = request.headers.get("authorization") || "";
  if (!env.ADMIN_TOKEN || !timingSafeEqual(auth, "Bearer " + env.ADMIN_TOKEN)) throw fail(401, "Not allowed.");
  if (request.method === "GET" && p === "/api/admin/pending") {
    const list = await env.KV.list({ prefix: "pending:" });
    const out = [];
    for (const k of list.keys) {
      const r = await getJson(env, "req:" + k.name.slice(8));
      if (r) out.push(r);
    }
    out.sort((a, b) => a.queued - b.queued);
    return json({ pending: out });
  }
  if (request.method === "GET" && p === "/api/admin/stats") {
    const codes = await env.KV.list({ prefix: "code:" });
    const pending = await env.KV.list({ prefix: "pending:" });
    return json({ codes_issued: codes.keys.length, pending: pending.keys.length, live: isLive(env) });
  }
  if (request.method === "POST" && (p === "/api/admin/approve" || p === "/api/admin/reject")) {
    const body = await readJson(request);
    const id = clean(body.id, 64);
    const req = await getJson(env, "req:" + id);
    if (!req) throw fail(404, "No such request.");
    await env.KV.delete("pending:" + id);
    if (p.endsWith("reject")) {
      req.status = "rejected";
      await env.KV.put("req:" + id, JSON.stringify(req), { expirationTtl: 30 * DAY });
      return json({ ok: true });
    }
    const code = req.code || (await issue(env, req, "review"));
    return json({ ok: true, code });
  }
  if (request.method === "POST" && p === "/api/admin/issue") {
    // Hand out a code directly, e.g. to a press outlet you emailed yourself.
    const body = await readJson(request);
    const req = { id: randomId(18), platform: clean(body.platform, 20) || "press", channel: clean(body.channel, 300), email: clean(body.email, 200), created: now() };
    const code = await issue(env, req, "manual", body.send_email !== false);
    return json({ ok: true, code });
  }
  if (request.method === "POST" && p === "/api/admin/batch") {
    // A batch of codes for Keymailer, Woovit or a giveaway. No email; download as a list.
    const body = await readJson(request);
    const label = clean(body.label, 40) || "batch";
    const count = Math.max(1, Math.min(200, num(body.count, 50)));
    const codes = [];
    for (let i = 0; i < count; i++) codes.push(await issue(env, { platform: label, channel: label, created: now() }, "batch", false));
    return json({ ok: true, label, codes });
  }
  throw fail(404, "Not found.");
}

// ---------- codes ----------

async function issue(env, req, how, sendMail = true) {
  let code;
  for (let i = 0; i < 8; i++) {
    code = "TW-" + randomCode(4) + "-" + randomCode(4) + "-" + randomCode(4);
    if (!code.includes("13") && !(await env.KV.get("code:" + code))) break;
  }
  const rec = { code, platform: req.platform, channel: req.channel, channel_id: req.channel_id || null, title: req.channel_title || null,
    audience: req.audience ?? null, email: req.email, issued: now(), how, devices: [] };
  await env.KV.put("code:" + code, JSON.stringify(rec));
  if (req.channel_id) await env.KV.put(`chan:${req.platform}:${req.channel_id}`, code);
  req.status = "issued"; req.code = code;
  if (req.id) await env.KV.put("req:" + req.id, JSON.stringify(req), { expirationTtl: 30 * DAY });
  if (sendMail && req.email) await sendCodeEmail(env, req.email, code, req.channel_title || req.channel);
  return code;
}

function normaliseCode(s) {
  const raw = String(s || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  const body = raw.startsWith("TW") ? raw.slice(2) : raw;
  if (body.length !== 12) return null;
  return "TW-" + body.slice(0, 4) + "-" + body.slice(4, 8) + "-" + body.slice(8);
}

// ---------- platforms (free public APIs) ----------

export function parseYoutube(input) {
  const s = String(input).trim();
  let m = s.match(/youtube\.com\/channel\/(UC[\w-]{22})/i) || s.match(/^(UC[\w-]{22})$/);
  if (m) return { id: m[1] };
  m = s.match(/youtube\.com\/(@[\w.\-·]+)/i) || s.match(/^(@[\w.\-·]+)$/);
  if (m) return { handle: m[1] };
  m = s.match(/youtube\.com\/(?:c|user)\/([\w.\-]+)/i);
  if (m) return { handle: "@" + m[1] };
  if (/^[\w.\-]{3,}$/.test(s)) return { handle: "@" + s };
  return null;
}

async function youtubeChannel(env, input) {
  if (!env.YOUTUBE_API_KEY) throw fail(503, "YouTube checks aren't set up yet.");
  const q = parseYoutube(input);
  if (!q) return null;
  const params = new URLSearchParams({ part: "snippet,statistics", key: env.YOUTUBE_API_KEY });
  if (q.id) params.set("id", q.id); else params.set("forHandle", q.handle);
  const r = await fetch("https://www.googleapis.com/youtube/v3/channels?" + params);
  if (!r.ok) throw fail(502, "YouTube didn't answer. Please try again in a minute.");
  const data = await r.json();
  const it = data.items && data.items[0];
  if (!it) return null;
  return {
    id: it.id,
    title: it.snippet.title,
    description: it.snippet.description || "",
    audience: num(it.statistics.subscriberCount, 0),
    hidden: !!it.statistics.hiddenSubscriberCount,
  };
}

export function parseTwitch(input) {
  const s = String(input).trim();
  const m = s.match(/twitch\.tv\/([A-Za-z0-9_]{3,25})/i) || s.match(/^@?([A-Za-z0-9_]{3,25})$/);
  return m ? m[1].toLowerCase() : null;
}

async function twitchToken(env) {
  const cached = await env.KV.get("twitch:token");
  if (cached) return cached;
  if (!env.TWITCH_CLIENT_ID || !env.TWITCH_CLIENT_SECRET) throw fail(503, "Twitch checks aren't set up yet.");
  const r = await fetch("https://id.twitch.tv/oauth2/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ client_id: env.TWITCH_CLIENT_ID, client_secret: env.TWITCH_CLIENT_SECRET, grant_type: "client_credentials" }),
  });
  if (!r.ok) throw fail(502, "Twitch didn't answer. Please try again in a minute.");
  const t = await r.json();
  await env.KV.put("twitch:token", t.access_token, { expirationTtl: Math.max(60, Math.min(t.expires_in - 300, 30 * DAY)) });
  return t.access_token;
}

async function twitchChannel(env, input) {
  const login = parseTwitch(input);
  if (!login) return null;
  const token = await twitchToken(env);
  const h = { "Client-Id": env.TWITCH_CLIENT_ID, Authorization: "Bearer " + token };
  const u = await fetch("https://api.twitch.tv/helix/users?login=" + encodeURIComponent(login), { headers: h });
  if (!u.ok) throw fail(502, "Twitch didn't answer. Please try again in a minute.");
  const user = (await u.json()).data?.[0];
  if (!user) return null;
  // With an app token this endpoint returns the follower total (no list), which is all we need.
  const f = await fetch("https://api.twitch.tv/helix/channels/followers?broadcaster_id=" + user.id, { headers: h });
  const total = f.ok ? num((await f.json()).total, 0) : 0;
  return { id: user.id, title: user.display_name, description: user.description || "", audience: total, hidden: false };
}

// ---------- email (Resend free plan: 100/day, 3,000/month) ----------

async function sendEmail(env, to, subject, text, html) {
  if (!env.RESEND_API_KEY || !env.FROM_EMAIL) return false; // codes are always shown on screen too
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: "Bearer " + env.RESEND_API_KEY, "content-type": "application/json" },
    body: JSON.stringify({ from: env.FROM_EMAIL, to: [to], subject, text, html, reply_to: env.REPLY_TO || undefined }),
  });
  if (!r.ok) console.error("email failed", r.status, await r.text());
  return r.ok;
}

async function sendCodeEmail(env, to, code, who) {
  const play = env.PLAY_URL || "https://turnwater.app/play/";
  const press = env.PRESS_URL || "https://turnwater.app/press/";
  const text = `Hi${who ? " " + who : ""},

Here is your free Turnwater code: ${code}

Open ${play} , tap Unlock, and enter the code. It works on up to three of your devices.

Everything you need for videos, streams and posts (trailer, logo, art, facts) is at ${press}
You are free to monetise your videos and streams of Turnwater.

Thanks for taking a look. We read every video and stream we hear about.
Wavecairn Games`;
  const html = `<div style="font-family:Georgia,serif;background:#070B14;color:#F4F1EA;padding:28px;border-radius:10px">
<p>Hi${who ? " " + escapeHtml(who) : ""},</p><p>Here is your free <b>Turnwater</b> code:</p>
<p style="font-size:26px;letter-spacing:3px;color:#E8A33D;font-family:monospace">${code}</p>
<p>Open <a style="color:#3FB8AF" href="${play}">${play}</a>, tap <b>Unlock</b>, and enter the code. It works on up to three of your devices.</p>
<p>Trailer, logo, art and facts for your video: <a style="color:#3FB8AF" href="${press}">${press}</a>. You are free to monetise your videos and streams of Turnwater.</p>
<p>Wavecairn Games</p></div>`;
  return sendEmail(env, to, "Your free Turnwater code", text, html);
}

async function notifyOwner(env, req) {
  if (!env.OWNER_EMAIL) return;
  const admin = env.ADMIN_URL || "https://turnwater.app/creators/admin.html";
  await sendEmail(env, env.OWNER_EMAIL, `Creator waiting: ${req.channel_title || req.channel} (${req.platform})`,
    `${req.platform}: ${req.channel}\nAudience: ${req.audience ?? "unknown"}\nNote: ${req.note || "-"}\n\nApprove or reject: ${admin}`,
    undefined);
}

// ---------- Ed25519 entitlements ----------

async function sign(env, payloadB64) {
  if (!env.ENTITLEMENT_PRIVATE_JWK) throw fail(503, "Unlocks aren't set up yet.");
  const key = await crypto.subtle.importKey("jwk", JSON.parse(env.ENTITLEMENT_PRIVATE_JWK), { name: "Ed25519" }, false, ["sign"]);
  const sig = await crypto.subtle.sign({ name: "Ed25519" }, key, new TextEncoder().encode(payloadB64));
  return b64url(new Uint8Array(sig));
}

// ---------- helpers ----------

async function checkTurnstile(env, token, ip) {
  if (!env.TURNSTILE_SECRET) return; // optional until the owner adds it
  const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    body: new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: String(token || ""), remoteip: ip }),
  });
  const d = await r.json().catch(() => ({}));
  if (!d.success) throw fail(400, "Please complete the check box and try again.");
}

async function rateLimit(env, key, max, windowSec) {
  // Prefer the free Rate Limiting binding: it costs no KV writes (KV free plan = 1,000 writes/day).
  if (env.RL && env.RL.limit) {
    const { success } = await env.RL.limit({ key });
    if (!success) throw fail(429, "Too many tries. Please wait a little and try again.");
    return;
  }
  const k = "rl:" + key + ":" + Math.floor(Date.now() / 1000 / windowSec);
  const n = num(await env.KV.get(k), 0);
  if (n >= max) throw fail(429, "Too many tries. Please wait a little and try again.");
  await env.KV.put(k, String(n + 1), { expirationTtl: Math.max(60, windowSec * 2) });
}

function isLive(env) { return String(env.PROGRAM_LIVE || "").toLowerCase() === "true"; }
function corsHeaders(request, env) {
  const origin = request.headers.get("origin") || "";
  const allowed = (env.ALLOWED_ORIGINS || "https://turnwater.app,https://www.turnwater.app,https://durgamupala.github.io").split(",");
  return {
    "Access-Control-Allow-Origin": allowed.includes(origin) ? origin : allowed[0],
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "content-type,authorization",
    Vary: "Origin",
  };
}
function json(obj, status = 200, headers = {}) {
  return new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...headers } });
}
function fail(status, msg) { const e = new Error(msg); e.status = status; e.publicMessage = msg; return e; }
async function readJson(request) {
  const t = await request.text();
  if (t.length > 8000) throw fail(413, "Too much text.");
  try { return JSON.parse(t || "{}"); } catch { throw fail(400, "Bad request."); }
}
async function getJson(env, key) { const v = await env.KV.get(key); return v ? JSON.parse(v) : null; }
function clean(s, max) { return String(s ?? "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, max); }
function num(v, d) { const n = Number(v); return Number.isFinite(n) ? n : d; }
function now() { return Math.floor(Date.now() / 1000); }
function randomCode(n) {
  const out = []; const buf = new Uint8Array(n * 2); crypto.getRandomValues(buf);
  for (let i = 0; out.length < n && i < buf.length; i++) if (buf[i] < 248) out.push(CODE_ALPHABET[buf[i] % CODE_ALPHABET.length]);
  while (out.length < n) out.push(CODE_ALPHABET[0]);
  return out.join("");
}
function randomId(n) { const b = new Uint8Array(n); crypto.getRandomValues(b); return b64url(b); }
function b64url(bytes) { let s = ""; for (const b of bytes) s += String.fromCharCode(b); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function timingSafeEqual(a, b) { if (a.length !== b.length) return false; let r = 0; for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i); return r === 0; }
