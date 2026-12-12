// Turnwater unlock client. The game imports this when the one-time unlock lands.
// It checks signed entitlements offline with the PUBLIC key only, so a code works on a plane,
// and nobody can make a fake unlock without the private key held by the Worker.
//
//   import { redeemCode, hasUnlock } from "/creators/unlock-client.js";
//   if (await hasUnlock(PUBLIC_JWK)) { ...full game... }
//   await redeemCode(API_BASE, PUBLIC_JWK, "TW-ABCD-EFGH-JKLM");
//
// The same entitlement format can carry store purchases later (src: "store"), so the game
// has one place that answers "is this player unlocked?".

const STORE_KEY = "turnwater.entitlement";
const DEVICE_KEY = "turnwater.device";

export function deviceId() {
  let id = localStorage.getItem(DEVICE_KEY);
  if (!id) {
    const b = new Uint8Array(16); crypto.getRandomValues(b);
    id = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
    localStorage.setItem(DEVICE_KEY, id);
  }
  return id;
}

export async function verifyEntitlement(publicJwk, token, sku = "turnwater_full") {
  try {
    const [payload, sig] = String(token).split(".");
    const key = await crypto.subtle.importKey("jwk", publicJwk, { name: "Ed25519" }, false, ["verify"]);
    const ok = await crypto.subtle.verify({ name: "Ed25519" }, key, fromB64url(sig), new TextEncoder().encode(payload));
    if (!ok) return null;
    const ent = JSON.parse(new TextDecoder().decode(fromB64url(payload)));
    if (ent.sku !== sku || ent.device !== deviceId()) return null;
    return ent;
  } catch { return null; }
}

export async function hasUnlock(publicJwk, sku) {
  const t = localStorage.getItem(STORE_KEY);
  return t ? !!(await verifyEntitlement(publicJwk, t, sku)) : false;
}

export async function redeemCode(apiBase, publicJwk, code) {
  const r = await fetch(apiBase.replace(/\/$/, "") + "/api/redeem", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ code, device: deviceId() }),
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || "That code didn't work.");
  const ent = await verifyEntitlement(publicJwk, d.entitlement);
  if (!ent) throw new Error("That code didn't work.");
  localStorage.setItem(STORE_KEY, d.entitlement);
  return ent;
}

function fromB64url(s) {
  const b = atob(String(s).replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));
  return Uint8Array.from(b, (c) => c.charCodeAt(0));
}
