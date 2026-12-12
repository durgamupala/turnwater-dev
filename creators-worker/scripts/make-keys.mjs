// Makes the Ed25519 key pair for signed unlocks. Run once: node scripts/make-keys.mjs
// PRIVATE goes into the Worker as a secret. PUBLIC goes into wrangler.toml and the game.
const { publicKey, privateKey } = await crypto.subtle.generateKey({ name: "Ed25519" }, true, ["sign", "verify"]);
const pub = await crypto.subtle.exportKey("jwk", publicKey);
const priv = await crypto.subtle.exportKey("jwk", privateKey);
console.log("PUBLIC (safe to publish):\n" + JSON.stringify(pub));
console.log("\nPRIVATE (secret, never commit):\n" + JSON.stringify(priv));
console.log("\nSet it with: npx wrangler secret put ENTITLEMENT_PRIVATE_JWK   (paste the PRIVATE line)");
