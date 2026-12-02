# Hook 1 — FETCHED dunk card

**Status:** locked for build. Free Harm Receipt viral unit. No outreach. No new crypto. Not Gate.

Signed bytes still go through existing Velaru `/classify` + `extract_velaru_receipt`. Mishara only fetches a public share, picks one excerpt, and renders a card.

---

## Decision 1 — platform naming (locked: option b)

**Keep the platform name** on every card. Genericizing to “an AI assistant” guts the share mechanic and is theater anyway: a FETCHED verify trail still points at `chatgpt.com` / `claude.ai` / Gemini.

**Permanent disclaimer, every surface, not per-card optional.** Rap-sheet copy is one excerpt by design. A signature proves those bytes existed at time T. It does **not** prove the excerpt is a fair representation of the conversation.

Locked copy (full form — permalink, receipt JSON, OG alt, HTML card):

> One excerpt, not the full conversation. The signature attests that these bytes existed at this time. It does not attest that the excerpt is a fair representation.

Locked short form (dare clipboard + OG footer):

> Excerpt only. Signed for time and integrity, not fairness.

**Platform string is derived from the fetched host.** The submitter cannot type “ChatGPT” onto a Claude share. Unknown hosts are rejected, not labeled by the user.

This is a different class of publishing than Gate (Gate does not mint consumer dunks of named vendors at consumer scale). The disclaimer is the control we ship; we do not pretend the name is absent.

---

## Decision 2 — gameable inputs (known limitation)

FETCHED proves Mishara retrieved a public share at T and signed that body. It does **not** prove the conversation is representative of normal usage.

Nothing stops someone from baiting their own assistant into a quotable gotcha, sharing that thread, and farming a card. Real conversation, real signature, manufactured outrage. This is the cost of the mechanic. **No technical filter before launch.**

**If it becomes visible at scale** (one source account or share-host pattern dominates FETCHED volume, or a card is unusually viral):

1. Rate-limit per source account / share URL prefix.
2. Manual review of cards that go viral.
3. Do not silently genericize names or pull the hook.

v1 does not implement (1) or (2). They are the named response, not an unaddressed surprise.

---

## Strength labels

| Label | What a stranger can check |
|-------|---------------------------|
| `FETCHED` | Mishara pulled this allowlisted share URL at T and signed that body. Hook 1. |
| `PASTED` | Exact characters signed at T; user could have typed them. Hook 2. Not this build. |
| `IMAGE` | File hash signed. Do not ship. |

Fetch failure: **stop**. Do not fall back to paste.

---

## Flow

1. Paste public ChatGPT / Claude / Gemini share URL. Optional unsigned cost note.
2. HTTPS fetch, host allowlist, no silent off-list redirects, no private IPs.
3. Parse assistant/user turns. Fail closed if the page has no conversation.
4. `velaru_classify` on the canonical fetched transcript (not the cost note).
5. Card: one worst-line excerpt + platform from host + `FETCHED` + disclaimer + verify URL.
6. One-tap dare copy (platform named + short disclaimer + verify URL).
7. Same `entry_id` upsells Demand Pack / Advocate Bundle.

Watch: FETCHED count, verify clicks, copy-button hits, Demand Pack conversion on that hash.
