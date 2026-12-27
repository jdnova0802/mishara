# @gate/issuing-webhook

Drop-in Cloudflare Worker for Stripe `issuing_authorization.request`. Paste one URL in Dashboard. Gate signs Stripe payload hash + policy version hash + Merkle root. Do not put extra JSON on the Stripe reply — body is `{ approved }`.

## Under 15 minutes

1. Copy `gate/sdk/issuing/` (or `npm pack` this folder).
2. `npx wrangler deploy` using `wrangler.toml.example`.
3. Secrets: `STRIPE_ISSUING_WEBHOOK_SECRET`, `GATE_URL` (`https://gate.velaru.xyz`).
4. Stripe Dashboard → Settings → Issuing → realtime authorization → this Worker URL.

Without `GATE_URL` the Worker fail-closes (`approved: false`). Snapshot-only: it does not call link-graph, anomaly, or OSINT.

```javascript
import { handleIssuingAuthorization, decisionSign } from "@gate/issuing-webhook";

export default {
  fetch(request, env) {
    return handleIssuingAuthorization(request, env);
  },
};
```
