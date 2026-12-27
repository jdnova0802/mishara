import { createHmac } from "node:crypto";
import { strict as assert } from "node:assert";
import {
  decisionSign,
  handleIssuingAuthorization,
  hashPayload,
  verifyStripeSignature,
} from "./worker.mjs";

const secret = "whsec_test";
const body = JSON.stringify({
  type: "issuing_authorization.request",
  data: { object: { id: "iauth_x", amount: 0, currency: "usd", pending_request: { amount: 107 } } },
});
const t = "1700000000";
const v1 = createHmac("sha256", secret).update(`${t}.${body}`).digest("hex");
const header = `t=${t},v1=${v1}`;

assert.equal(await verifyStripeSignature(body, header, secret), true);
assert.equal(await verifyStripeSignature(body, header, "wrong"), false);

const sign = await decisionSign({
  stripePayload: { id: "iauth_x", amount: 0 },
  policyVersionHash: "aa",
  merkleRoot: "bb",
});
assert.equal(sign.policy_version_hash, "aa");
assert.equal(sign.merkle_root, "bb");
assert.equal(typeof sign.stripe_payload_hash, "string");
assert.equal(sign.stripe_payload_hash.length, 64);
assert.equal(await hashPayload({ a: 1, b: 2 }), await hashPayload({ b: 2, a: 1 }));

const closed = await handleIssuingAuthorization(
  new Request("https://worker.example/", { method: "POST", body, headers: { "Stripe-Signature": header } }),
  { STRIPE_ISSUING_WEBHOOK_SECRET: secret },
);
assert.equal(closed.status, 200);
assert.equal(closed.headers.get("Stripe-Version"), "2025-02-24.acacia");
const closedJson = await closed.json();
assert.equal(closedJson.approved, false);
assert.equal(Object.keys(closedJson).join(","), "approved");

const bad = await handleIssuingAuthorization(
  new Request("https://worker.example/", { method: "POST", body, headers: { "Stripe-Signature": "t=1,v1=dead" } }),
  { STRIPE_ISSUING_WEBHOOK_SECRET: secret },
);
assert.equal(bad.status, 400);

const other = await handleIssuingAuthorization(
  new Request("https://worker.example/", {
    method: "POST",
    body: JSON.stringify({ type: "charge.succeeded" }),
  }),
  { GATE_DEV_MODE: "1" },
);
assert.equal((await other.json()).ignored, "charge.succeeded");

console.log("ok");
