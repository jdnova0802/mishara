/**
 * Drop-in issuing_authorization.request handler.
 * Stripe body stays { approved }. Decision-sign hashes are computed here
 * and forwarded to Gate; they are not appended to the Stripe reply.
 */

export const STRIPE_RESPONSE_API_VERSION = "2025-02-24.acacia";

function canonicalJson(obj) {
  if (obj === null || typeof obj !== "object") {
    return JSON.stringify(obj);
  }
  if (Array.isArray(obj)) {
    return `[${obj.map((x) => canonicalJson(x)).join(",")}]`;
  }
  const keys = Object.keys(obj).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(obj[k])}`).join(",")}}`;
}

async function sha256Hex(text) {
  const data = new TextEncoder().encode(text);
  if (globalThis.crypto?.subtle) {
    const buf = await globalThis.crypto.subtle.digest("SHA-256", data);
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  const { createHash } = await import("node:crypto");
  return createHash("sha256").update(text).digest("hex");
}

export async function hashPayload(obj) {
  return sha256Hex(canonicalJson(obj ?? {}));
}

function stripePayloadCore(auth) {
  const body = auth && typeof auth === "object" ? auth : {};
  return {
    id: body.id ?? null,
    amount: body.amount ?? null,
    currency: body.currency ?? null,
    merchant_data: body.merchant_data ?? null,
    pending_request: body.pending_request ?? null,
    status: body.status ?? null,
  };
}

export async function decisionSign({
  stripePayload,
  policyVersionHash = "",
  merkleRoot = "",
} = {}) {
  return {
    stripe_payload_hash: await hashPayload(stripePayloadCore(stripePayload)),
    policy_version_hash: policyVersionHash || null,
    merkle_root: merkleRoot || null,
  };
}

function parseStripeSignature(header) {
  const out = { t: "", v1: [] };
  for (const part of String(header || "").split(",")) {
    const [k, v] = part.split("=", 2);
    if (k === "t") out.t = v || "";
    if (k === "v1" && v) out.v1.push(v);
  }
  return out;
}

async function hmacSha256Hex(secret, message) {
  if (globalThis.crypto?.subtle) {
    const key = await globalThis.crypto.subtle.importKey(
      "raw",
      new TextEncoder().encode(secret),
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["sign"],
    );
    const buf = await globalThis.crypto.subtle.sign(
      "HMAC",
      key,
      new TextEncoder().encode(message),
    );
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  const { createHmac } = await import("node:crypto");
  return createHmac("sha256", secret).update(message).digest("hex");
}

function timingSafeEqualHex(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

export async function verifyStripeSignature(rawBody, header, secret) {
  if (!secret) return false;
  const parsed = parseStripeSignature(header);
  if (!parsed.t || !parsed.v1.length) return false;
  const expected = await hmacSha256Hex(secret, `${parsed.t}.${rawBody}`);
  return parsed.v1.some((got) => timingSafeEqualHex(got, expected));
}

function stripeJson(payload, status, env) {
  const version =
    (env && (env.STRIPE_API_VERSION || env.STRIPE_RESPONSE_API_VERSION)) ||
    STRIPE_RESPONSE_API_VERSION;
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json",
      "Stripe-Version": version,
    },
  });
}

export async function handleIssuingAuthorization(request, env = {}) {
  if (request.method !== "POST") {
    return stripeJson({ error: "method_not_allowed" }, 405, env);
  }
  const raw = await request.text();
  const sig = request.headers.get("Stripe-Signature") || "";
  const secret = (
    env.STRIPE_ISSUING_WEBHOOK_SECRET ||
    env.STRIPE_WEBHOOK_SECRET ||
    ""
  ).trim();
  const dev =
    String(env.GATE_DEV_MODE || "")
      .trim()
      .toLowerCase() === "1" ||
    String(env.GATE_DEV_MODE || "")
      .trim()
      .toLowerCase() === "true";

  if (secret) {
    const ok = await verifyStripeSignature(raw, sig, secret);
    if (!ok) return stripeJson({ error: "invalid signature" }, 400, env);
  } else if (!dev) {
    return stripeJson({ error: "issuing webhook not configured" }, 500, env);
  }

  let event;
  try {
    event = JSON.parse(raw || "{}");
  } catch {
    return stripeJson({ error: "invalid json" }, 400, env);
  }
  const type = event.type || "";
  const auth =
    event.data && typeof event.data === "object" && event.data.object
      ? event.data.object
      : event;
  if (type && type !== "issuing_authorization.request") {
    return stripeJson({ received: true, ignored: type }, 200, env);
  }

  await decisionSign({
    stripePayload: auth,
    policyVersionHash: env.GATE_POLICY_VERSION_HASH || "",
    merkleRoot: env.GATE_MERKLE_ROOT || "",
  });

  const gateUrl = String(env.GATE_URL || "").replace(/\/$/, "");
  if (!gateUrl) {
    return stripeJson({ approved: false }, 200, env);
  }

  const headers = {
    "Content-Type": "application/json",
    "Stripe-Version":
      env.STRIPE_API_VERSION || STRIPE_RESPONSE_API_VERSION,
  };
  if (sig) headers["Stripe-Signature"] = sig;

  let res;
  try {
    res = await fetch(`${gateUrl}/v1/issuing/authorization`, {
      method: "POST",
      headers,
      body: raw,
    });
  } catch {
    return stripeJson({ approved: false }, 200, env);
  }
  const data = await res.json().catch(() => ({}));
  const approved =
    data && typeof data.approved === "boolean"
      ? data.approved
      : Boolean(data?.stripe_response?.approved);
  return stripeJson({ approved }, 200, env);
}

export default {
  fetch(request, env) {
    return handleIssuingAuthorization(request, env);
  },
};
