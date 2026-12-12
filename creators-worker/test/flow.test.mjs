// End-to-end test of the Worker with an in-memory KV and fake YouTube/Twitch/Resend.
import test from "node:test";
import assert from "node:assert/strict";
import worker, { parseYoutube, parseTwitch } from "../src/index.js";

class MemKV {
  constructor() { this.m = new Map(); }
  async get(k) { return this.m.has(k) ? this.m.get(k) : null; }
  async put(k, v) { this.m.set(k, String(v)); }
  async delete(k) { this.m.delete(k); }
  async list({ prefix }) { return { keys: [...this.m.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) }; }
}

const channels = {
  "@bigsim": { id: "UCbig", subs: 250000, desc: "" },
  "@tinysim": { id: "UCtiny", subs: 300, desc: "" },
};
const sent = [];
globalThis.fetch = async (url, init = {}) => {
  const u = new URL(url);
  if (u.hostname === "www.googleapis.com") {
    const h = u.searchParams.get("forHandle");
    const c = channels[h];
    return Response.json({ items: c ? [{ id: c.id, snippet: { title: h.slice(1), description: c.desc }, statistics: { subscriberCount: String(c.subs), hiddenSubscriberCount: false } }] : [] });
  }
  if (u.hostname === "id.twitch.tv") return Response.json({ access_token: "tok", expires_in: 5000000 });
  if (u.pathname === "/helix/users") return Response.json({ data: [{ id: "77", display_name: "Streamy", description: channels.twitch.desc }] });
  if (u.pathname === "/helix/channels/followers") return Response.json({ total: 4200, data: [] });
  if (u.hostname === "api.resend.com") { sent.push(JSON.parse(init.body)); return Response.json({ id: "x" }); }
  throw new Error("unexpected fetch " + url);
};
channels.twitch = { desc: "" };

const keys = await crypto.subtle.generateKey({ name: "Ed25519" }, true, ["sign", "verify"]);
const env = {
  KV: new MemKV(), PROGRAM_LIVE: "true", YOUTUBE_API_KEY: "k", TWITCH_CLIENT_ID: "c", TWITCH_CLIENT_SECRET: "s",
  RESEND_API_KEY: "r", FROM_EMAIL: "Turnwater <creators@turnwater.app>", OWNER_EMAIL: "owner@example.com", ADMIN_TOKEN: "adm",
  ENTITLEMENT_PRIVATE_JWK: JSON.stringify(await crypto.subtle.exportKey("jwk", keys.privateKey)),
};
const ctx = { waitUntil: (p) => p };
const call = async (path, body, headers = {}, e = env) => {
  const r = await worker.fetch(new Request("https://w.test" + path, { method: body ? "POST" : "GET", body: body ? JSON.stringify(body) : undefined, headers: { origin: "https://turnwater.app", ...headers } }), e, ctx);
  return { status: r.status, body: await r.json() };
};

test("parsers", () => {
  assert.deepEqual(parseYoutube("https://www.youtube.com/@BigSim"), { handle: "@BigSim" });
  assert.deepEqual(parseYoutube("https://youtube.com/channel/UCabcdefghijklmnopqrstuv"), { id: "UCabcdefghijklmnopqrstuv" });
  assert.deepEqual(parseYoutube("bigsim"), { handle: "@bigsim" });
  assert.equal(parseTwitch("https://www.twitch.tv/Streamy"), "streamy");
});

test("closed until launch", async () => {
  const r = await call("/api/start", { platform: "youtube", channel: "@bigsim", email: "a@b.co" }, {}, { ...env, PROGRAM_LIVE: "false" });
  assert.equal(r.status, 403);
  assert.equal((await call("/api/status", null, {}, { ...env, PROGRAM_LIVE: "false" })).body.live, false);
});

let bigCode;
test("big YouTube channel: phrase missing, then auto code, emailed, redeemable", async () => {
  const s = await call("/api/start", { platform: "youtube", channel: "https://youtube.com/@bigsim", email: "big@ch.co" });
  assert.equal(s.status, 200);
  assert.match(s.body.phrase, /^turnwater-[a-z2-9]{6}$/);
  const miss = await call("/api/verify", { request_id: s.body.request_id });
  assert.equal(miss.status, 409);
  channels["@bigsim"].desc = "Sim games daily. " + s.body.phrase;
  const v = await call("/api/verify", { request_id: s.body.request_id });
  assert.equal(v.body.status, "issued");
  assert.match(v.body.code, /^TW-[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$/);
  assert.ok(!v.body.code.includes("13"));
  bigCode = v.body.code;
  assert.ok(sent.some((m) => m.to[0] === "big@ch.co" && m.text.includes(bigCode)));

  // same channel again gets the same code, not a second one
  const s2 = await call("/api/start", { platform: "youtube", channel: "@bigsim", email: "big@ch.co" });
  channels["@bigsim"].desc += " " + s2.body.phrase;
  assert.equal((await call("/api/verify", { request_id: s2.body.request_id })).body.code, bigCode);
});

test("redeem gives a signed entitlement the game can verify; device limit holds", async () => {
  const r = await call("/api/redeem", { code: bigCode.toLowerCase().replace(/-/g, " "), device: "dev1" });
  assert.equal(r.status, 200);
  const [payload, sig] = r.body.entitlement.split(".");
  const b = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));
  assert.ok(await crypto.subtle.verify({ name: "Ed25519" }, keys.publicKey, b(sig), new TextEncoder().encode(payload)));
  const ent = JSON.parse(new TextDecoder().decode(b(payload)));
  assert.equal(ent.sku, "turnwater_full"); assert.equal(ent.device, "dev1"); assert.equal(ent.src, "creator");
  // tampered payload fails
  const bad = b(payload); bad[5] ^= 1;
  assert.ok(!(await crypto.subtle.verify({ name: "Ed25519" }, keys.publicKey, b(sig), bad)));
  for (const d of ["dev1", "dev2", "dev3"]) assert.equal((await call("/api/redeem", { code: bigCode, device: d })).status, 200);
  assert.equal((await call("/api/redeem", { code: bigCode, device: "dev4" })).status, 409);
  assert.equal((await call("/api/redeem", { code: "TW-AAAA-BBBB-CCCC", device: "dev1" })).status, 404);
});

test("small channel and TikTok go to review; owner approves; code emailed", async () => {
  const s = await call("/api/start", { platform: "youtube", channel: "@tinysim", email: "tiny@ch.co" });
  channels["@tinysim"].desc = s.body.phrase;
  assert.equal((await call("/api/verify", { request_id: s.body.request_id })).body.status, "pending");
  const t = await call("/api/start", { platform: "tiktok", channel: "https://tiktok.com/@clipper", email: "tt@ch.co", note: "80k followers" });
  assert.equal(t.body.auto, false);
  assert.equal((await call("/api/verify", { request_id: t.body.request_id })).body.status, "pending");
  assert.equal((await call("/api/admin/pending", null)).status, 401);
  const list = await call("/api/admin/pending", null, { authorization: "Bearer adm" });
  assert.equal(list.body.pending.length, 2);
  const ok = await call("/api/admin/approve", { id: t.body.request_id }, { authorization: "Bearer adm" });
  assert.match(ok.body.code, /^TW-/);
  assert.ok(sent.some((m) => m.to[0] === "tt@ch.co" && m.text.includes(ok.body.code)));
  assert.equal((await call("/api/admin/pending", null, { authorization: "Bearer adm" })).body.pending.length, 1);
  assert.ok(sent.some((m) => m.to[0] === "owner@example.com"));
});

test("Twitch auto path and daily cap", async () => {
  const s = await call("/api/start", { platform: "twitch", channel: "twitch.tv/streamy", email: "st@ch.co" });
  channels.twitch.desc = "hi " + s.body.phrase;
  const v = await call("/api/verify", { request_id: s.body.request_id }, {}, { ...env, DAILY_AUTO_CAP: "1" });
  assert.equal(v.body.status, "pending"); // the big YouTube channel already used today's single slot
  const v2 = await call("/api/verify", { request_id: s.body.request_id });
  assert.equal(v2.body.status, "pending"); // already queued: stays in review
});

test("batch codes for platforms", async () => {
  const r = await call("/api/admin/batch", { label: "keymailer", count: 5 }, { authorization: "Bearer adm" });
  assert.equal(r.body.codes.length, 5);
  assert.equal(new Set(r.body.codes).size, 5);
  assert.equal((await call("/api/redeem", { code: r.body.codes[0], device: "k1" })).status, 200);
});

test("bad input", async () => {
  assert.equal((await call("/api/start", { platform: "myspace", channel: "x", email: "a@b.co" })).status, 400);
  assert.equal((await call("/api/start", { platform: "youtube", channel: "@x", email: "nope" })).status, 400);
});
